"""CS217 final benchmark. Default is local preflight. No inference during preparation."""

import argparse
from collections import Counter
import json
from pathlib import Path
from time import time, perf_counter
from importlib.metadata import version
from hashlib import sha256

import benchmark as bm
import kaggle_it_adapter as proxy
from gemini_queue import exclusive
from run_kaggle_it100 import check_room, safe_quota, stamp, feedback

ROOT = Path(__file__).resolve().parent
LOCK = ROOT / "release/official_v1.json"
BASE = ROOT / "results/kaggle_it100_v11.json"
OUT = ROOT / "results/official_v1"
BLIND = {
    "it100": "data/independent_100_v1_1_blind.jsonl",
    "rw50": "data/realworld_50_blind.jsonl",
    "h30": "data/holdout30/questions.jsonl",
}
COUNTS = {"it100": 100, "rw50": 50, "h30": 30}
MAX_TRIES = 4


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify_release():
    lock = read(LOCK)
    for n, h in lock["files"].items():
        require(digest(ROOT / n) == h, "Release mismatch: " + n)
    for pkg, v in lock["packages"].items():
        require(version(pkg) == v, "Version mismatch: " + pkg)
    require(
        lock["models"] == proxy.MODELS and len(set(proxy.MODELS)) == 2, "Model drift"
    )
    return digest(LOCK)


def questions(ds):
    rows = [
        json.loads(line)
        for line in (ROOT / BLIND[ds]).read_text("utf-8-sig").splitlines()
    ]
    require(
        all(set(r) == {"id", "question"} and r["question"].strip() for r in rows),
        "Not blind",
    )
    require(len(rows) == len({r["id"] for r in rows}) == COUNTS[ds], "Bad IDs")
    return {x["id"]: x["question"] for x in rows}


def jobs(ds):
    systems = ["hybrid"] if ds == "it100" else ["direct", "hybrid"]
    return [(i, s, m) for i in questions(ds) for s in systems for m in proxy.MODELS]


def check_reuse():
    previous = read(BASE)
    require(
        previous["configuration"]["dataset_sha256"]
        == digest(ROOT / "data/independent_100_v1_1.json"),
        "IT100 changed",
    )
    rows = [r for r in previous["records"] if r["system"] == "direct"]
    wanted = {(i, m) for i in questions("it100") for m in proxy.MODELS}
    require(
        len(rows) == len(wanted) == 200
        and {(r["case_id"], r["model"]) for r in rows} == wanted,
        "Bad direct IDs",
    )
    for r in rows:
        require(r["state"] == "completed", "Incomplete archive")
        bm.validate_prediction(r["prediction"])
    return rows


def setup(ds, release, path):
    order = jobs(ds)
    conf = dict(dataset=ds, release=release, provider="Kaggle Model Proxy")
    if path.exists():
        d = read(path)
        require(d["configuration"] == conf, "Wrong checkpoint")
        require(
            [(r["case_id"], r["system"], r["model"]) for r in d["records"]] == order,
            "Unexpected order",
        )
        for r in d["records"]:
            require(
                r["state"] in ("pending", "not_run", "completed", "error"),
                "Invalid checkpoint",
            )
            if r["state"] == "completed":
                bm.validate_prediction(r["prediction"])
            elif r["state"] == "pending":
                r["attempts"][-1]["error"] = "Interrupted"
                r["state"] = "not_run" if len(r["attempts"]) < MAX_TRIES else "error"
        return d
    return dict(
        configuration=conf,
        records=[
            dict(case_id=i, system=s, model=m, state="not_run", attempts=[])
            for i, s, m in order
        ],
    )


def preflight():
    release = verify_release()
    print("Preflight only. Archived IT100 direct:", len(check_reuse()))
    for ds in BLIND:
        d = setup(ds, release, OUT / (ds + ".json"))
        print(ds, len(d["records"]), dict(Counter(r["state"] for r in d["records"])))
    print("H30 rules: separate, offline. No predictions requested.")


def execute(ds, d, path, limit, api):
    # Deliberately no gold file or expected fields in this loop.
    q = questions(ds)
    public = read(ROOT / "release/sources.json")
    engine = bm.Engine()
    access = None
    sent = 0
    calls = sum(len(x["attempts"]) for x in d["records"])
    for r in sorted(d["records"], key=lambda x: len(x["attempts"])):
        if sent >= limit:
            break
        if r["state"] != "not_run" or len(r["attempts"]) >= MAX_TRIES:
            continue
        balance = safe_quota(api)
        check_room(balance, 1, calls)
        if not access or access[2] < time() + 180:
            access = proxy.auth(api)
        meta = dict(
            started=stamp(),
            daily_before=balance["DAILY"]["used"],
            monthly_before=balance["MONTHLY"]["used"],
        )
        hint = feedback(r)
        r["state"] = "pending"
        r["attempts"].append(meta)
        bm.save_result(path, d)
        info, pred = proxy.attempt(
            engine,
            {"sources": public},
            {"question": q[r["case_id"]]},
            r["system"],
            r["model"],
            access,
            hint,
            "schema",
        )
        sent += 1
        calls += 1
        meta.update(info)
        r["seconds"] = sum(a.get("seconds", 0) for a in r["attempts"])
        if pred is not None:
            bm.validate_prediction(pred)
            require(
                isinstance(pred.get("answer"), str) and pred["answer"].strip(),
                "Empty response",
            )
            r.update(state="completed", prediction=pred)
        else:
            r["state"] = "error" if len(r["attempts"]) >= MAX_TRIES else "not_run"
        bm.save_result(path, d)
        # Stop on quota, network or unsupported request. Retry invalid format only on resume.
        if pred is None and info.get("http") != 200:
            raise RuntimeError(
                "Kaggle request stopped. Check checkpoint and quota before resuming."
            )
    print("Sent", sent, dict(Counter(r["state"] for r in d["records"])))


def sealed_rules():
    # Explicit offline action after the protocol is approved. No label access.
    release = verify_release()
    path = OUT / "h30_rules.json"
    with exclusive(path):
        require(not path.exists(), "H30 rules already saved")
        e = bm.Engine()
        rows = []
        for key, q in questions("h30").items():
            start = perf_counter()
            pred = bm.predict("rules", None, {"question": q}, e, {})
            rows.append(
                dict(
                    case_id=key,
                    system="rules",
                    model="",
                    state="completed",
                    seconds=perf_counter() - start,
                    prediction=pred,
                )
            )
        bm.save_result(path, dict(configuration={"release": release}, records=rows))


def score_completed(ds):
    release = verify_release()
    path = OUT / (ds + ".json")
    d = setup(ds, release, path)
    rows = d["records"]
    require(all(r["state"] == "completed" for r in rows), "Incomplete batch")
    if ds == "rw50":
        import review_rw50 as rv

        for system in ("direct", "hybrid"):
            for m in proxy.MODELS:
                gold, items = rv.load_rows(path, system, m)
                target = OUT / ("review_" + system + "_" + m.replace("/", "_"))
                require(not target.exists(), "Review exists; preserve it")
                rv.rw.export(target, gold, items)
        return
    if ds == "it100":
        rows += check_reuse()
        rows += [
            dict(r, model="", system="rules", state="completed")
            for r in read(ROOT / "results/validation/IT100.json")
            if r["system"] == "improved"
        ]
        data = bm.load_dataset(ROOT / "data/independent_100_v1_1.json")
    else:
        rules = read(OUT / "h30_rules.json")
        require(rules["configuration"]["release"] == release, "H30 release mismatch")
        rows += rules["records"]
        data = bm.load_dataset(ROOT / "data/holdout30/gold.json")
    keys = {x["id"]: x for x in data["cases"]}
    require(
        {k: x["question"] for k, x in keys.items()} == questions(ds),
        "Mismatched questions",
    )
    expected = {
        (i, s, m) for i in keys for s in ("direct", "hybrid") for m in proxy.MODELS
    } | {(i, "rules", "") for i in keys}
    require(
        len(rows) == len(expected)
        and {(r["case_id"], r["system"], r["model"]) for r in rows} == expected,
        "Incomplete comparison",
    )
    for r in rows:
        r["scores"] = bm.score(
            keys[r["case_id"]], bm.validate_prediction(r["prediction"]), data["sources"]
        )
    missing = {(r["system"], r["model"]) for r in rows if r.get("seconds") is None}
    summary = bm.summarize(
        data["cases"], [dict(r, seconds=r.get("seconds") or 0) for r in rows]
    )
    for item in summary:
        if (item["system"], item["model"]) in missing:
            item["metrics"]["latency_median_seconds"] = None
    bm.save_result(
        OUT / (ds + "_scores.json"),
        dict(release=release, summary=summary, records=rows),
    )


def main():
    p = argparse.ArgumentParser()
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--live", choices=BLIND)
    actions.add_argument("--h30-rules", action="store_true")
    actions.add_argument("--score", choices=BLIND)
    p.add_argument("--limit", type=int, default=1)
    args = p.parse_args()
    if args.h30_rules:
        return sealed_rules()
    if args.score:
        return score_completed(args.score)
    if not args.live:
        return preflight()
    require(1 <= args.limit <= 200, "Set 1..200 attempts")
    release = verify_release()
    path = OUT / (args.live + ".json")
    with exclusive(OUT / "official.json"):
        d = setup(args.live, release, path)
        if not any(r["state"] == "not_run" for r in d["records"]):
            return print("No pending jobs")
        import truststore

        truststore.inject_into_ssl()
        from kaggle import api

        execute(args.live, d, path, args.limit, api)


if __name__ == "__main__":
    main()
