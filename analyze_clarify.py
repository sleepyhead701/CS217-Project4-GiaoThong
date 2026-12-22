"""Post-hoc comparison. Never imported by inference, retrieval or the app."""

from collections import Counter
import csv
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OLD = ROOT / "results/improved"
NEW = ROOT / "results/inference_v2"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def runs(folder):
    data = [x for x in read(folder / "IT100.json") if x["system"] == "improved"]
    assert len(data) == 100
    return {x["case_id"]: x for x in data}


def write_csv(name, rows):
    with (NEW / name).open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.DictWriter(f, fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)


def main():
    for file, digest in read(NEW / "manifest.json").items():
        assert sha256((ROOT / file).read_bytes()).hexdigest() == digest, file
    data = {x["id"]: x for x in read(ROOT / "data/independent_100_v1_1.json")["cases"]}
    old, new = runs(OLD), runs(NEW)
    assert old.keys() == new.keys() == data.keys()
    before = read(NEW / "clarify_before.json")
    target = {i for i in data if data[i]["expected"]["status"] == "answer"}

    def pending(d):
        return {i for i in target if d[i]["prediction"]["status"] == "clarify"}

    assert pending(old) == {r["id"] for r in before} and len(before) == len(
        pending(old)
    )
    actions = {
        "candidate_miss": "Rà soát vai trò, loại xe và Candidate Retrieval trước khi hỏi thêm.",
        "manual_condition": "Tách điều kiện IF thành facts, kiểm tra ngoại lệ và vai trò.",
        "quantity": "Phân biệt số đo, giới hạn, đơn vị và độ chênh. Giữ hỏi lại nếu mâu thuẫn.",
        "consequence": "Kiểm tra quan hệ nhân quả. Không suy từ việc không có thương tích.",
        "other_predicates": "Kiểm tra cách diễn đạt và phạm vi phủ định của trường còn thiếu.",
    }
    rows = []
    for prev in before:
        i = prev["id"]
        assert data[i]["expected"]["case_id"] == prev["expected"]
        assert old[i]["prediction"]["missing"] == prev["missing"]
        cur = new[i]
        pred = cur["prediction"]
        rows.append(
            dict(
                id=i,
                group=prev["group"],
                question=data[i]["question"],
                gold_case=prev["expected"],
                prior_candidates=" | ".join(prev["previous_candidates"]),
                prior_missing=" | ".join(prev["missing"]),
                after_status=pred["status"],
                after_missing=" | ".join(pred["missing"]),
                strict_pass=cur["scores"]["passed"],
                next_check="Đã đạt"
                if cur["scores"]["passed"]
                else actions[prev["group"]],
                trace=" | ".join(cur["trace"]),
            )
        )
    write_csv("clarify_51.csv", rows)
    manual = lambda d: set(read(d / "consistency.json")["manual_ids"])
    assert manual(NEW) <= manual(OLD)
    from engine import Engine

    engine = Engine(embedding=False)
    write_csv(
        "converted_rules.csv",
        [
            dict(
                case_id=k,
                label=engine.cases[k].label,
                original_condition=engine.cases[k].condition,
                checks=str(engine.rules[k].checks),
                fields=" | ".join(
                    engine.facts[x.key].label for x in engine.rules[k].checks
                ),
            )
            for k in sorted(manual(OLD) - manual(NEW))
        ],
    )
    result = dict(
        group_counts=dict(Counter(x["group"] for x in rows)),
        fixed=[x["id"] for x in rows if x["strict_pass"]],
        still_asks=sorted(pending(old) & pending(new)),
        new_asks=sorted(pending(new) - pending(old)),
        lost=sorted(
            i
            for i in data
            if old[i]["scores"]["passed"] and not new[i]["scores"]["passed"]
        ),
        converted=len(manual(OLD) - manual(NEW)),
    )
    (NEW / "clarify_summary.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print({**result, "still_asks": len(result["still_asks"])})


if __name__ == "__main__":
    main()
