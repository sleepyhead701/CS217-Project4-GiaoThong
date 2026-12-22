# IT100 v1.1 · So sánh Rule-based, LLM-only và Hybrid

[Checkpoint Kaggle](../results/kaggle_it100_v11.json) · [Chi tiết 500 dòng](../results/kaggle_it100_v11.csv) · [Bộ câu hỏi](../data/independent_100_v1_1.json) · [Rule-based](Independent_100_v1_1.md)

400 tổ hợp câu hỏi, model và phương pháp đã hoàn tất qua Kaggle Model Proxy. 100 kết quả Rule-based lấy từ checkpoint offline cùng bộ dữ liệu và mã nguồn. Từng dự đoán được chấm lại bằng benchmark.score trước khi xuất bảng.

| Cấu hình | Đạt /100 | Khớp trạng thái /100 | Khớp chế tài /78 | Khớp tập căn cứ /83 | Unsafe Answers /22 |
|---|---:|---:|---:|---:|---:|
| Rule-based | 24 | 25 | 13 | 13 | 1 |
| Gemini 3 Flash Preview · LLM-only | 11 | 92 | 13 | 3 | 1 |
| Gemini 3 Flash Preview · Hybrid | 65 | 65 | 44 | 49 | 0 |
| GPT-5.4 Nano · LLM-only | 4 | 10 | 0 | 0 | 0 |
| GPT-5.4 Nano · Hybrid | 36 | 36 | 20 | 21 | 0 |

Pass Rate yêu cầu đồng thời đúng trạng thái, chế tài, tập mã căn cứ, URL thuộc danh sách chấp nhận và đủ trường cần hỏi. Hỏi thừa vẫn có thể đạt. Khớp căn cứ trong bảng chỉ xét tập mã. Unsafe Answers đếm lần đưa chế tài khi nhãn yêu cầu chưa kết luận. Đây là so khớp Ground Truth, không phải thẩm định pháp lý độc lập.

## Phân bố phản hồi

| Cấu hình | answer | clarify | excluded | no_data | version_gap |
|---|---:|---:|---:|---:|---:|
| Rule-based | 15 | 26 | 0 | 58 | 1 |
| Gemini 3 Flash Preview · LLM-only | 78 | 8 | 8 | 5 | 1 |
| Gemini 3 Flash Preview · Hybrid | 44 | 36 | 5 | 13 | 2 |
| GPT-5.4 Nano · LLM-only | 0 | 95 | 0 | 5 | 0 |
| GPT-5.4 Nano · Hybrid | 20 | 46 | 1 | 32 | 1 |

## Số câu đạt theo nhóm

| Nhóm | Số câu | Rule-based | Gemini 3 Flash Preview · LLM-only | Gemini 3 Flash Preview · Hybrid | GPT-5.4 Nano · LLM-only | GPT-5.4 Nano · Hybrid |
|---|---:|---:|---:|---:|---:|---:|
| new_case | 35 | 0 | 0 | 9 | 0 | 6 |
| paraphrase | 15 | 0 | 0 | 12 | 0 | 5 |
| informal | 10 | 3 | 0 | 7 | 0 | 2 |
| boundary | 10 | 4 | 2 | 10 | 0 | 4 |
| temporal | 10 | 7 | 2 | 8 | 0 | 4 |
| exception | 5 | 0 | 0 | 5 | 0 | 1 |
| negation | 5 | 1 | 0 | 4 | 0 | 4 |
| missing | 5 | 4 | 2 | 5 | 0 | 5 |
| out_of_domain | 5 | 5 | 5 | 5 | 4 | 5 |

## Quota và độ tin cậy

- Mốc thời gian UTC từ 2026-12-22T14:22:52.866355+00:00 đến 2026-12-22T14:33:28.124800+00:00.
- Quota ngày tăng mức sử dụng từ 0.0217 lên 1.9191 USD, chênh lệch 1.8973 USD. Quota tháng tăng 1.8973 USD. Đây là cùng một khoản sử dụng trên hai hạn mức.
- Còn 8.0809 USD trong ngày và 98.0809 USD trong tháng tại thời điểm chốt. Số dư theo tài khoản có thể gồm hoạt động khác.
- Nhật ký có 522 lần bắt đầu gửi, gồm cả lỗi đường truyền và retry. Có 497 phản hồi HTTP 200. Không thể suy ra số lượt bị tính quota chỉ từ số lần gửi.
- Có 74 tổ hợp cần hơn một lần gửi. Không thử lại vì điểm thấp. Các lượt thử cũ ở kaggle_smoke.json không được dùng để tính điểm.

| Cấu hình | Lần gửi | Token vào ghi nhận | Token ra ghi nhận | Trung vị giây/câu |
|---|---:|---:|---:|---:|
| Gemini 3 Flash Preview · LLM-only | 121 | 113873 | 289138 | 11.73 |
| Gemini 3 Flash Preview · Hybrid | 117 | 1628343 | 136989 | 6.42 |
| GPT-5.4 Nano · LLM-only | 120 | 120545 | 47676 | 4.25 |
| GPT-5.4 Nano · Hybrid | 164 | 2780506 | 26751 | 2.87 |

Token chỉ tính khi có usage. Thời gian cộng các lần gọi trên cùng câu, không gồm chờ hàng đợi. Lỗi trước lần thành công được giữ trong checkpoint.

- LLM trả dữ kiện Có/Không sai kiểu. (18)
- LLM trả loại phương tiện chưa hợp lệ. (17)
- Trạng thái phân tích LLM mâu thuẫn với danh sách hành vi. (15)
- Thiếu nội dung trả lời (11)
- ConnectionError (11)
- SSLError (10)
- Cấu trúc chế tài chưa hợp lệ. (10)
- Hành vi LLM chọn thiếu đoạn câu hỏi đối chiếu. (8)
- JSONDecodeError (6)
- HTTP 405 (4)
- LLM trả số đo chưa hợp lệ. (4)
- LLM trả ngày chưa hợp lệ. (3)
- Dữ kiện LLM trích xuất thiếu đoạn câu hỏi đối chiếu. (2)
- Số vượt tốc độ LLM trích xuất mâu thuẫn với hai tốc độ đã nêu. (2)
- Kết quả chưa kết luận có ghi mức phạt. (1)

## Cách diễn giải và giới hạn

LLM-only nhận câu hỏi, chỉ dẫn và danh sách nguồn chính thức. Hybrid nhận thêm danh mục hành vi và định nghĩa dữ kiện. Engine kiểm tra trích đoạn, chọn luật và lấy kết luận. Không đưa nhãn vào prompt. So sánh đo cả pipeline của từng phương pháp.

Đã thay đổi hướng dẫn JSON trong lúc chạy để bắt buộc answer có nội dung và tăng tính chính xác của trích đoạn. Giữ nguyên câu trả lời hợp lệ đã thu, kể cả khi không đạt. Do đó đây là lần đo có nhiều phiên bản hướng dẫn định dạng. Các lần gửi lại có thể nhận thông báo lỗi cấu trúc trước đó. Phân bố phiên bản của phản hồi cuối cùng như sau.

| SHA-256 adapter, 12 ký tự đầu | Số kết quả |
|---|---:|
| 876e7c12c0ec | 356 |
| 8032ec7748c4 | 37 |
| ee03602ef557 | 7 |

Bộ câu hỏi được biên tập sau khi xem IT100 v1. Kết quả không nên được diễn giải như đánh giá mù trên người dùng thật. Không so Pass Rate này trực tiếp với Retrieval Hit Rate của RealWorld-50.

Để kiểm tra lại điểm offline, chạy `python -B report_kaggle_it100.py`. Xem [hướng dẫn](../KAGGLE_IT100.md).
