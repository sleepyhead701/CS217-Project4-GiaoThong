"""CS217-Official-v2. No network by default. --live only submits blind Hybrid jobs."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from importlib.metadata import version
import os
import time

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import official_benchmark as core
from kaggle_it_adapter import MODELS, auth, attempt
from run_kaggle_it100 import feedback, safe_quota, check_room, stamp

ROOT = core.ROOT
LOCK = ROOT / "release/official_v2.json"
OUT = ROOT / "results/official_v2"
DATASETS = ("it100", "h30", "rw50")
WORKERS = 8
PRIMARY = 4
MAX_TRIES = 12
MAX_CALLS = 540
require = core.require


def verify():
    release = core.read(LOCK)
    require(release["tag"] == "CS217-Official-v2" and release["models"] == MODELS, "Wrong release")
    require(release["planned_new"] == {ds: 2 * core.COUNTS[ds] for ds in DATASETS}, "Plan changed")
    for filename, value in release["files"].items():
        require(core.digest(ROOT / filename) == value, "Release mismatch: " + filename)
    for pkg, v in release["packages"].items():
        require(version(pkg) == v, "Dependency mismatch: " + pkg)
    return core.digest(LOCK)


def setup(ds, release):
    require(ds in DATASETS, "Unknown dataset")
    path = OUT / (ds + ".json")
    config = dict(dataset=ds, release=release, provider="Kaggle Model Proxy")
    keys = [(key, "hybrid", m) for key in core.questions(ds) for m in MODELS]
    if not path.exists():
        return dict(configuration=config, records=[
            dict(case_id=k, system=s, model=m, state="not_run", attempts=[]) for k,s,m in keys
        ])
    data = core.read(path)
    require(data["configuration"] == config, "Wrong checkpoint")
    rows = data["records"]
    require([(r["case_id"], r["system"], r["model"]) for r in rows] == keys, "Unexpected jobs")
    for row in rows:
        n = len(row["attempts"])
        require(n <= MAX_TRIES and row["state"] in {"completed", "pending", "not_run", "error"}, "Bad checkpoint")
        if row["state"] == "completed":
            require(n > 0, "Missing request")
            core.bm.validate_prediction(row["prediction"])
        else:
            require("prediction" not in row, "Cannot retry a prediction")
            if row["state"] == "pending":
                row["attempts"][-1]["error"] = "Interrupted"
            row["state"] = "not_run" if n < MAX_TRIES else "error"
    return data


def guard(balance, outstanding, sent, remaining=0):
    # Allow only the verified standard Kaggle allowance. No external API fallback.
    for period, total in (("DAILY", 10), ("MONTHLY", 100)):
        b = balance[period]
        require(b["total"] == total and 0 <= b["used"] <= total, "Unexpected Kaggle quota")
        require(b["remaining"] >= 2 + 0.0085 * remaining, "Insufficient projected free quota")
    require(sent < MAX_CALLS, "Global retry limit")
    check_room(balance, outstanding, sent)


def progress(documents):
    return {ds: dict(done=sum(r["state"] == "completed" for r in d["records"]),
                     calls=sum(len(r["attempts"]) for r in d["records"]),
                     total=len(d["records"])) for ds, d in documents.items()}


def live(docs, release):
    import truststore
    truststore.inject_into_ssl()
    from kaggle import api

    questions = {ds: core.questions(ds) for ds in DATASETS}
    sources = core.read(ROOT / "release/sources.json")
    engine = core.bm.Engine()
    engine.semantic_search("ô tô")
    stats = progress(docs)
    calls = sum(v["calls"] for v in stats.values())
    remaining = sum(v["total"] - v["done"] for v in stats.values())
    if remaining == 0:
        return
    start = safe_quota(api)
    guard(start, 1, calls, remaining)
    budget_file = OUT / "quota.json"
    budget = core.read(budget_file) if budget_file.exists() else dict(release=release, sessions=[])
    require(budget["release"] == release, "Wrong quota log")
    session = dict(started=stamp(), before=start, calls_before=calls)
    budget["sessions"].append(session)
    core.bm.save_result(budget_file, budget)
    access = None
    active = {}
    stop = None
    try:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            for round_no in range(MAX_TRIES):
                todo = [(ds, r) for ds in DATASETS for r in docs[ds]["records"]
                        if r["state"] == "not_run" and len(r["attempts"]) == round_no]
                if not todo:
                    continue
                print(stamp(), "Round", round_no + 1, "jobs", len(todo), flush=True)
                slots = 0
                while todo or active:
                    while todo and len(active) < WORKERS and not stop:
                        try:
                            if slots == 0:
                                balance = safe_quota(api)
                                slots = min(6, len(todo))
                                guard(balance, len(active) + slots, calls)
                            if not access or access[2] < time.time() + 180:
                                access = auth(api)
                            require(calls < MAX_CALLS, "Call limit")
                        except Exception as exc:
                            stop = "Paused at quota or access check: " + type(exc).__name__
                            break
                        ds, r = todo.pop(0)
                        # New supplementary batches restart format feedback, never select by score.
                        hint = feedback(r) if round_no % PRIMARY else ""
                        r["state"] = "pending"
                        r["attempts"].append(dict(started=stamp(), daily_before=balance["DAILY"]["used"],
                            monthly_before=balance["MONTHLY"]["used"], phase=round_no // PRIMARY))
                        core.bm.save_result(OUT / (ds + ".json"), docs[ds])
                        calls += 1
                        slots -= 1
                        future = pool.submit(attempt, engine, {"sources": sources},
                            {"question": questions[ds][r["case_id"]]}, "hybrid", r["model"], access, hint, "schema")
                        active[future] = (ds, r)
                    if not active:
                        break
                    done, _ = wait(active, return_when=FIRST_COMPLETED)
                    for future in done:
                        ds, r = active.pop(future)
                        info, pred = future.result()
                        r["attempts"][-1].update(info)
                        r["seconds"] = sum(a.get("seconds", 0) for a in r["attempts"])
                        if pred is not None:
                            core.bm.validate_prediction(pred)
                            require(pred["answer"].strip(), "Empty prediction")
                            r.update(state="completed", prediction=pred)
                        else:
                            r["state"] = "not_run" if len(r["attempts"]) < MAX_TRIES else "error"
                            if info.get("http") != 200:
                                stop = "Transport stopped: " + str(info.get("http"))
                        core.bm.save_result(OUT / (ds + ".json"), docs[ds])
                print(stamp(), progress(docs), flush=True)
                if stop:
                    raise RuntimeError(stop)
    finally:
        session.update(ended=stamp(), calls_after=calls)
        try:
            session["after"] = safe_quota(api)
        finally:
            core.bm.save_result(budget_file, budget)
    require(all(v["total"] == v["done"] for v in progress(docs).values()), "Technical errors remain")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Run/resume only via Kaggle quota")
    args = parser.parse_args()
    release = verify()
    with core.exclusive(OUT / "hybrid.json"):
        docs = {ds: setup(ds, release) for ds in DATASETS}
        print("CS217-Official-v2", progress(docs), flush=True)
        if args.live:
            live(docs, release)


if __name__ == "__main__":
    main()
