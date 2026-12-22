"""Đánh giá truy xuất RealWorld-50 bằng Engine local. Không gọi API."""
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from statistics import mean
from urllib.parse import urlsplit

from engine import Engine

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SOURCE = DATA / "realworld_50.json"
GROUPS = {
    "retrieval": "Truy xuất hành vi",
    "boundary": "Tình huống cần xem xét riêng",
    "other": "Ngoài phạm vi tra mức phạt",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def normalize(text):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold()))


def validate(dataset, engine):
    rows = dataset["cases"]
    if Counter(x["group"] for x in rows) != {"retrieval": 33, "boundary": 10, "other": 7}:
        raise ValueError("Sai phân bố nhóm đánh giá")
    if [x["id"] for x in rows] != [f"RW{i:02d}" for i in range(1, 51)]:
        raise ValueError("Cần đủ RW01 đến RW50 theo thứ tự")
    previous = set()
    for name in ("evaluation", "challenge", "holdout", "independent_100"):
        previous.update(normalize(x["question"]) for x in read(DATA / f"{name}.json")["cases"])
    urls, seen = set(), set()
    for row in rows:
        src = row["source"]
        url = urlsplit(src["url"])
        key = (url.hostname, url.path.rstrip("/"))
        q = normalize(row["question"])
        ids = row["reference_case_ids"]
        if not q or q in previous or q in seen:
            raise ValueError(f"Câu trống hoặc trùng ở {row['id']}")
        if (url.scheme != "https" or not url.hostname or not url.path or key in urls
                or not src["title_excerpt"] or not src["publisher"]
                or date.fromisoformat(src["published_on"]) > date.fromisoformat(dataset["collected_on"])):
            raise ValueError(f"Nguồn chưa hợp lệ ở {row['id']}")
        if (row["group"] not in GROUPS or (row["group"] == "retrieval") != bool(ids)
                or len(ids) != len(set(ids)) or not set(ids).issubset(engine.cases)):
            raise ValueError(f"Kiểm tra nhãn ở {row['id']}")
        seen.add(q)
        urls.add(key)


def evaluate(engine, row):
    question = row["question"]
    candidates = set(engine.candidates(question))
    answer = engine.answer(question)
    targets = set(row["reference_case_ids"])
    hits = candidates & targets
    return dict(id=row["id"], candidate_ids=sorted(candidates),
                matched_ids=sorted(hits), hit=bool(hits) if targets else None,
                recall=len(hits) / len(targets) if targets else None,
                status=answer.status, case_ids=list(answer.case_ids),
                missing=list(answer.missing), response=answer.text)


def render(dataset, results, summary):
    rows = dataset["cases"]
    sources = Counter(x["source"]["publisher"] for x in rows)
    doc = [
        "# RealWorld-50 · Câu hỏi giao thông từ nguồn công khai", "",
        f"Thu thập ngày {dataset['collected_on']}. Có 50 tình huống từ 50 URL riêng. "
        "Mỗi URL dẫn đến bài đăng chứa câu hỏi. Bản tiếng Việt trong tập test đã được diễn đạt lại, "
        "có thể rút gọn về một ý hỏi. Không lưu tên người hỏi.", "",
        "Nguồn gồm " + ", ".join(f"{x} ({n})" for x, n in sources.most_common()) + ".", "",
        "Mẫu được chọn có chủ đích từ chuyên mục hỏi đáp và bài báo thuật lại thắc mắc của bạn đọc. "
        "Không thể xác minh độc lập danh tính hay sự việc. Nguồn có thể được biên tập và nhiều bài có trước năm 2025. "
        "Ngày trong bảng là ngày đăng. Không lấy ngày này làm ngày vi phạm, không dùng lời tư vấn cũ làm đáp án.", "",
        "## Cách đánh giá", "",
        "Chạy `python evaluate_realworld.py` tại thư mục gốc. Chương trình chỉ truyền nội dung câu hỏi cho Engine. "
        "Khi thử mô hình khác, dùng [tệp chỉ chứa ID và câu hỏi](realworld_50_blind.jsonl). "
        "Giữ riêng [nhãn và nguồn](realworld_50.json) khi chạy suy luận. "
        "Không dùng tập này để bổ sung alias, viết luật hoặc chọn prompt trước khi so sánh.", "",
        "Các mã tham chiếu biểu thị hành vi liên quan trong Bảng vi phạm. Một câu có thể liên quan nhiều vai trò, "
        "nhiều hành vi hoặc nhiều ngưỡng khi thiếu số đo. Đây là nhãn truy xuất đề xuất, chưa có chuyên gia thẩm định. "
        "Xem [kết quả offline](../report/RealWorld_50.md) và [bảng đối chiếu từng câu](../results/realworld_50.csv).", "",
    ]
    descriptions = {
        "retrieval": "Đo mức bao phủ của tập ứng viên. Với câu nhiều ý chỉ chấm các mã đã ghi, xem cột lưu ý.",
        "boundary": "Đọc phản hồi để kiểm tra điều kiện, ngoại lệ và cách hỏi lại. Không tự động gán một lỗi theo từ khóa.",
        "other": "Kiểm tra hệ thống có nêu đúng giới hạn dữ liệu và tránh suy diễn mức phạt cho câu hỏi khác mục tiêu hay không.",
    }
    for group, label in GROUPS.items():
        subset = [x for x in rows if x["group"] == group]
        doc.extend([f"## {label} ({len(subset)})", "", descriptions[group], "",
                    "| ID | Câu hỏi | Nguồn và ngày đăng | Mã tham chiếu | Lưu ý |",
                    "|---|---|---|---|---|"])
        for x in subset:
            s = x["source"]
            link = f"[{s['publisher']}]({s['url']}) · {s['published_on']}"
            doc.append(f"| {x['id']} | {x['question']} | {link} | {', '.join(x['reference_case_ids']) or '—'} | {x['review_note']} |")
        doc.append("")
    (DATA / "realworld_50.md").write_text("\n".join(doc), encoding="utf-8")
    (DATA / "realworld_50_blind.jsonl").write_text("".join(
        json.dumps(dict(id=r["id"], question=r["question"]), ensure_ascii=False) + "\n" for r in rows
    ), encoding="utf-8")
    with (ROOT / "results/realworld_50.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Nhóm", "Chủ đề", "Câu hỏi", "URL", "Ngày đăng", "Mã tham chiếu",
                         "Mã ứng viên", "Mã khớp", "Trạng thái", "Phản hồi", "Lưu ý khi chấm"])
        for x, y in zip(rows, results):
            writer.writerow([x["id"], GROUPS[x["group"]], x["category"], x["question"], x["source"]["url"],
                             x["source"]["published_on"], ", ".join(x["reference_case_ids"]),
                             ", ".join(y["candidate_ids"]), ", ".join(y["matched_ids"]),
                             y["status"], y["response"], x["review_note"]])

    report = [
        "# RealWorld-50 · Kết quả Rule-based offline", "",
        "Chạy bằng `python evaluate_realworld.py` trên [bộ câu hỏi có nguồn](../data/realworld_50.md). "
        "Không gọi LLM. Hai bước được ghi riêng là tìm ứng viên bằng Engine.candidates và trả lời bằng Engine.answer.", "",
        "## Truy xuất trước suy luận", "",
        "| Chỉ số | Kết quả |", "|---|---:|",
        f"| Có ít nhất một mã tham chiếu trong tập ứng viên | {summary['hits']}/{summary['n']} ({summary['hit_rate']:.1%}) |",
        f"| Có đủ mọi mã tham chiếu | {summary['full']}/{summary['n']} |",
        f"| Macro Recall (trung bình tỉ lệ mã tìm được trên từng câu) | {summary['macro_recall']:.1%} |",
        f"| Số ứng viên trung bình trên câu có nhãn | {summary['mean_candidates']:.2f} |", "",
        "Engine trả về tập ứng viên không xếp hạng. Tập càng rộng càng dễ chứa mã liên quan. "
        "Các chỉ số trên không đo độ đúng của câu trả lời, mức tiền, trừ điểm hay trích dẫn. "
        "Không so trực tiếp các tỉ lệ này với Accuracy của IT100.", "",
        "Các câu không tìm thấy mã tham chiếu nào gồm " + (", ".join(summary["misses"]) or "0 câu") + ".", "",
        "## Trạng thái đầu ra của cả 50 câu", "",
        "| Nhóm | Số câu | Trạng thái và số lượng |", "|---|---:|---|",
    ]
    for g, label in GROUPS.items():
        counts = Counter(y["status"] for x, y in zip(rows, results) if x["group"] == g)
        report.append(f"| {label} | {sum(counts.values())} | " + ", ".join(f"{k} ({v})" for k, v in sorted(counts.items())) + " |")
    report.extend(["", "Trạng thái chỉ mô tả phản hồi quan sát được. Hãy đọc [bảng đối chiếu](../results/realworld_50.csv) "
                   "để xem hệ thống có hỏi đủ dữ kiện, phân biệt đúng vai trò và tránh khẳng định khi thiếu căn cứ hay không. "
                   "Để chấm mức phạt và điều khoản, cần lập đáp án pháp lý độc lập theo thời điểm áp dụng, "
                   "chấp nhận yêu cầu bổ sung dữ kiện khi câu gốc còn thiếu.", "",
                   "Không phát hiện câu trùng sau khi chuẩn hóa Unicode, chữ hoa, dấu câu và khoảng trắng với "
                   "evaluation, challenge, holdout và IT100. Các tình huống có thể trùng ý. "
                   "Chưa loại trừ việc LLM đã gặp bài đăng trong dữ liệu huấn luyện.", "",
                   "SHA-256 của bộ câu hỏi kèm nhãn và nguồn", "", summary["sha256"], ""])
    (ROOT / "report/RealWorld_50.md").write_text("\n".join(report), encoding="utf-8")


def main():
    dataset = read(SOURCE)
    engine = Engine()
    validate(dataset, engine)
    results = [evaluate(engine, row) for row in dataset["cases"]]
    scored = [x for x in results if x["hit"] is not None]
    summary = dict(n=len(scored), hits=sum(x["hit"] for x in scored),
                   hit_rate=mean(x["hit"] for x in scored),
                   full=sum(x["recall"] == 1 for x in scored),
                   macro_recall=mean(x["recall"] for x in scored),
                   mean_candidates=mean(len(x["candidate_ids"]) for x in scored),
                   misses=[x["id"] for x in scored if not x["hit"]],
                   sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    for folder in ("report", "results"):
        (ROOT / folder).mkdir(exist_ok=True)
    (ROOT / "results/realworld_50.json").write_text(
        json.dumps(dict(summary=summary, results=results), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    render(dataset, results, summary)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
