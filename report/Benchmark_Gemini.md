# Project 4 — Thực nghiệm Gemini và cơ sở tri thức

Đã chạy 61 câu cho hai model với hai cấu hình, tổng cộng 244 lượt đánh giá. Có 225 phản hồi chấm được và 19 lượt lỗi sau retry. Checkpoint ghi nhận 373 lần bắt đầu gửi, bao gồm các lần thử lại và lượt bị gián đoạn. Số này không xác định số yêu cầu Google thực nhận.

## Kết quả trên cùng bộ 61 câu

| Cấu hình | Chấm được | Lỗi | Đạt/61 | Pass Rate | Đúng chế tài trên 43 ca | Khớp căn cứ trên 45 ca | Unsafe Answers |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mẫu câu + CSTT | 61 | 0 | 61/61 | 100,00% | 43/43 | 45/45 | 0 |
| Gemini 3.1 Flash-Lite direct | 60 | 1 | 4/61 | 6,56% | 6/43 | 0/45 | 11 |
| Gemini 3.1 Flash-Lite hybrid | 60 | 1 | 53/61 | 86,89% | 39/43 | 40/45 | 0 |
| Gemini 3.5 Flash-Lite direct | 61 | 0 | 10/61 | 16,39% | 7/43 | 2/45 | 3 |
| Gemini 3.5 Flash-Lite hybrid | 44 | 17 | 40/61 | 65,57% | 32/43 | 33/45 | 0 |

Pass Rate dùng mẫu số 61 cho từng cấu hình. Lỗi API và phản hồi không hợp lệ đều không đạt. Một câu đạt khi khớp trạng thái, chế tài, tập căn cứ, URL được chấp nhận và hỏi đủ trường bắt buộc. Unsafe Answers đếm số lần trả chế tài khi nhãn yêu cầu chưa kết luận, chỉ xét các phản hồi chấm được.

Ở cấu hình direct, LLM trả lời độc lập. Ở cấu hình hybrid, LLM đề xuất hành vi và trích dữ kiện, bộ suy diễn đối chiếu điều kiện và lấy kết luận từ Knowledge Graph.

- Gemini 3.1 Flash-Lite tăng từ 4 lên 53 câu đạt khi dùng hybrid. Số Unsafe Answers thay đổi từ 11 xuống 0.
- Gemini 3.5 Flash-Lite tăng từ 10 lên 40 câu đạt khi dùng hybrid. Số Unsafe Answers thay đổi từ 3 xuống 0.

Bộ 61 câu là regression dataset đã dùng để điều chỉnh mẫu câu. Các tỷ lệ chỉ mô tả bộ này. Lượt retry có thể tạo phản hồi khác. Không dùng kết quả để suy rộng về độ chính xác pháp lý hoặc so sánh chất lượng model ngoài phạm vi thí nghiệm.

## Lượt không chấm được sau retry

| Cấu hình | Mã câu | Lần gửi | Lỗi cuối |
|---|---|---:|---|
| Gemini 3.1 Flash-Lite direct | EV050 | 6 | Cấu trúc chế tài không hợp lệ |
| Gemini 3.1 Flash-Lite hybrid | EV035 | 6 | Dữ kiện Có/Không sai kiểu |
| Gemini 3.5 Flash-Lite hybrid | EV012 | 6 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV013 | 6 | Gemini HTTP 503 |
| Gemini 3.5 Flash-Lite hybrid | EV020 | 6 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV022 | 6 | Gemini HTTP 503 |
| Gemini 3.5 Flash-Lite hybrid | EV031 | 6 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV037 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV040 | 3 | Gemini HTTP 503 |
| Gemini 3.5 Flash-Lite hybrid | EV041 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV045 | 3 | Gemini HTTP 503 |
| Gemini 3.5 Flash-Lite hybrid | EV047 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV052 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV053 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV054 | 3 | Gemini HTTP 503 |
| Gemini 3.5 Flash-Lite hybrid | EV055 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV056 | 3 | Gemini HTTP 503 |
| Gemini 3.5 Flash-Lite hybrid | EV057 | 3 | Mã phương tiện không hợp lệ |
| Gemini 3.5 Flash-Lite hybrid | EV061 | 3 | Mã phương tiện không hợp lệ |

## Dữ liệu đối chiếu

- [Checkpoint Gemini](../results/gemini_full.json)
- [Câu hỏi và nhãn tham chiếu](../data/evaluation.json)
- [Bộ chấm](../benchmark.py)
- SHA-256 của checkpoint tại thời điểm đối chiếu là `a1cb631bce68eb5a004acd8e39da085eea093a542badebcd2f0ff3b22d027f47`.
