"""Offline scoring for CS217-Official-v2. Never calls an LLM or edits v1."""
import csv

import official_v2 as v
import review_rw50 as review

core = v.core
ROOT, OUT, OLD = v.ROOT, v.OUT, v.ROOT / "results/official_v1"
require, read, digest = core.require, core.read, core.digest
names = ["Gemini", "GPT"]
LABEL = {**dict(zip(v.MODELS, names)), "": ""}
GOLD = {"it100": "independent_100_v1_1.json", "h30": "holdout30/gold.json"}


def csv_out(path, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def count(rows, field):
    return sum(bool(r.get("scores", {}).get(field)) for r in rows)


def summarize(ds, stage, rows, keys, v1):
    report = []
    for method, model in [("rules", "")] + [(s, m) for s in ("direct", "hybrid") for m in v.MODELS]:
        selected = [r for r in rows if (r["system"], r["model"]) == (method, model)]
        require(len(selected) == len(keys) and {r["case_id"] for r in selected} == set(keys), "Missing or duplicate ID")
        answers = [r for r in selected if keys[r["case_id"]]["expected"]["status"] == "answer"]
        previous = [r for r in v1 if (r["system"], r["model"]) == (method, model)]
        report.append(dict(dataset=ds, stage=stage, system=method, model=model,
            total=len(keys), completed=sum(r["state"] == "completed" for r in selected),
            passed=count(selected, "passed"), pass_rate=count(selected, "passed") / len(keys),
            v1_combined_passed=count(previous, "passed"), answer_n=len(answers),
            answer_passed=count(answers, "passed"), status_ok=count(selected, "status_ok"),
            over_clarification=sum(r.get("prediction", {}).get("status") == "clarify" for r in answers),
            unsafe_answers=count(selected, "unsafe_answer"), origin="v1" if method=="direct" else "v2"))
    return report


def strict(ds, doc, engine, release):
    dataset = core.bm.load_dataset(ROOT / "data" / GOLD[ds])
    keys = {r["id"]:r for r in dataset["cases"]}
    require({i:x["question"] for i,x in keys.items()} == core.questions(ds), "Blind question mismatch")
    previous = read(OLD / "combined" / (ds + "_scores.json"))["records"]
    # Keep the archived prediction, without per-attempt account metadata.
    rows = [{k: r[k] for k in ("case_id", "model", "system", "state", "prediction")}
            for r in previous if r["system"] == "direct"]
    for key, item in keys.items():
        pred = core.bm.predict("rules", None, item, engine, {})
        rows.append(dict(case_id=key, system="rules", model="", state="completed",
                         seconds=None, prediction=pred))
    rows += [dict(r) for r in doc["records"]]
    for r in rows:
        if r["state"] == "completed":
            pred = core.bm.validate_prediction(r["prediction"])
            r["scores"] = core.bm.score(keys[r["case_id"]], pred, dataset["sources"])
    primary = [dict(case_id=r["case_id"], system="hybrid", model=r["model"], state="error")
               if r["system"] == "hybrid" and len(r["attempts"]) > v.PRIMARY else r for r in rows]
    metrics = summarize(ds, "primary", primary, keys, previous) + summarize(ds, "combined", rows, keys, previous)
    core.bm.save_result(OUT / (ds + "_scores.json"), dict(release=release, summary=metrics, records=rows))
    return metrics


def realworld():
    rubric = review.rw.RUBRIC
    require(digest(rubric) == read(ROOT / "release/official_v1.json")["files"]["review_v1/RW50_rubric.json"],
            "Rubric mismatch")
    result = []
    for model in v.MODELS:
        gold, rows = review.load_rows(OUT / "rw50.json", "hybrid", model)
        require({r["id"]:r["question"] for r in gold} == core.questions("rw50"), "RW50 questions changed")
        name = "review_hybrid_" + model.replace("/", "_")
        archived = read(OLD / "analysis" / name / "scores.json")["results"]
        matching = {(r["id"],r["review_hash"]) for r in rows if r["state"] == "completed"}
        votes = [dict(id=r["id"],review_hash=r["review_hash"],**r["review"]) for r in archived
                 if (r["id"],r["review_hash"]) in matching and r.get("review",{}).get("note")]
        review.rw.review(rows, votes)
        extra = OUT / ("votes_" + LABEL[model] + ".csv")
        if extra.exists():
            with extra.open(encoding="utf-8-sig", newline="") as stream:
                votes += list(csv.DictReader(stream))
            review.rw.review(rows, votes)
        if len(votes) == len(rows):
            review.complete_review(rows, votes)
        stats = review.rw.export(OUT / name, gold, rows)
        result.append(dict(model=model, reviewed=len(votes), **stats))
    core.bm.save_result(OUT / "rw50_summary.json", result)
    return result


def main():
    release = v.verify()
    with core.exclusive(OUT / "hybrid.json"):
        docs = {ds:v.setup(ds, release) for ds in v.DATASETS}
        require(all(r["state"] in {"error","completed"} for d in docs.values() for r in d["records"]),
                "Pending jobs. Do not score a partial run.")
        require(all(digest(ROOT / f) == h for f,h in read(OLD / "evaluation/sources.json").items()),
                "Changed archive")
        engine = core.bm.Engine()
        metrics = [m for ds in GOLD for m in strict(ds, docs[ds], engine, release)]
        csv_out(OUT / "strict_metrics.csv", metrics)
        rw = realworld()
        calls = []
        for ds, doc in docs.items():
            for model in v.MODELS:
                rows = [r for r in doc["records"] if r["model"] == model]
                attempts = [a for r in rows for a in r["attempts"]]
                calls.append(dict(dataset=ds, model=model, planned=len(rows),
                    primary=sum(r["state"] == "completed" and len(r["attempts"]) <= v.PRIMARY for r in rows),
                    completed=sum(r["state"] == "completed" for r in rows), calls=len(attempts),
                    retries=len(attempts)-len(rows),
                    prompt_tokens=sum(a.get("usage",{}).get("prompt_tokens",0) for a in attempts),
                    completion_tokens=sum(a.get("usage",{}).get("completion_tokens",0) for a in attempts)))
        csv_out(OUT / "usage.csv", calls)
        inputs = [v.LOCK, ROOT / "score_v2.py", OLD / "evaluation/sources.json", review.rw.RUBRIC]
        inputs += [OUT / (ds+".json") for ds in docs] + list(OUT.glob("votes_*.csv"))
        core.bm.save_result(OUT / "sources.json", {x.relative_to(ROOT).as_posix():digest(x) for x in inputs})
        print("Strict", [(m["dataset"], m["stage"], LABEL[m["model"]], m["passed"])
                         for m in metrics if m["system"]=="hybrid"])
        print("RW50", [(LABEL[r["model"]],r["reviewed"],r["statuses"]) for r in rw])


if __name__ == "__main__":
    main()
