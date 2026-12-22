# Tiến độ Project 4 · CS217-Official-v1

[Đề cương](report/DE_CUONG_PROJECT4.md) · [Bản thảo](report/bao_cao.md) · [Bảng điểm](results/official_v1/evaluation/README.md)

| Giai đoạn | Đã thực hiện | Giới hạn và việc tiếp theo |
|---|---|---|
| 1. Baseline | Lưu Regression-61, IT100 v1.1 và đánh giá ban đầu. | Dùng đúng mốc 24/100 Rule-based trên v1.1. |
| 2. Thuật toán | Text Normalization, Negation Handling, Uncertainty Detection, LSA, Candidate Ranking, xử lý vai trò, ngoại lệ và xung đột. | 121/300 luật có confirm. Vẫn còn Over-clarification và câu diễn đạt lại bị bỏ sót. |
| 3. CSTT | 300 mã, 306 phiên bản, kiểm tra TH3 và thời gian. | Xem xét thêm GT-6-13 và GT-6-14 khi cùng thỏa. Rà soát căn cứ và hiệu lực độc lập. |
| 4. Thực nghiệm | Holdout-30, IT100 v1.1, rubric RealWorld-50, Error Analysis, Ablation Study và 7 biểu đồ. | RW09 Hybrid GPT lỗi. Ưu tiên người thứ hai rà Boundary và Grounding. Nếu hiệu chỉnh tiếp cần Holdout mới. |
| 5. Sản phẩm | Streamlit, Knowledge Graph, Inference Trace, bộ dựng tài liệu, đề cương, bản thảo và kịch bản demo. | Bổ sung bìa, phân công, hình, phụ lục và nội dung chi tiết theo mẫu lớp trước khi nộp. |

## Đồng bộ slide trước khi bảo vệ

- Mục 4.1–4.2 và 5.3–5.4 dùng sơ đồ trong Chương 4 và 6. Mô tả LSA là bước dự phòng, ghi 121 luật confirm. Chỉ giữ 234 ở Baseline.
- Mục 5.1 và 8 lấy ảnh giao diện từ phiên bản demo hiện tại. Che key. Tách ngày tham khảo của UI khỏi dữ kiện gốc của Benchmark.
- Mục 6.1–6.3 ghi rõ Strict Pass và rubric, phân biệt 520 dự đoán với 613 lần gửi. Dùng 13/22 khi nói riêng khả năng trả lời của Hybrid Gemini trên Holdout-30.
- Mục 7.2 và 7.4–7.5 nêu phạm vi lịch sử, thiên lệch nguồn, hỏi lại quá mức và giới hạn của AI review.

Các slide, tltk và bản nhóm soạn ngoài repo là tài liệu đối chiếu. Bản Word/PDF trong report hiện là bản thảo kỹ thuật để triển khai tiếp theo đề cương.
