# CS217 Traffic 300 · Kết quả RC2

Năm cấu hình cùng làm 300 tình huống, trong đó có 30 kịch bản hỏi lại. Mỗi tình huống được một điểm khi mọi trường và mọi lượt đều khớp. Lỗi kỹ thuật nhận 0 điểm. Không dùng RAG.

Đã xử lý 1.500 lượt đánh giá trên 300 tình huống. Có 22 lỗi kỹ thuật sau khi hết lượt thử.

| Cấu hình | Đúng / 300 | Tỷ lệ | Lỗi kỹ thuật | Yêu cầu Kaggle | Trung vị giây |
|---|---:|---:|---:|---:|---:|
| Hybrid Gemini | 177/300 | 59,00% | 3 | 357 | 8.765 |
| Hybrid GPT | 99/300 | 33,00% | 18 | 371 | 2.547 |
| Hệ luật | 85/300 | 28,33% | 0 | 0 | 0.016 |
| Gemini 3 Flash Preview | 27/300 | 9,00% | 1 | 330 | 8.797 |
| GPT-5.4 nano | 2/300 | 0,67% | 0 | 324 | 1.906 |

## Nhận xét

- Hybrid Gemini đứng đầu với 177/300 câu, hơn Hybrid GPT 78 câu và hơn hệ luật 92 câu. Trong 123 câu chưa đạt của Hybrid Gemini, 65 câu thuộc nhóm tra cứu và 21 câu thuộc nhóm đời thường.
- Gemini độc lập khớp đại lượng và đơn vị ở 58/59 tình huống có phép tính. Trên 250 tình huống cần kết luận, mô hình chỉ khớp đầy đủ tập căn cứ ở 2 câu. Điểm nghiêm ngặt yêu cầu đúng đồng thời cả nội dung và căn cứ.
- GPT-5.4 nano chọn hỏi thêm ngay lượt đầu ở 236/300 câu, trong khi bộ đề chỉ có 30 tình huống cần hỏi thêm. Trường thông tin còn thiếu sai ở 278 câu. Đây là kết quả với cách đặt câu và định dạng đầu ra của đợt này.
- Bộ đề có 300 tình huống, bao phủ 173 mã hành vi. Các điểm số chỉ phản ánh bộ đề và tiêu chí RC2.

## Kết quả từng nhóm

| Chỉ số | Hệ luật | Gemini 3 Flash Preview | GPT-5.4 nano | Hybrid Gemini | Hybrid GPT |
|---|---:|---:|---:|---:|---:|
| Phủ định và ngoại lệ | 6/24 | 7/24 | 0/24 | 7/24 | 3/24 |
| Tra cứu | 10/120 | 0/120 | 0/120 | 55/120 | 29/120 |
| Định lượng | 40/45 | 0/45 | 0/45 | 41/45 | 29/45 |
| Đời thường | 1/45 | 0/45 | 0/45 | 24/45 | 4/45 |
| Nhiều hành vi hoặc chủ thể | 0/9 | 6/9 | 0/9 | 9/9 | 8/9 |
| Thời điểm | 11/15 | 2/15 | 0/15 | 11/15 | 8/15 |
| Hỏi lại | 6/30 | 0/30 | 0/30 | 18/30 | 6/30 |
| Ngoài phạm vi | 11/12 | 12/12 | 2/12 | 12/12 | 12/12 |

## Chỉ số phụ

| Chỉ số | Hệ luật | Gemini 3 Flash Preview | GPT-5.4 nano | Hybrid Gemini | Hybrid GPT |
|---|---:|---:|---:|---:|---:|
| Hành vi và chế tài | 68/250 | 29/250 | 0/250 | 156/250 | 77/250 |
| Căn cứ | 68/250 | 2/250 | 0/250 | 156/250 | 77/250 |
| Hội thoại | 6/30 | 0/30 | 0/30 | 18/30 | 6/30 |
| Kết luận sớm ↓ | 5/80 | 9/80 | 17/80 | 2/80 | 1/80 |
| Đại lượng và đơn vị | 45/59 | 58/59 | 41/59 | 52/59 | 31/59 |

Kết luận sớm càng ít càng tốt. Thời gian đo ở hệ luật là thời gian xử lý trên máy. Với API, thời gian cộng các lần gửi của tình huống, không gồm đọc quota hay chờ thử lại.

## Chi phí và khả năng kiểm tra lại

Đã gửi 1382 yêu cầu suy luận. Quota tài khoản giảm 5.70137335 USD quy đổi. Dùng chênh lệch số dư, không cộng hạn mức ngày và tháng. Trần 10 USD áp dụng cho mức giảm quota Kaggle theo số dư thực tế. Chi phí lý thuyết theo token chỉ dùng để tham khảo.

Trong đó có 83 lần thử lại và 3 phản hồi HTTP khác 200. Mỗi lượt tối đa hai lần gửi. Tất cả yêu cầu bị từ chối vẫn tính vào số lần gửi. Số dư ban đầu có dao động, nên chênh lệch tài khoản chỉ là số quan sát được.

## Khác biệt khi chạy thực tế

- Gemini độc lập bị từ chối hai lần ở VN001 vì schema quá phức tạp. Giữ VN001 trong mẫu số và chấm 0. Từ VN002, dùng bảng mã 001–300 tương ứng một-một với nhãn hành vi trong danh sách gốc. Trả lại nhãn đầy đủ trước khi chấm. Các mã này không chứa đáp án. GPT độc lập nhận nhãn đầy đủ trực tiếp trong schema. Khác biệt về cách trình bày có thể ảnh hưởng so sánh, vì vậy kết quả đánh giá từng cấu hình cụ thể.
- Đối với Hybrid, ký tự xuống dòng trong giá trị cho phép của trường trích dẫn được thay bằng dấu cách sau khi Kaggle từ chối lượt bổ sung VN024 của Hybrid GPT. Tin nhắn của người hỏi giữ nguyên. Bộ kiểm tra RC2 đã chuẩn hóa khoảng trắng.
- Bản ghi bị lỗi sau khi hết lần thử được tính 0. Cần đọc kèm số lỗi kỹ thuật khi so sánh. Không dùng pilot hoặc các yêu cầu thử lại làm câu mới. Không có lượt nào được thử lại vì điểm thấp.

## Thống kê gửi yêu cầu

| Cấu hình | Số lần gửi | Thử lại | HTTP 200 | HTTP khác 200 |
|---|---:|---:|---:|---:|
| Hệ luật | 0 | 0 | 0 | 0 |
| Gemini 3 Flash Preview | 330 | 5 | 328 | 2 |
| GPT-5.4 nano | 324 | 0 | 324 | 0 |
| Hybrid Gemini | 357 | 28 | 357 | 0 |
| Hybrid GPT | 371 | 50 | 370 | 1 |

Có thể chấm lại toàn bộ bằng `python -B -X utf8 verify_results.py` trong thư mục `benchmark_300`. Lệnh đọc kết quả đã lưu, không gọi API.

Mã khóa RC2 là `7e7edac15c0cd05fc48da894b86ef0c863ee237204409768d7688d689cbdd8b0`. Xem [tổng hợp](summary.json), [từng tình huống](comparison.csv) và [quy tắc chấm](../protocol.md). Mỗi cấu hình có tệp dự đoán JSONL và kết quả chấm JSON kèm mã băm.
