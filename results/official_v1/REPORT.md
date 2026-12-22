# CS217 – Benchmark chính thức v1

Đã chạy 520 cấu hình câu hỏi × phương pháp × model trên Kaggle Model Proxy và 30 câu Rule-based Holdout-30 offline. Có 515/520 dự đoán hợp lệ trong giới hạn 4 lần thử. Sau các phiên bổ sung có 519/520 dự đoán hợp lệ.

| Tập | Kế hoạch | Hợp lệ đợt chính | Khôi phục | Hợp lệ sau bổ sung | Lần gửi |
|---|---:|---:|---:|---:|---:|
| IT100 v1.1 | 200 | 199 | 1 | 200 | 235 |
| RealWorld-50 | 200 | 196 | 3 | 199 | 248 |
| Holdout-30 | 120 | 120 | 0 | 120 | 130 |
| Tổng | 520 | 515 | 4 | 519 | 613 |

Có 93 lần gửi lại do lỗi kỹ thuật. Lưu nguyên checkpoint gốc. Các phiên bổ sung chỉ xử lý đầu ra chưa hợp lệ, mỗi phiên tối đa 4 lần thử cho một khóa. Không chọn lại theo điểm. Giữ nguyên model, prompt gốc, schema và bộ chấm đã khóa. Điều phối tối đa 8 yêu cầu đồng thời, phản hồi lỗi theo adapter. Hai trường hợp RW09 và RW41 được thử lại trong một phiên riêng với lịch sử phản hồi lỗi được khởi tạo lại.

Các lượt còn lỗi kỹ thuật gồm RW09 (hybrid, openai/gpt-5.4-nano-2026-03-17).

## Strict Pass Rate

Dùng cột chính cho báo cáo theo giao thức đã chốt. Lỗi kỹ thuật tính là không đạt trên toàn bộ mẫu. Cột bổ sung cho biết kết quả khi tính thêm dự đoán khôi phục.

| Phương pháp | IT100 chính | IT100 bổ sung | H30 chính | H30 bổ sung |
|---|---:|---:|---:|---:|
| LLM-only gemini-3-flash-preview | 11/100 | 11/100 | 7/30 | 7/30 |
| LLM-only gpt-5.4-nano-2026-03-17 | 4/100 | 4/100 | 3/30 | 3/30 |
| Hybrid gemini-3-flash-preview | 81/100 | 81/100 | 20/30 | 20/30 |
| Hybrid gpt-5.4-nano-2026-03-17 | 41/100 | 41/100 | 12/30 | 12/30 |
| Rule-based | 35/100 | 35/100 | 7/30 | 7/30 |

IT100 dùng cho Regression Testing sau hiệu chỉnh. Tái sử dụng 200 dự đoán LLM-only và 100 dự đoán Rule-based từ phiên bản đã khóa. Holdout-30 là tập đánh giá độc lập. RealWorld-50 có 4 phiếu chờ chấm theo rubric, chưa có điểm đúng pháp lý.

## Kiểm tra phiên bản

Đã xác minh 56 tệp theo manifest CS217-Official-v1. SHA-256 của manifest `f0bcf90647918fb71780c0b47ffe3ab2a4926f6e2305d449bc0aef5d875aa494`. Mốc tri thức 2026-11-10.

[Điểm IT100](combined/it100_scores.json) · [Điểm Holdout-30](combined/h30_scores.json) · [Dự đoán RealWorld-50](combined/rw50.json) · [Rule-based offline](h30_rules.json)

- [review_direct_google_gemini-3-flash-preview](combined/review_direct_google_gemini-3-flash-preview/)
- [review_direct_openai_gpt-5.4-nano-2026-03-17](combined/review_direct_openai_gpt-5.4-nano-2026-03-17/)
- [review_hybrid_google_gemini-3-flash-preview](combined/review_hybrid_google_gemini-3-flash-preview/)
- [review_hybrid_openai_gpt-5.4-nano-2026-03-17](combined/review_hybrid_openai_gpt-5.4-nano-2026-03-17/)
