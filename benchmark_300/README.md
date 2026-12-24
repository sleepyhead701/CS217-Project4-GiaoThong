# Traffic 300

[Đọc kết quả V3](REPORT.md) · [Xem lần chạy RC2](results_rc2/REPORT.md) · [Phương pháp và giới hạn](../docs/EVALUATION.md)

Bộ đánh giá gồm 300 tình huống với 330 lượt theo kịch bản. Có 220 tình huống kết luận ngay, 30 tình huống cần hỏi thêm và 50 tình huống xử lý ngoại lệ, mâu thuẫn, thiếu phiên bản, ngoài phạm vi hoặc cần tách câu. Tập tình huống phủ 173 mã hành vi.

## Kiểm tra kết quả trên máy

Từ thư mục gốc của dự án, dùng Python 3.12.

```powershell
python -B -X utf8 benchmark_300/verify_v3.py
python -B -X utf8 benchmark_300/verify_v3.py --groups --case VN023
python -B -X utf8 benchmark_300/verify_results.py
```

Lệnh đầu kiểm tra cả 5 cấu hình và hiển thị 3 cấu hình dùng trên slide. Thêm `--all` để hiện cả hai mô hình độc lập. Thêm `--groups` để xem từng nhóm. Dùng `--case VN001` đến `--case VN300` để xem lỗi của một tình huống. Các lệnh này chỉ đọc tệp tại máy.

## Dữ liệu và nguồn

| Tệp | Nội dung |
|---|---|
| [Câu hỏi](dataset/questions.jsonl) | Mã và câu hỏi lượt đầu |
| [Đáp án](dataset/gold.json) | Tình huống, lượt bổ sung, kết quả kỳ vọng và nguồn |
| [Phiếu duyệt](dataset/review.xlsx) | Bảng đọc và rà soát thủ công |
| [Giao thức](protocol.md), [bộ chấm](evaluate.py) | Quy tắc và cách đối chiếu theo từng trường |
| [Điểm RC2](results_rc2/summary.json), [CSV](results_rc2/comparison.csv) | Kết quả lần chạy ban đầu |
| [Điểm V3](review_v3/summary.json), [mã băm](review_v3/checksums.json) | Kết quả sau hiệu chỉnh, câu đạt thêm và lỗi |
| [Dữ liệu đối chiếu RC2](rc2_reference/README.md) | Bản giao diện cũ và tệp cần thiết để kiểm tra tính toàn vẹn |

Các tệp [pilot](PILOT_REPORT.md), [chuẩn bị chạy](EXECUTION.md), [cấu hình](config.json) và [manifest](dataset/manifest.json) phản ánh thời điểm lập thí nghiệm. Những nhãn “chờ duyệt” trong bản gốc thuộc giai đoạn trước lần chạy chính thức. Không sửa các tệp gốc để thay đổi điểm hoặc tạo lại khóa. Kiểm tra bản gốc từ V3 bằng `verify_rc2_source.py`.
