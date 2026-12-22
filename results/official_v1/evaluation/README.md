# CS217 · Evaluation Metrics

[Mở bảng tổng hợp offline](Evaluation.html) · [Strict metrics](strict_metrics.csv) · [Rubric](rw50_rubric.csv) · [IT100](it100_comparison.csv) · [Ablation Study](rules_ablation.csv)

## Strict Pass Rate

![Strict Pass Rate](01_strict_pass.png)

[SVG](01_strict_pass.svg)

## Holdout-30 · hành vi trả lời

![Holdout-30 · hành vi trả lời](02_holdout_behavior.png)

[SVG](02_holdout_behavior.svg)

## Holdout-30 · chỉ số thành phần

![Holdout-30 · chỉ số thành phần](03_metrics_30.png)

[SVG](03_metrics_30.svg)

## IT100 v1.1 · chỉ số thành phần

![IT100 v1.1 · chỉ số thành phần](04_metrics_100.png)

[SVG](04_metrics_100.svg)

## RealWorld-50 · rubric

![RealWorld-50 · rubric](05_rw50_rubric.png)

[SVG](05_rw50_rubric.svg)

## Regression-61 · lịch sử

![Regression-61 · lịch sử](06_regression61.png)

[SVG](06_regression61.svg)

## IT100 · trước và sau

![IT100 · trước và sau](07_it100_change.png)

[SVG](07_it100_change.svg)

## Phạm vi và cách tính

- Holdout-30 là phép đo độc lập của bản đã khóa. Hybrid Gemini đạt 20/30, trong đó 13/22 câu đủ dữ kiện, 3/4 câu cần hỏi lại và 4/4 câu ngoài phạm vi. Có 0 Unsafe Answers theo trạng thái ở cả năm cấu hình. Cỡ mẫu nhỏ, chưa đủ để suy ra chênh lệch có ý nghĩa thống kê.
- Trên 22 câu cần kết luận, Hybrid Gemini trả lời đúng 13 và hỏi lại 9. LLM-only Gemini trả lời 21 nhưng không lượt nào khớp đủ căn cứ. Trong 21 lượt này có 7 lượt khớp chế tài. LLM-only GPT hỏi lại 22/22.
- IT100 v1.1 đã dùng trong hiệu chỉnh. Rule-based tăng từ 24 lên 35, Hybrid Gemini từ 65 lên 81, Hybrid GPT từ 36 lên 41 câu. LLM-only tái sử dụng kết quả cũ, từng có điều chỉnh định dạng prompt. Đây là so sánh mô tả. Phép loại bỏ Embedding trên Rule-based cho 33/100, bản đầy đủ đạt 35/100.
- IT100 và Holdout dùng kết quả đợt chính, tối đa 4 lần thử mỗi khóa. IT083 Hybrid GPT lỗi kỹ thuật, sau chạy bù vẫn trượt. CSV tách primary và combined. Không cộng hai phiên. Hai model là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17.
- Regression-61 là kết quả lịch sử từ gemini_full.json, dùng Gemini 3.1 và 3.5 Flash Lite. 19 lượt lỗi kỹ thuật vẫn nằm trong mẫu số. Kết quả 61/61 của Rule-based phản ánh tập phát triển. Không gộp các tập để tính điểm chung.
- RealWorld-50 là AI technical review, gồm 50 phiếu Rule-based V3 và 199 phản hồi hợp lệ sau bổ sung. Chưa có đánh giá độc lập. Hybrid GPT có 46 phản hồi đợt chính, thêm RW03, RW28, RW41. RW09 vẫn lỗi. Chỉ Rule-based có nhật ký ứng viên cho 33 câu Retrieval, Hit Rate 24/33, Macro Recall 71,21%.
- Intent xét ý và vai trò, Handling xét dữ kiện và ngoại lệ, Grounding xét căn cứ cho kết luận. NA bị loại khỏi mẫu số. Số phản hồi có thể chấm Grounding khác nhau. Không coi điểm rubric là Accuracy pháp lý. GPT LLM-only có Intent 50/50 nhưng hỏi lại cả 50 câu.
- Strict Pass đòi status, penalty, tập ID trích dẫn, URL và đủ slot cần thiết. Missing Exact đòi đúng tập slot. Status, Missing Exact và Strict Pass dùng toàn tập. Sanction chỉ xét câu cần trả lời. Citation Exact chỉ xét câu cần trích dẫn. Over-clarification là tỷ lệ hỏi lại trên câu cần trả lời.
- Citation Precision, Recall và F1 tính micro từ TP, FP, FN trên lượt hoàn tất. Unsafe Answers đếm lượt kết luận khi nhãn không yêu cầu kết luận. Latency là trung vị giây trên lượt có kết quả, để trống nếu thiếu nhật ký. Các lần chạy khác môi trường. CSV dùng tỷ lệ từ 0 đến 1.

Development là Regression-61. Holdout trong rules_ablation.csv là bộ 12 câu cũ, tách biệt Holdout-30. Challenge và Holdout cũ chỉ có số liệu Rule-based trong phép đối chiếu này.

Chạy lại bằng `python -B build_evaluation_charts.py` ở thư mục dự án với Matplotlib. Các nguồn và SHA-256 có trong sources.json.
