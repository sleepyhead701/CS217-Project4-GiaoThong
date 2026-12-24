# Traffic 300 · Kiểm tra ngoại tuyến RC2

**Chờ duyệt.** Chi phí phát sinh ở bước này là **0 USD**. Không gửi yêu cầu mới tới Kaggle và chưa chạy cấu hình nào trên tập thi. Giữ nguyên RC1 của bộ dữ liệu, đáp án và bộ chấm. RC2 là phiên bản mã chạy để nhóm xem xét.

## Kết quả chấm lại pilot

Dùng nguyên 20 bản ghi của 5 câu riêng trong [pilot cũ](PILOT_REPORT.md). Mỗi cấu hình có 5 lượt. Các cột lỗi và sai phản ánh lần chấm lại.

| Cấu hình | Đạt cũ | Đạt sau chuẩn hóa | Sai nội dung | Trích dẫn không hợp lệ | HTTP 400 |
|---|---:|---:|---:|---:|---:|
| Gemini 3 Flash Preview | 2 | 2 | 2 | 0 | 1 |
| GPT-5.4 nano | 0 | 0 | 4 | 0 | 1 |
| Hybrid Gemini | 4 | 5 | 0 | 0 | 0 |
| Hybrid GPT | 2 | 3 | 1 | 1 | 0 |
| **Tổng** | **8** | **10** | **7** | **1** | **2** |

- P1 Hybrid Gemini đưa mã xe chung `general`. Bỏ giá trị giữ chỗ sau khi kiểm tra trích đoạn, không suy diễn loại xe.
- P4 Hybrid GPT trả `04/09/2026`. Đổi thành `2026-09-04` sau khi kiểm tra ngày hợp lệ và đối chiếu với câu hỏi.
- P3 Hybrid GPT dùng mô tả trong danh mục làm bằng chứng. Vẫn bị từ chối vì đoạn trích không có trong câu hỏi. Hai lượt P1 trực tiếp bị HTTP 400 nên không có câu trả lời để phục hồi.
- Các lỗi về nội dung, chế tài, căn cứ và thông tin cần hỏi thêm vẫn bị tính sai. Không chọn lại đáp án bằng điểm số.

[Chi tiết từng lượt](replay_summary.json) có kết quả cũ, kết quả mới, trường sai và cờ `raw_matches_new_schema`. Chỉ 7/18 JSON cũ khớp trực tiếp với schema RC2. Bộ chuyển đổi đọc được 17/18 phản hồi theo cách tương thích dữ liệu cũ. Đây là kiểm tra phần mềm trên mẫu nhỏ. Chưa kiểm chứng schema RC2 ở phía nhà cung cấp, độ chính xác khi sinh phản hồi mới hay chi phí của prompt mới.

## Sáu bước đã thực hiện

1. Dùng `json_schema` với `strict=true` cho cả bốn cấu hình API. Hai mô hình trực tiếp cùng trả kết quả cuối, hai Hybrid cùng trích dữ kiện để hệ luật kết luận. Giới hạn 3.600 token hoàn thành. Bỏ đường gửi `json_object` từng bị từ chối.
2. Khóa danh sách mã trường còn thiếu, loại xe và định dạng ngày. Yêu cầu Hybrid sao chép nguyên câu hỏi cho hành vi và trích nguyên văn dữ kiện. Loại khóa JSON lặp, không tự tạo bằng chứng.
3. Đưa kết quả về cùng 11 trường của [quy tắc chấm](protocol.md). Chuẩn hóa tên văn bản và đơn vị. Hệ luật và Hybrid dùng cùng hàm chuyển kết quả. Lời bổ sung chỉ cấp sau lượt hỏi lại. Phần tạo yêu cầu chỉ nhận câu hỏi và lời bổ sung nếu có. Không đưa đáp án vào prompt.
4. Chấm lại pilot bằng [replay.py](replay.py). Kiểm tra tĩnh khả năng biểu diễn 330 lượt đáp án bằng schema, bao gồm 30 lượt bổ sung. Giữ mẫu số chính thức là 300 tình huống cho mỗi cấu hình. Năm cấu hình dùng một bộ đề, không có RAG.
5. Lưu từng lần gửi trong SQLite trước khi gọi, giữ phản hồi thô trước khi giải mã và dùng lại kết quả đã ghi sau khi khởi động lại. Kiểm thử bằng bộ gửi giả lập, gồm lỗi HTTP, mất kết nối, dừng vì ngân sách và sai phiên bản.
6. Khóa riêng mã chạy, prompt, cấu hình, báo cáo và môi trường trong [execution.lock.json](execution.lock.json). Khi kiểm tra khóa, mã cũng đối chiếu toàn bộ tệp trong [manifest RC1](dataset/manifest.json). Nếu tệp hoặc phiên bản khác, dừng trước khi tiếp tục.

## Giới hạn đề xuất, chưa cấp quyền chạy

[Chính sách RC2](policy.json) đặt trần dự kiến 10 USD quy đổi cho lần chạy tương lai, giữ lại 2 USD ở cả hạn mức ngày và tháng. Chạy tuần tự, tối đa 1.320 lượt nội dung trả phí và 1.650 lần gửi kể cả thử lại. Mỗi lượt tối đa hai lần gửi, chờ hai giây trước lần thứ hai khi gặp HTTP 429, 500, 502, 503, 504 hoặc đầu ra không thể giải mã hay xác thực. Không thử lại do sai điểm. Hết lượt thử được đánh dấu lỗi kỹ thuật.

Trước mỗi lần gửi, chương trình dự phòng chi phí theo số byte yêu cầu cộng 4.096, giới hạn đầu ra và hệ số 1,25. Với HTTP 200, ghi riêng chi phí theo đơn giá token và thay đổi quota quan sát được. Dùng số lớn hơn để kiểm soát ngân sách. Với lỗi HTTP, giữ ít nhất khoản dự phòng. Các số này có thể khác số trừ thực tế nếu quota cập nhật chậm hoặc có tác vụ khác. Cần đối chiếu số dư đầu và cuối lần chạy trước khi công bố chi phí. Giới hạn phần mềm không bảo đảm tuyệt đối mức trừ phía nhà cung cấp.

Dừng nếu thiếu số dư, gặp HTTP 400, mất thông tin tính phí, tốn hơn mức dự phòng hoặc phát hiện phiên bản khác. Có yêu cầu đang chờ đối soát thì giữ nguyên cơ sở dữ liệu và kiểm tra trước khi tiếp tục. Không xóa checkpoint để chạy lại. Cả `api_enabled` và `live_authorized` đều tắt. Lệnh dưới đây chỉ kiểm tra ngoại tuyến. Cần duyệt riêng trước khi chuẩn bị phiên bản chạy thật.

## Kiểm tra lại

Chạy từ thư mục `benchmark_300` với Python và phiên bản thư viện ghi trong khóa. Kiểm thử replay cần hai tệp cục bộ `../../pilot20_rc1/records.json` và `../../pilot20_rc1/pilot_cases.json`. Nếu thiếu bản lưu, bài kiểm thử đó sẽ báo bỏ qua. Có thể đọc bản kết quả đã lưu trong thư mục này.

~~~powershell
python -B -X utf8 validate_dataset.py
python -B -X utf8 -m unittest test_grading test_pipeline
python -B -X utf8 pipeline.py
~~~

Kết quả trên máy thực hiện gồm 30 kiểm thử benchmark và 69 kiểm thử ứng dụng đạt. Không có kiểm thử benchmark nào bị bỏ qua. Chạy riêng `python -B -X utf8 replay.py` để tái tạo bản tổng hợp từ bản lưu pilot, sau đó kiểm tra lại khóa bằng `pipeline.py`.
