"""Review H30 against archived source excerpts without producing predictions."""

import csv, json, re
from datetime import datetime
from verify_holdout30 import ROOT, GOLD, read, verify, read_workbook, WORKBOOK

NOTES = [
    "Buồng lái có 4 người trong khi chỉ cho phép 3, kể cả tài xế.",
    "Xe sau đã xin vượt, đủ an toàn để nhường và không gây tai nạn.",
    "Chưa gắn thẻ đầu cuối, đi vào làn chỉ dành cho ETC.",
    "Người đạp xe chuyển hướng mà không báo trước.",
    "Mô tô vượt 9 km/h thuộc khoảng từ 5 đến dưới 10, không gây tai nạn. Câu không dấu.",
    "Tài xế để người đu bám ngoài xe đang chạy. Sau mốc sửa đổi, cần cả khoản 10 Điều 19 NĐ238.",
    "Hai xe ngựa kéo đi song song. Đạt ngưỡng hai xe, không dùng ngưỡng của xe đạp.",
    "Người được kéo có thêm hành khách ngoài người điều khiển. Câu hỏi hướng tới tài xế xe kéo.",
    "Hỏi giờ làm việc của cơ quan, không truy vấn xử phạt.",
    "Đã xác định nghĩa vụ nhường ở đường hẹp. Chưa rõ hậu quả do chính hành vi nên cần tai_nan.",
    "Dừng trên phần dành cho người đi bộ qua đường, không có tai nạn.",
    "Mô tô đi dưới tốc độ tối thiểu ghi trên biển. Không nhầm với hành vi vượt tốc độ.",
    "Rẽ nhưng không nhường xe đối diện có quyền đi trước. Đã loại tai nạn.",
    "Đỗ xe đạp trên cầu và có cản trở lưu thông.",
    "Đưa xe rời vị trí đỗ không báo hiệu, không phải lỗi đỗ nơi cấm.",
    "Chuyển làn sát xe bên cạnh, ngoài cao tốc, không tai nạn. Sau mốc sửa đổi, cần khoản 2 Điều 19 NĐ238.",
    "Lùi trên phố một chiều ngoài cao tốc, không tai nạn.",
    "Người lái xe đạp chỉ dùng bánh sau, không suy sang mô tô.",
    "Cá nhân ngồi giữa lòng đường và gây cản trở.",
    "Ba xe đạp thành hàng ngang, đúng cận dưới.",
    "Yêu cầu bản đồ đường đang sửa chữa, ngoài phạm vi.",
    "Đã xác định lạng lách khi điều khiển xe đạp, thiếu ngày áp dụng.",
    "Thiếu biển báo đầu xe kéo, không nhầm với hành khách trên xe được kéo. Thiếu ngày.",
    "Trực tiếp cầm và sử dụng điện thoại khi đạp xe, thiếu ngày.",
    "Mô tô ba bánh lùi không báo hiệu, không gây tai nạn.",
    "Bảo hành pin là câu hỏi dịch vụ, không phải mức xử phạt.",
    "Hoàn học phí là câu hỏi hợp đồng, không thuộc CSTT.",
    "Không giữ 40 m theo biển yêu cầu. 25 m là khoảng cách thực, không tai nạn, ngoài cao tốc.",
    "Chủ thể là người đi bộ, ván cồng kềnh thực sự gây cản trở.",
    "Mô tô từ đường nhánh không giảm tốc hoặc dừng và không nhường đường, không gây tai nạn.",
]
# Independent transcription of source annotations, H001..H030. Amounts in thousands.
EXPECTED = [
    (600, 800, 0, "168:6:2:b"),
    (2000, 3000, 2, "168:6:4:d 168:6:16:a"),
    (2000, 3000, 2, "168:6:4:a 168:6:16:a"),
    (100, 200, 0, "168:9:1:b"),
    (400, 600, 0, "168:7:2:b"),
    (4000, 6000, 6, "168:6:5:p 168:6:16:c 238:19:10:"),
    (150, 250, 0, "168:11:1:đ"),
    (800, 1000, 2, "168:6:3:i 168:6:16:a"),
    "no_data",
    "tai_nan",
    (400, 600, 0, "168:7:2:e"),
    (200, 400, 0, "168:7:1:k"),
    (4000, 6000, 0, "168:6:5:m"),
    (100, 200, 0, "168:9:1:k"),
    (400, 600, 0, "168:6:1:b"),
    (600, 800, 0, "168:6:2:a 238:19:2:"),
    (2000, 3000, 0, "168:6:4:e"),
    (300, 400, 0, "168:9:3:b"),
    (200, 250, 0, "168:12:2:a"),
    (100, 200, 0, "168:9:1:g"),
    "no_data",
    "event_date",
    "event_date",
    "event_date",
    (200, 400, 0, "168:7:1:c"),
    "no_data",
    "no_data",
    (2000, 3000, 0, "168:6:4:l"),
    (400, 600, 0, "168:10:2:b"),
    (2000, 3000, 2, "168:7:6:c 168:7:13:a"),
]


def review():
    verify()
    sources = read(ROOT / "results/official_excerpts.json")
    workbook = read_workbook(WORKBOOK)[0]
    data = read(GOLD)
    report = []
    for i, (x, spec, note) in enumerate(
        zip(data["cases"], EXPECTED, NOTES, strict=True), 1
    ):
        key = x["target_case"]
        g = x["expected"]
        refs = g["citations"]
        parts = re.findall(r"\b\d+/\d+/\d{4}\b", x["question"])
        date = (
            datetime.strptime(parts[0], "%d/%m/%Y").date().isoformat()
            if len(parts) == 1
            else None
        )
        valid = x["id"] == f"H{i:03d}" and date == x["scenario_date"]
        excerpt, url, amended, url2 = sources[key] if key else ("", "", "", "")
        if isinstance(spec, tuple):
            low, high, points, reference = spec
            fine = dict(
                kind="fine",
                minimum=low * 1000,
                maximum=high * 1000,
                points=points,
                license_months=None,
                confiscated=[],
            )
            valid &= g == dict(
                status="answer",
                case_id=key,
                penalty=fine,
                citations=reference.split(),
                missing=[],
            )
            valid &= refs == x["source_basis"] and url == data["sources"]["168"]["url"]
            valid &= all(
                f"{n * 1000:,}".replace(",", ".") in excerpt.splitlines()[0]
                for n in (low, high)
            )
            valid &= ("\n\n" + refs[0].split(":")[-1] + ")") in excerpt
            if points:
                valid &= bool(re.search(r"0?" + str(points) + r"\s+điểm", excerpt))
            if amended:
                valid &= (
                    url2 == data["sources"]["238"]["url"]
                    and date >= "2026-08-15"
                    and amended.startswith(refs[-1].split(":")[2] + ".")
                )
        else:
            status = "no_data" if spec == "no_data" else "clarify"
            valid &= g == dict(
                status=status,
                case_id=None,
                penalty=None,
                citations=[],
                missing=[] if status == "no_data" else [spec],
            )
            valid &= bool(key) == (status == "clarify") and (
                spec != "event_date" or not parts
            )
        report.append(
            dict(
                id=x["id"],
                status=g["status"],
                case=key,
                row=workbook[key].row if key else "",
                event_date=date,
                missing="|".join(g["missing"]),
                citations="|".join(refs),
                basis_only="|".join(x["source_basis"]),
                source=url,
                amendment=url2,
                review="OK" if valid else "CHECK",
                note=note,
            )
        )
    return report


if __name__ == "__main__":
    rows = review()
    file = ROOT / "report/H30_review.csv"
    with file.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    failed = [r["id"] for r in rows if r["review"] != "OK"]
    print("Reviewed", len(rows), "Check", failed)
    if failed:
        raise SystemExit(1)
