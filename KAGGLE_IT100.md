# IT100 v1.1 qua Kaggle Model Proxy

Chạy trong thư mục dự án, Python 3.12. Dùng `requirements-kaggle.txt` để cài thêm thư viện cho Kaggle. Môi trường đã thử dùng Kaggle CLI 2.2.5. Đăng nhập Kaggle bằng công cụ chính thức trên máy, không ghi token vào source code. Runner lấy token tạm thời từ Kaggle SDK trong bộ nhớ. Không có đường chuyển sang tài khoản OpenAI hoặc Gemini trả phí.

## Kiểm tra offline

```powershell
python -B run_kaggle_it100.py
python -B unittest test_kaggle_it100
python -B report_kaggle_it100.py
```

Lệnh đầu chỉ đọc trạng thái. Lệnh cuối yêu cầu đủ 400 kết quả và chấm lại bằng benchmark.score, không gọi model. [Bảng điểm](report/Kaggle_IT100_v1_1.md) gồm thêm 100 kết quả Rule-based đã lưu. [CSV](results/kaggle_it100_v11.csv) lưu dự đoán, nhãn và các thành phần điểm.

## Tiếp tục phiên bị gián đoạn

Chỉ dùng khi có quyền sử dụng quota miễn phí của tài khoản. Xem [hướng dẫn Kaggle Benchmarks](https://github.com/Kaggle/kaggle-cli/blob/main/docs/benchmarks.md). Không bật thanh toán hay nhập khóa của nhà cung cấp khác.

```powershell
kaggle benchmarks quota
python -B run_kaggle_it100.py --live --workers 10
```

- Dùng checkpoint riêng [kaggle_it100_v11.json](results/kaggle_it100_v11.json). Dữ liệu và mã chấm v1.1 được kiểm tra SHA-256. Mỗi khóa gồm case_id, system và model. Có hai model `google/gemini-3-flash-preview` và `openai/gpt-5.4-nano-2026-03-17` với hai chế độ direct và hybrid. Mỗi chế độ có 100 câu. Không trộn checkpoint Gemini riêng hoặc dữ liệu v1.
- File lock ngăn hai runner ghi cùng lúc. Ghi trạng thái pending trước khi gửi và cập nhật sau từng kết quả bằng tệp tạm. Nếu bị ngắt, phản hồi chưa kịp lưu có thể phải gửi lại. Không thể bảo đảm máy chủ chưa tính quota cho lượt gián đoạn. Trạng thái completed được bỏ qua dù điểm thấp. Khi kết nối không ổn định, có thể dùng --workers 2 và --limit 10 để giới hạn số lần gửi của lần khởi động đó.
- Runner kiểm tra số dư trước khi gửi từng cụm, dự phòng 0,05 USD mỗi yêu cầu đang chạy và sắp gửi, dừng nếu dự kiến vượt 8 USD sử dụng trong ngày hoặc lấn vào phần dự phòng 2 USD ở một trong hai hạn mức. Giới hạn cục bộ là ước lượng, số dư thật do Kaggle quản lý. Dừng khi không xác định được số dư. Dùng lại lệnh sau khi quota được cấp lại. Không chạy song song nhiều chương trình tiêu cùng quota.
- Mỗi lần gửi lưu dấu thời gian, mã băm adapter, thời gian xử lý và thông tin usage nếu nhận được. Lỗi mạng, lỗi cú pháp, dữ kiện sai kiểu và đoạn trích không khớp có thể được thử lại. Không chấp nhận answer trống. Không tự điền ngày, thêm điều luật, sửa thông tin trái với câu hỏi hoặc thay đổi Ground Truth. Chuỗi boolean và tên phương tiện trùng chính xác với danh mục có thể chuyển thành kiểu tương ứng trước khi kiểm tra bằng llm.validate_analysis.
- [Bộ câu hỏi gốc của lần chạy](data/independent_100_v1_1.json) chưa được thẩm định pháp lý độc lập. Không dùng câu trả lời của model làm tư vấn pháp luật. Cần chú ý các trường hợp cùng câu trả lời có nội dung tự do và trường JSON mâu thuẫn, bộ chấm định lượng so khớp trường cấu trúc.

## Phiên bản trong lần chạy đã lưu

- [Lịch sử chỉ dẫn](report/Kaggle_prompt_versions.json) ghi ba phiên bản. 37 kết quả đầu dùng chỉ dẫn ban đầu, 356 dùng định dạng chặt hơn, 7 kết quả còn lỗi được thử lại với schema dữ kiện phân kiểu hoặc tăng giới hạn đầu ra và giảm reasoning effort của Gemini direct. Không chọn lại phản hồi theo điểm.
- Nếu có bản ghi error trước khi đạt trần 9 lần gửi, dùng --retry-errors kèm --live. Lần này cả 400 bản ghi đã hoàn tất. Không cần chạy lại.
- Không nên suy ra năng lực chung từ điểm 4/100 của GPT-5.4 Nano direct. Model hỏi lại 95 lần, trả no_data 5 lần, không có câu nào đưa chế tài. Gemini direct khớp trạng thái 92 lần nhưng khớp chính xác tập căn cứ ở 3/83 câu có căn cứ. Điểm Hybrid phản ánh cả vai trò của CSTT và Inference Engine.
