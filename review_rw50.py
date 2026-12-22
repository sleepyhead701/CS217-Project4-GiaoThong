"""RealWorld-50. Thêm kiểm tra toàn vẹn phiếu và chỉ số truy xuất, không suy Ground Truth."""

import argparse, csv, json
from hashlib import sha256
from pathlib import Path
import score_realworld as rw
from knowledge import WORKBOOK, read_workbook

ROOT = Path(__file__).resolve().parent
DEFAULT = ROOT / "results/inference_v3/rw_improved.json"
GRADES = ROOT / "review_v1/RW50_v3_ai.csv"
OUT = ROOT / "results/validation/RW50_V3"


def check_rows(gold, predictions, known):
    rows = rw.evaluate(gold, predictions)
    if len(rows) != 50 or {p["id"] for p in predictions} != {g["id"] for g in gold}:
        raise ValueError("Cần đủ 50 ID, ghi not_run nếu chưa chạy")
    for g, r in zip(gold, rows):
        for ids in (g["reference_case_ids"], r["case_ids"], r["candidate_ids"] or []):
            if set(ids) - known:
                raise ValueError(r["id"] + " mã ngoài CSTT")
        if r["state"] != "completed":
            continue
        if r["status"] == "answer" and r["penalty"] is None:
            r["flags"].append("answer_without_penalty")
        if r["status"] == "answer" and g["group"] != "retrieval":
            r["flags"].append("require_scope_review")
        if r["status"] == "answer" and g["mode"] == "version_gap":
            r["flags"].append("check_version_claim")
        if r["citations"] and not all(
            isinstance(c, dict)
            and all(isinstance(c.get(k), str) and c[k].strip() for k in ("id", "url"))
            for c in r["citations"]
        ):
            raise ValueError(r["id"] + " cấu trúc trích dẫn sai")
        # Include all validation flags in the ID of the review.
        r["review_hash"] = rw.fingerprint(
            [g, {k: v for k, v in r.items() if k != "review_hash"}]
        )
    return rows


def complete_review(rows, votes):
    votes = list(votes)
    rw.review(rows, votes)
    for r in rows:
        if r["state"] != "completed":
            raise ValueError(r["id"] + " chưa hoàn tất")
        grades = r["review"]
        if not all(grades.get(k) for k in rw.CRITERIA):
            raise ValueError(r["id"] + " phiếu chưa đủ")
        if r["status"] == "answer" or r["penalty"] is not None:
            if grades["grounding"] == "na":
                raise ValueError(r["id"] + " cần kiểm tra căn cứ")
            if grades["grounding"] == "1" and (
                not r["citations"] or not r["penalty"] or r["status"] != "answer"
            ):
                raise ValueError(r["id"] + " thiếu bằng chứng có cấu trúc")
        if "inconsistent_penalty" in r["flags"] and grades["handling"] == "1":
            raise ValueError(r["id"] + " có chế tài khi chưa kết luận")


def load_rows(path, system=None, model=None):
    gold = rw.labels()
    predictions = rw.predictions(path, system, model)
    known = set(read_workbook(WORKBOOK)[0])
    return gold, check_rows(gold, predictions, known)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=DEFAULT)
    ap.add_argument("--grades", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--system")
    ap.add_argument("--model")
    args = ap.parse_args()
    custom = args.input.resolve() != DEFAULT.resolve() or args.grades is not None
    if custom and not args.out:
        ap.error("Dùng --out riêng cho lần chấm mới")
    path = args.out or OUT
    grades = args.grades if custom else GRADES
    if custom and (
        path.resolve() == OUT.resolve()
        or any((path / f).exists() for f in ("review.csv", "scores.json", "report.md"))
    ):
        ap.error("Dùng thư mục kết quả mới để bảo toàn phiếu cũ")
    gold, rows = load_rows(args.input, args.system, args.model)
    if grades:
        with grades.open(encoding="utf-8-sig", newline="") as f:
            complete_review(rows, csv.DictReader(f))
    stats = rw.export(path, gold, rows)
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    meta = dict(
        predictions=digest(args.input),
        rubric=digest(rw.RUBRIC),
        grades=digest(grades) if grades else None,
        scoring=digest(Path(__file__)),
        base_scoring=digest(ROOT / "score_realworld.py"),
        review="AI technical review"
        if not custom
        else "external grades"
        if grades
        else "pending",
        system=args.system,
        model=args.model,
    )
    (path / "manifest.json").write_text(json.dumps(meta, indent=2), encoding="utf8")
    with (path / "report.md").open("a", encoding="utf8") as f:
        f.write(
            "\nLượt rà soát kỹ thuật do AI chấm, cần người chấm độc lập đối chiếu.\n"
            if not custom
            else "\nXem nguồn phiếu trong manifest.json.\n"
        )
    print(stats["review"])


if __name__ == "__main__":
    main()
