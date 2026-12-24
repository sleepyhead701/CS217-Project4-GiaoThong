# Kiểm tra và diễn giải kết quả

## Ba việc có thể làm sau khi tải mã nguồn

Chạy từ thư mục chứa `app.py`. Nếu dùng môi trường ảo, kích hoạt môi trường hoặc thay `python` bằng đường dẫn đến Python trong đó. Không cần khóa để chạy các lệnh dưới đây.

| Mục đích | Lệnh |
|---|---|
| Kiểm tra dự đoán V3, xem cả năm cấu hình | `python -B -X utf8 benchmark_300/verify_v3.py --all` |
| Đối chiếu bảng RC2 với từng dự đoán | `python -B -X utf8 benchmark_300/verify_results.py` |
| Kiểm tra bộ đề và đối chiếu nguồn RC2 | `python -B -X utf8 benchmark_300/verify_rc2_source.py --audit` |

Hai lệnh đầu chỉ dùng thư viện chuẩn Python. Lệnh thứ ba cần openpyxl trong `requirements.txt`. Một lần kiểm tra thành công xác nhận tính nhất quán của các tệp và cách tính điểm. Chất lượng pháp lý của đáp án cần được thẩm định riêng.

## Kiểm thử phần mềm

Sau khi cài `requirements.txt`, chạy các lệnh sau từ thư mục gốc dự án.

```powershell
python -B -X utf8 -m unittest discover -s tests
python -B -X utf8 -m unittest discover -s benchmark_300 -p "test_*.py"
```

Bộ kiểm thử ứng dụng dùng Streamlit AppTest, kiểm tra tiếp nhận câu hỏi, bổ sung thông tin, từ chối kết luận sớm, hiển thị đồ thị và xử lý lỗi dịch vụ. Giữ biến `RUN_LLM_LIVE` ở trạng thái chưa đặt hoặc bằng 0 để tắt kiểm thử gọi OpenAI thật. Một số ca được bỏ qua nếu thiếu SDK Kaggle hoặc bộ lưu pilot riêng.

## Một bộ đề, hai mốc kết quả

- **RC2** là lần chạy mô hình chính thức trên Traffic 300. [Báo cáo RC2](../benchmark_300/results_rc2/REPORT.md) ghi lại cấu hình, lần thử lại, lỗi kỹ thuật và khác biệt về mã nhãn.
- **V3** là lần kiểm tra sau khi xem lỗi RC2 và cải thiện suy diễn. Hệ luật chạy lại tại máy, hai cấu hình Hybrid dùng dữ kiện mô hình đã trả về, hai cấu hình độc lập giữ nguyên dự đoán. Nhóm giữ cùng đáp án và tiêu chí chấm.
- Phần mềm cho phép chọn mô hình khi demo. Bảng thực nghiệm chỉ so sánh những cấu hình cụ thể có dự đoán đã lưu.

Trong V3, thiết lập `benchmark_defaults=True` cho phép xét giả định không có tai nạn trong một số tình huống được giao thức coi là thông thường, khi chỉ còn thiếu dữ kiện này và các điều kiện bảo vệ đã thỏa. Demo đặt `benchmark_defaults=False`. Truy vấn trực tiếp có thể dẫn đến câu hỏi bổ sung.

## Cách đọc tỷ lệ đạt

Ví dụ VN023 hỏi về việc đạp xe và dùng điện thoại. Hệ luật hỏi bổ sung, Hybrid GPT báo không có dữ liệu phù hợp, Hybrid Gemini khớp đáp án. Chạy `python -B -X utf8 benchmark_300/verify_v3.py --case VN023` để xem các trường sai. Trong kết quả, `1.status` chỉ trường trạng thái ở lượt đầu.

Hybrid Gemini tăng từ 177 lên 236 câu đạt. Sau khi đã xem kết quả RC2, nhóm chia bộ đề theo mã câu. Trong 189 câu dùng cho phát triển, số đạt tăng từ 112 lên 166. Trong 111 câu còn lại, số đạt tăng từ 65 lên 70. Do vậy, 78,67% là kết quả chấm lại trên cùng bộ đề. Cần dữ liệu độc lập để đánh giá khả năng khái quát.

## Phục dựng thí nghiệm cũ

[Kiểm tra nguồn RC2](../benchmark_300/verify_rc2_source.py) đối chiếu mã băm của các tệp gốc, gồm giao diện trước V3 và dữ liệu so sánh cũ được lưu ở [rc2_reference](../benchmark_300/rc2_reference/README.md). Thêm `--audit` để dựng cây thư mục gốc trong thư mục tạm và chạy kiểm tra độ trùng. Thêm `--strict-env` để đối chiếu cả phiên bản Python và gói theo [khóa RC2](../benchmark_300/execution.lock.json).

Chỉ người có kho phản hồi gốc mới có thể chạy lại bước chuyển đổi Hybrid. [replay_v3.py](../benchmark_300/replay_v3.py) đọc `traffic300_official_rc2/calls.sqlite` bên cạnh thư mục dự án ở chế độ chỉ đọc và yêu cầu môi trường RC2. Dùng `--output` với một thư mục mới bên ngoài kho để tái tạo cả 300 câu. Không ghi đè kết quả công bố. Dữ liệu thô này không được phân phối cùng dự án.
