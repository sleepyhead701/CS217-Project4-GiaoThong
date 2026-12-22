"""Tổng hợp checkpoint IT100, không gọi API và không chỉnh sửa nhãn."""
import json
from collections import Counter
from run_independent import verify, DATA, OUT, ROOT
from benchmark import load_dataset, score, summarize, run_config
from gemini_queue import MODELS


def report():
    verify()
    dataset = load_dataset(DATA)
    cases = {x["id"]: x for x in dataset["cases"]}
    doc = json.loads(OUT.read_text("utf8"))
    rows = doc["records"]
    if doc["configuration"] != run_config(DATA, dataset["cases"], MODELS):
        raise ValueError("Checkpoint khác cấu hình IT100")
    if len(rows) != 500 or len({(r["case_id"], r["model"], r["system"]) for r in rows}) != 500:
        raise ValueError("Thiếu hoặc trùng mã")
    for r in rows:
        if r["state"] == "completed" and score(cases[r["case_id"]], r["prediction"], dataset["sources"]) != r["scores"]:
            raise ValueError("Sai điểm đã lưu " + r["case_id"])
    summary = summarize(dataset["cases"], rows)
    if summary != doc["summary"]:
        raise ValueError("Bảng tổng hợp không khớp")
    lines = ["# Project 4 — Independent Test Set IT100 v1", "",
             "[100 câu](../data/independent_questions.md) · [Nguồn từng câu](../data/independent_sources.md) · "
             "[Ground Truth](../data/independent_100.json) · [Checkpoint](../results/independent_100.json)", "",
             "## Phương pháp", "",
             "Đánh giá một lượt hỏi, không bổ sung thủ công dữ kiện. Dùng cùng câu, cùng bộ chấm và cùng Ground Truth cho rules, direct và hybrid. Chỉ câu hỏi được chuyển vào bước dự đoán cùng ngữ cảnh của từng phương pháp. Không đưa nhãn hoặc mã tình huống đích vào prompt.",
             "", "Bộ này gồm 78 answer, 5 clarify, 5 excluded, 10 no_data và 2 version_gap. 78 câu có chế tài bao phủ 53 mã. 35 mã đầu chưa có trong nhãn của 61 câu cũ. Không có câu trùng sau chuẩn hóa với 112 mục so sánh từ bộ cũ, Challenge, Holdout, Paraphrasing và sheet Câu hỏi mẫu. Kiểm tra này không loại trừ tương đồng về nghĩa.",
             "", "Các câu do AI tự soạn, dùng chung bảng pháp luật với CSTT. Tập này đo khả năng tổng quát hóa sang cách viết và tình huống khác trong corpus. Chưa có thẩm định độc lập. Không sửa luật theo IT100 rồi báo cáo kết quả mới như một phép thử mù.",
             "", "## Kết quả", "", "| Phương pháp | Model | Chấm được | Lỗi | Chờ | Đạt | Pass Rate | Unsafe Answers |",
             "|---|---|---:|---:|---:|---:|---:|---:|"]
    for s in sorted(summary, key=lambda s:(s["model"],s["system"])):
        group = [r for r in rows if r["model"] == s["model"] and r["system"] == s["system"]]
        passed = sum(r.get("scores",{}).get("passed",False) for r in group)
        rate = "—" if s["not_run"] else f"{passed}%"
        unsafe = s["metrics"]["unsafe_answers"] if s["completed"] else "—"
        lines.append(f"| {s['system']} | {s['model'] or 'Cục bộ'} | {s['completed']} | {s['errors']} | {s['not_run']} | {passed if s['completed'] else '—'} | {rate} | {unsafe} |")
    lines += ["", "Pass Rate tính trên 100 câu khi không còn lượt chờ. Lỗi không đạt. Unsafe Answers chỉ đếm phản hồi đưa ra chế tài khi nhãn chưa cho phép kết luận. Bộ chấm cũ chấp nhận hỏi thêm trường ngoài nhãn.", "",
              "## Rule-based theo nhóm", "", "| Nhóm | Số câu | Đạt | Trả no_data | Hỏi lại |", "|---|---:|---:|---:|---:|"]
    for category in dict.fromkeys(x["category"] for x in cases.values()):
        subset = [r for r in rows if r["system"]=="rules" and r["category"]==category]
        stats = Counter(r["prediction"]["status"] for r in subset)
        lines.append(f"| {category} | {len(subset)} | {sum(r['scores']['passed'] for r in subset)} | {stats['no_data']} | {stats['clarify']} |")
    lines += ["", "Trong 78 câu cần chế tài, Rule-based trả no_data 50 lần, hỏi lại 15 lần và đưa ra chế tài 13 lần, trong đó 12 lần đúng. IT051 bị hiểu sai cụm “ko gây tai nan”. IT093 cần xác nhận quan hệ gây tai nạn nhưng hệ thống kết luận đã gây tai nạn.",
              "", "Kết quả 23/100 so với 61/61 trên bộ regression cho thấy độ nhạy với phân bố đầu vào. Khác biệt gồm cả độ phủ hành vi, cách diễn đạt và yêu cầu trả lời ngay. Không thể quy toàn bộ chênh lệch cho overfitting.",
              "", "## Tái lập", "", "Chạy từ thư mục dự án bằng Python 3.12. Lệnh đầu tạo hoặc kiểm tra checkpoint offline. Lệnh thứ hai dùng API thật, chỉ chạy trên project Free Tier chưa bật thanh toán. Lệnh cuối cập nhật bảng này.", "",
              "~~~powershell", "python run_independent.py", "python -X utf8 run_independent.py --live", "python report_independent.py", "~~~", "",
              "Giữ nguyên checkpoint để tiếp tục sau gián đoạn. Thêm --retry-errors nếu cần chạy lại lượt lỗi. Quota cục bộ theo model là 2 RPM, 125.000 TPM ước lượng và 244 RPD. Các checkpoint không chia sẻ bộ đếm. Quota thực tế do Google áp dụng cho project."]
    target = ROOT / "report/Independent_100.md"
    target.write_text("\n".join(lines)+"\n",encoding="utf8",newline="\n")
    print(target)


if __name__ == "__main__":
    report()
