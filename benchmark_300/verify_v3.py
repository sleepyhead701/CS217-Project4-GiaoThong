"""Rescore published Traffic 300 V3 predictions offline. Python standard library only."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__:
    from .evaluate import score, unique
    from .verify_rc2_source import check_source
else:
    from evaluate import score, unique
    from verify_rc2_source import check_source

HERE = Path(__file__).resolve().parent
DISPLAY = {"rules": "Hệ luật + LSA", "hybrid_gpt": "Hybrid GPT", "hybrid_gemini": "Hybrid Gemini",
           "gemini": "Gemini độc lập", "gpt": "GPT độc lập"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def predictions(path, ids):
    records = [json.loads(line, object_pairs_hook=unique)
               for line in path.read_text(encoding="utf-8-sig").splitlines()]
    require(len(records) == len(ids) and {r["id"] for r in records} == ids,
            f"{path.name}: thiếu, trùng hoặc sai mã câu hỏi")
    return {r["id"]: r for r in records}


def rescore(root=HERE):
    check_source(root)
    reference, current = root / "results_rc2", root / "review_v3"
    previous = load(reference / "summary.json")["configs"]
    summary = load(current / "summary.json")
    fingerprints = load(current / "checksums.json")
    configs = set(load(root / "config.json")["configs"])
    require(set(summary) == set(previous) == configs == set(DISPLAY), "Sai danh sách cấu hình")
    require(set(fingerprints) == {k + ".jsonl" for k in configs} | {"summary.json"}, "Sai danh sách tệp V3")
    for name, digest in fingerprints.items():
        require(sha256((current / name).read_bytes()).hexdigest() == digest, f"V3 thay đổi: {name}")
    gold = load(root / "dataset/gold.json")
    ids = {r["id"] for r in gold}
    require(len(gold) == len(ids) == 300, "Sai bộ đáp án")
    subset = {i for i in ids if int(sha256(i.encode()).hexdigest(), 16) % 3 == 0}
    result = {}
    for key in DISPLAY:
        path = reference / (key + ".jsonl")
        require(sha256(path.read_bytes()).hexdigest() == previous[key]["sha256"], f"RC2 thay đổi: {key}")
        old = predictions(path, ids)
        new = predictions(current / path.name, ids)
        before, after = (score(list(rows.values()), gold) for rows in (old, new))
        ok1, ok2 = ({d["id"] for d in s["details"] if d["passed"]} for s in (before, after))
        changes = {i for i in ids if new[i]["turns"] != old[i]["turns"]}
        errors = Counter(r["error"] for r in new.values() if r.get("error"))
        expected = dict(before=len(ok1), after=len(ok2), groups=after["groups"], metrics=after["metrics"],
                        errors=dict(errors), reserved_subset=[len(ok1 & subset), len(ok2 & subset), len(subset)])
        for name, values in (("gains", ok2 - ok1), ("losses", ok1 - ok2), ("changed", changes)):
            expected[name] = [r["id"] for r in gold if r["id"] in values]
        require(before["passed"] == previous[key]["passed"], f"Sai mốc RC2: {key}")
        require(after["technical_errors"] == sum(errors.values()), f"Sai số lỗi: {key}")
        require(expected == summary[key], f"Kết quả chấm khác báo cáo: {key}")
        if key in ("gemini", "gpt"):
            require(old == new, f"Đầu ra độc lập không được thay đổi: {key}")
        result[key] = after
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Hiện cả hai mô hình độc lập")
    parser.add_argument("--groups", action="store_true", help="Hiện điểm của từng nhóm")
    parser.add_argument("--case", help="Xem kết quả theo mã, ví dụ VN023")
    args = parser.parse_args()
    results = rescore()
    print("Traffic 300 V3 — chấm lại ngoại tuyến sau hiệu chỉnh trên cùng bộ đề")
    for key, data in results.items():
        if not args.all and key in ("gemini", "gpt"):
            continue
        print(f"{DISPLAY[key]}: {data['passed']}/{data['total']} "
              f"({data['strict_accuracy']:.2%}), lỗi kỹ thuật: {data['technical_errors']}")
        if args.groups:
            for label, (passed, total) in data["groups"].items():
                print(f"  {label}: {passed}/{total}")
        if args.case:
            detail = next((r for r in data["details"] if r["id"] == args.case.upper()), None)
            if detail is None:
                parser.error("Mã câu phải có trong bộ đề, từ VN001 đến VN300")
            print(" ", detail["id"], "Đạt" if detail["passed"] else "Không đạt: " + ", ".join(detail["errors"]))
    print("Đã kiểm tra 5 cấu hình với 1.500 dự đoán V3. Không gọi API.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
