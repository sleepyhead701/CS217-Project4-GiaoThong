# CS217-Official-v2 · Kết quả Benchmark Hybrid

**Đã nhận đủ 360/360 dự đoán hợp lệ** qua Kaggle Model Proxy ngày 23/12/2026. Hybrid Gemini đạt Strict Pass cao nhất trong các cấu hình được đối chiếu. Trên Holdout-30, cấu hình này đạt 20/30, trong đó đúng 13/22 câu cần trả lời, còn 9 câu đủ dữ kiện bị hỏi lại. Kết quả không cho thấy sự cải thiện đồng đều so với v1.

[Phiên bản và giao thức](../../BENCHMARK_V2.md) · [Bảng điểm](strict_metrics.csv) · [Lượt gửi và token](usage.csv) · [SHA-256 của đầu vào](sources.json)

## 1. Thiết lập và số lượt gửi

- Engine của bản demo `2294b72`, mốc tri thức 10/11/2026. Mỗi model chạy 180 câu bằng phương pháp Hybrid LLM + Knowledge Base. Hai model là `google/gemini-3-flash-preview` và `openai/gpt-5.4-nano-2026-03-17`.
- Mỗi khóa gồm tập, ID và model. Đợt chính giới hạn bốn lần thử một khóa. Các lượt bổ sung chỉ xử lý phản hồi không hợp lệ về kỹ thuật. Không chọn lại theo điểm. Mỗi dự đoán hợp lệ được giữ lại ngay lần đầu đạt kiểm tra định dạng và nhất quán dữ kiện.
- Chênh lệch số dư quota miễn phí trước và sau đạt khoảng 1,63 USD quy đổi. Không sử dụng nhà cung cấp trả phí trực tiếp. Nhật ký số dư và bản gốc chứa số dư được giữ riêng tại máy.

| Tập | Dự đoán cần có | Hợp lệ đợt chính | Hợp lệ sau bổ sung | Số lần gửi | Lượt thử lại |
|---|---:|---:|---:|---:|---:|
| IT100 v1.1 | 200 | 194 | 200 | 257 | 57 |
| Holdout-30 | 60 | 59 | 60 | 74 | 14 |
| RealWorld-50 | 100 | 100 | 100 | 129 | 29 |
| **Tổng** | **360** | **353** | **360** | **460** | **100** |

Hợp lệ về kỹ thuật và trả lời đúng là hai tiêu chí riêng. Có 7 dự đoán của Hybrid GPT chỉ hợp lệ sau đợt chính. Các lần thử lại vẫn sử dụng quota.

## 2. Strict Pass trên IT100 v1.1 và Holdout-30

Lấy đợt chính làm kết quả theo giao thức. Tính lỗi kỹ thuật là trượt, giữ nguyên mẫu số. Cột sau bổ sung dùng toàn bộ phản hồi đã khôi phục. Rule-based được chạy lại offline. LLM-only giữ nguyên dự đoán v1 và được chấm lại theo cùng nhãn.

| Phương pháp | IT100 chính | IT100 sau bổ sung | H30 chính | H30 sau bổ sung |
|---|---:|---:|---:|---:|
| Rule-based + Knowledge Base | 36/100 | 36/100 | 7/30 | 7/30 |
| LLM-only Gemini | 11/100 | 11/100 | 7/30 | 7/30 |
| LLM-only GPT | 4/100 | 4/100 | 3/30 | 3/30 |
| **Hybrid Gemini** | **78/100** | **78/100** | **20/30** | **20/30** |
| Hybrid GPT | 36/100 | 39/100 | 8/30 | 8/30 |

Strict Pass yêu cầu đồng thời đúng trạng thái, chế tài, tập căn cứ, URL và các trường bắt buộc theo từng câu. Điểm toàn tập bao gồm cả hỏi lại đúng và từ chối đúng. Sau bổ sung, xét riêng 22 câu Holdout-30 cần kết luận, Rule-based đạt 1, Hybrid Gemini đạt 13 và Hybrid GPT đạt 2. Cả hai LLM-only đều không đạt câu nào trong nhóm này theo Strict Pass.

### So với v1, cùng giới hạn đợt chính

| Cấu hình | IT100 v1 → v2 | H30 v1 → v2 |
|---|---:|---:|
| Rule-based | 35 → 36 | 7 → 7 |
| Hybrid Gemini | 81 → 78 | 20 → 20 |
| Hybrid GPT | 41 → 36 | 12 → 8 |

**Nhận xét về tốc độ.** Hai model Hybrid đều đạt IT066 ở v2 nhưng cùng hỏi lại IT044 và IT055 dù người dùng đã nêu giới hạn. Ở v1 cả hai đều đạt IT044 và IT055. Với IT036 về cách diễn đạt hành vi vượt đèn đỏ, cả hai tiếp tục hỏi lại. Điểm khác nhau giữa hai lần chạy có thể chịu ảnh hưởng của cả bộ suy diễn và đầu ra LLM. Không thể quy toàn bộ thay đổi cho một thành phần.

IT100 v1.1 đã được dùng phân tích lỗi. Holdout-30 đã mở nhãn ở v1, nên điểm v2 là đánh giá lại trên tập đã biết. Cần tập mới để ước lượng độc lập sau các đợt hiệu chỉnh tiếp theo.

## 3. RealWorld-50

50 câu hỏi có nguồn thực tế, chấm riêng theo rubric. Hai cấu hình chỉ trả về clarify và no_data. Do đó Grounding không có mẫu đủ điều kiện chấm. Không quy đổi các cột thành độ chính xác pháp lý hay Strict Pass.

| Hybrid | Intent | Handling | Grounding | clarify | no_data |
|---|---:|---:|---:|---:|---:|
| Gemini | 42/48 | 15/50 | N/A | 42 | 8 |
| GPT | 20/42 | 8/50 | N/A | 19 | 31 |

Intent đánh giá nhận diện ý định và vai trò. Handling xét dữ kiện quyết định, ngoại lệ và các ý độc lập. Grounding xét căn cứ của kết luận. N/A không vào mẫu số. Trong 100 phiếu, 66 phiếu kế thừa từ v1 với cùng ID, model và review_hash. 34 phiếu còn lại được AI rà lại theo rubric. Chưa có thẩm định độc lập của chuyên gia. Việc mô hình thường xuyên hỏi lại hoặc từ chối là hạn chế đáng lưu ý khi demo câu hỏi thực tế.

[Xem phiếu Gemini](review_hybrid_google_gemini-3-flash-preview/review.csv) · [Xem phiếu GPT](review_hybrid_openai_gpt-5.4-nano-2026-03-17/review.csv) · [Kết quả tổng hợp](rw50_summary.json)

## 4. Tái lập

Chạy `python -B official_v2.py` để xác minh và xem tiến độ. Chạy `python -B score_v2.py` để chấm lại offline. Khi đưa số liệu vào slide hoặc báo cáo, ghi rõ phiên bản, đợt chính hoặc sau bổ sung và mẫu số. Không ghép số cao nhất của từng đợt thành một bảng kết quả duy nhất.
