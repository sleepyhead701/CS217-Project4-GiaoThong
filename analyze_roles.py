"""Compare V2 and V3 after evaluation. No questions or labels reach the extractor."""

import csv
import json
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
V2, V3 = [ROOT / "results" / ("inference_v" + v) for v in ("2", "3")]


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def table(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    for name, h in read(V3 / "manifest.json").items():
        if sha256((ROOT / name).read_bytes()).hexdigest() != h:
            raise ValueError("Nguồn đã thay đổi: " + name)

    def items(folder):
        return {
            r["case_id"]: r
            for r in read(folder / "IT100.json")
            if r["system"] == "improved"
        }

    a, b = items(V2), items(V3)
    assert a.keys() == b.keys() and len(b) == 100
    data = read(ROOT / "data/independent_100_v1_1.json")["cases"]
    details = []
    for q in data:
        i = q["id"]
        old, new = a[i], b[i]
        assert (
            q["expected"]["status"] == old["expected_status"] == new["expected_status"]
        )
        row = dict(id=i, expected=new["expected_status"], question=q["question"])
        for v, r in (("v2", old), ("v3", new)):
            pred = r["prediction"]
            row[v] = pred["status"]
            row[v + "_missing"] = " | ".join(pred["missing"])
            row[v + "_passed"] = r["scores"]["passed"]
            row[v + "_trace"] = " | ".join(r["trace"])
        details.append(row)
    table(V3 / "transitions.csv", details)
    summary = {}
    eligible = [z for z in details if z["expected"] == "answer"]
    for v in ("v2", "v3"):
        summary[v] = dict(
            clarify=sum(z[v] == "clarify" for z in eligible),
            manual_requests=sum("confirm:" in z[v + "_missing"] for z in eligible),
            exact_answers=sum(z[v + "_passed"] for z in eligible),
        )
    summary["lost"] = [
        z["id"] for z in details if z["v2_passed"] and not z["v3_passed"]
    ]
    summary["changes"] = [
        (z["id"], z["v2"], z["v3"]) for z in eligible if z["v2"] != z["v3"]
    ]
    prev, cur = [set(read(f / "consistency.json")["manual_ids"]) for f in (V2, V3)]
    assert cur <= prev
    from engine import Engine

    e = Engine(embedding=False)
    summary["converted"] = len(prev - cur)
    table(
        V3 / "converted_rules.csv",
        [
            dict(
                code=k,
                role=e.cases[k].subject,
                label=e.cases[k].label,
                original=e.cases[k].condition,
                criteria=str(e.rules[k].checks),
            )
            for k in sorted(prev - cur)
        ],
    )
    (V3 / "summary_v3.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print(summary)


if __name__ == "__main__":
    main()
