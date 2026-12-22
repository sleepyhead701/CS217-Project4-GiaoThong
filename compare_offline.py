"""Offline comparison. No model calls or writes to the frozen runs."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import networkx as nx
import benchmark as b
import score_realworld as rw
from evaluate_realworld import evaluate as retrieve
from consistency import inspect
from engine import Engine

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results/validation"
DATASETS = {
    "IT100": ("independent_100_v1_1", "independent_100_v1_1"),
    "Development": ("evaluation", "evaluation_local"),
    "Challenge": ("challenge", "challenge_after"),
    "Holdout": ("holdout", "holdout"),
}


def save(name, obj):
    (OUT / name).write_text(
        json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf8"
    )


def digest(name):
    return sha256((ROOT / name).read_bytes()).hexdigest()


def evaluate(name, ds, runs, engines):
    path = ROOT / f"data/{ds}.json"
    data = b.load_dataset(path)
    base = rw.read(ROOT / f"results/{runs}.json")
    if base["configuration"]["dataset_sha256"] != digest(path):
        raise ValueError(f"Dataset changed {name}")
    previous = {
        r["case_id"]: r
        for r in base["records"]
        if r["system"] == "rules" and r["state"] == "completed"
    }
    if set(previous) != {x["id"] for x in data["cases"]}:
        raise ValueError("Missing baseline " + name)
    totals = {}
    records = []
    for system, engine in engines.items():
        count = Counter()
        for item in data["cases"]:
            idx = item["id"]
            old = previous[idx]
            if engine is None:
                pred = old["prediction"]
                trace = []
            else:
                answer = engine.answer(item["question"])
                pred = b.prediction_from_answer(answer)
                trace = list(answer.trace)
            scores = b.score(item, pred, data["sources"])
            if not engine and scores != old["scores"]:
                raise ValueError(f"Different scoring {idx}")
            passed = scores["passed"]
            was = old["scores"]["passed"]
            count.update(
                dict(
                    total=1,
                    passed=passed,
                    unsafe=scores["unsafe_answer"],
                    concluded=pred["status"] == "answer",
                    correct_answer=passed and pred["status"] == "answer",
                    status=scores["status_ok"],
                    gained=passed and not was,
                    lost=was and not passed,
                )
            )
            records.append(
                dict(
                    case_id=idx,
                    system=system,
                    prediction=pred,
                    scores=scores,
                    expected_status=item["expected"]["status"],
                    trace=trace,
                )
            )
        totals[system] = dict(count)
    save(name + ".json", records)
    return totals


def compare():
    ENGINES = {
        "baseline": None,
        "no_embedding": Engine(embedding=False),
        "improved": Engine(),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    frozen = rw.read(ROOT / "data/independent_freeze_v1_1.json")
    for path, h in frozen.items():
        if (
            path not in {"engine.py", "rules.py", "knowledge.py", "requirements.txt"}
            and digest(path) != h
        ):
            raise ValueError(path)
    files = set(frozen) | {
        "semantic_search.py",
        "measures.py",
        "participants.py",
        "language_scope.py",
        "consistency.py",
        "compare_offline.py",
        "score_realworld.py",
        "evaluate_realworld.py",
        "data/realworld_50.json",
        "review_v1/RW50_rubric.json",
        "results/realworld_50.json",
    }
    files.update(f"results/{r}.json" for _, r in DATASETS.values())
    hashes = {p: digest(p) for p in sorted(files)}
    stats = {key: evaluate(key, *params, ENGINES) for key, params in DATASETS.items()}
    gold = rw.labels()
    stats["RW50"] = {}
    for system, engine in ENGINES.items():
        predictions = (
            [retrieve(engine, item) for item in gold]
            if engine
            else rw.predictions(rw.BASE)
        )
        rows = rw.evaluate(gold, predictions)
        stats["RW50"][system] = rw.summary(rows)
        if engine:
            rw.export(OUT / ("review_" + system), gold, rows)
        save("rw_" + system + ".json", predictions)
    checks = inspect(ENGINES["improved"])
    save("consistency.json", checks)
    stats["manual"] = dict(
        baseline=rw.read(ROOT / "results/audit.json")["rules_with_manual_confirmation"],
        improved=checks["manual_count"],
    )
    if any(digest(p) != h for p, h in hashes.items()):
        raise RuntimeError("Sources changed during evaluation")
    save("manifest.json", hashes)
    save("comparison.json", stats)
    for key in DATASETS:
        print(
            key,
            [
                (k, x["passed"], x["unsafe"], x["gained"], x["lost"])
                for k, x in stats[key].items()
            ],
        )
    for k, x in stats["RW50"].items():
        print(k, x["retrieval"], x["statuses"])
    nx.write_graphml(ENGINES["improved"].graph, OUT / "do_thi.graphml")


if __name__ == "__main__":
    compare()
