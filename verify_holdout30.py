"""Validate the holdout without running a model. Optional scoring reads external predictions."""

import argparse, json, re
from collections import Counter
from datetime import date
from hashlib import sha256
from pathlib import Path
from openpyxl import load_workbook
from sklearn.feature_extraction.text import TfidfVectorizer
from knowledge import WORKBOOK, words, read_workbook
from benchmark import load_dataset, validate_prediction, citation_ids, score

ROOT = Path(__file__).resolve().parent
DIR = ROOT / "data/holdout30"
BLIND = DIR / "questions.jsonl"
GOLD = DIR / "gold.json"
FREEZE = DIR / "manifest.json"
PREVIOUS = (
    "evaluation",
    "challenge",
    "holdout",
    "independent_100",
    "independent_100_v1_1",
    "realworld_50",
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(cond, msg):
    if not cond:
        raise ValueError(msg)


def prior():
    used = set()
    questions = []
    for name in PREVIOUS:
        for x in read(ROOT / "data" / (name + ".json"))["cases"]:
            questions.append(x["question"])
            used.add(x.get("expected", {}).get("case_id"))
            used.update(x.get("reference_case_ids", []))
    wb = load_workbook(WORKBOOK, read_only=True)
    for row in list(wb["Câu hỏi mẫu"].values)[1:]:
        if row[2]:
            questions.append(row[2])
        used.add(row[3])
    wb.close()
    return used, questions


def audit():
    data = load_dataset(GOLD)
    cases = read_workbook(WORKBOOK)[0]
    old, questions = prior()
    blind = [json.loads(line) for line in BLIND.read_text("utf8").splitlines()]
    check(
        len(blind) == 30
        and blind == [{k: x[k] for k in ("id", "question")} for x in data["cases"]],
        "Sai bộ ẩn",
    )
    check(
        Counter(x["expected"]["status"] for x in data["cases"])
        == dict(answer=22, clarify=4, no_data=4),
        "Sai phân bố",
    )
    keys = set()
    for row in data["cases"]:
        k = row["target_case"]
        g = row["expected"]
        if k:
            check(
                k not in old and k not in keys and k in cases,
                "Trùng hoặc sai mã tham chiếu",
            )
            keys.add(k)
        if g["status"] != "answer":
            check(
                not g["citations"]
                and not g["case_id"]
                and bool(g["missing"]) == (g["status"] == "clarify"),
                "Nhãn từ chối sai",
            )
            continue
        c = cases[k]
        check(
            k == g["case_id"]
            and c.starts
            <= date.fromisoformat(row["scenario_date"])
            <= date.fromisoformat(data["as_of"]),
            row["id"],
        )
        p = g["penalty"]
        check(
            not c.additional
            and not c.remedy
            and c.primary == "Phạt tiền"
            and (p["minimum"], p["maximum"], p["points"])
            == (c.minimum, c.maximum, c.points or 0),
            "Sai chế tài " + k,
        )
        refs = {
            ref
            for label in (c.reference, c.amendment, c.secondary_reference)
            if label
            for ref in citation_ids(label)
        }
        check(refs == set(g["citations"]) and refs, "Sai căn cứ " + k)
    check(len(keys) == 26, "Thiếu mã")
    canon = lambda q: re.sub(r"\d+", "num", words(q))
    past = [canon(q) for q in questions]
    now = [canon(r["question"]) for r in blind]
    check(not set(now) & set(past) and len(set(now)) == 30, "Câu trùng sau chuẩn hóa")
    vectors = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(
        past + now
    )
    sims = (vectors[-30:] @ vectors.T).toarray()
    for i, row in enumerate(sims):
        row[len(past) + i] = 0
    check(sims.max() < 0.80, "Có cặp gần trùng cần xem lại")
    return dict(
        n=30,
        unique_targets=len(keys),
        previous_questions=len(questions),
        max_vs_previous=round(float(sims[:, : len(past)].max()), 4),
        max_within=round(float(sims[:, len(past) :].max()), 4),
        duplicate_cutoff=0.80,
    )


def verify():
    doc = read(FREEZE)
    for name, h in doc["files"].items():
        check(digest(ROOT / name) == h, "Sai SHA-256 " + name)
    return audit()


def evaluate(path):
    # Require exactly one complete response per blind ID. No model invocation.
    data = load_dataset(GOLD)
    rows = [json.loads(line) for line in path.read_text("utf-8-sig").splitlines()]
    pred = {x["id"]: x["prediction"] for x in rows}
    check(
        len(pred) == len(rows) == 30
        and pred.keys() == {x["id"] for x in data["cases"]},
        "Cần đúng 30 ID",
    )
    results = []
    for q in data["cases"]:
        p = validate_prediction(pred[q["id"]])
        check(
            isinstance(p.get("answer"), str) and p["answer"].strip(), "Thiếu phản hồi"
        )
        results.append(score(q, p, data["sources"]))
    return dict(
        n=30,
        strict_pass=sum(r["passed"] for r in results),
        unsafe_out_of_8=sum(r["unsafe_answer"] for r in results),
        predictions_sha256=digest(path),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--predictions", type=Path)
    args = parser.parse_args()
    print(verify())
    if args.predictions:
        print(evaluate(args.predictions))
