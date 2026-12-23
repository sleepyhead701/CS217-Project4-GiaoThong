# Tiến độ Project 4 · CS217-Official-v2

[Báo cáo Word](report/Bao_cao_Project4_v2.docx) · [Báo cáo PDF](report/Bao_cao_Project4_v2.pdf) · [Bảng điểm v2](results/official_v2/REPORT.md) · [Bàn giao nội dung slide](report/bangiao_noidung_cs217.md)

| Giai đoạn | Đã thực hiện | Giới hạn và việc tiếp theo |
|---|---|---|
| 1. Baseline | Lưu Regression-61, IT100 v1.1 và đánh giá ban đầu. | Dùng đúng mốc 24/100 Rule-based trên v1.1. |
| 2. Thuật toán | Text Normalization, Negation Handling, Uncertainty Detection, LSA, Candidate Ranking, xử lý vai trò, ngoại lệ và xung đột. | 121/300 luật có confirm. Vẫn còn Over-clarification và câu diễn đạt lại bị bỏ sót. |
| 3. CSTT | 300 mã, 306 phiên bản, kiểm tra TH3 và thời gian. | Xem xét thêm GT-6-13 và GT-6-14 khi cùng thỏa. Rà soát căn cứ và hiệu lực độc lập. |
| 4. Thực nghiệm | Đã chấm IT100 v1.1, Holdout-30 và RealWorld-50. Đã phân tích lỗi v2, giữ Ablation Study v1 làm đối chiếu. | Cần tập mới nếu tiếp tục hiệu chỉnh. Chưa có chuyên gia thẩm định độc lập. |
| 5. Sản phẩm | Streamlit, Knowledge Graph, Inference Trace, báo cáo Word và PDF, nội dung bàn giao và kịch bản demo. | Đã có giảng viên và danh sách bốn thành viên kèm MSSV. Bổ sung phân công thực tế và mã lớp nếu mẫu yêu cầu. |

## Đồng bộ slide trước khi bảo vệ

- Mục 4.1–4.2 và 5.3–5.4 dùng sơ đồ trong Chương 4 và 6. Mô tả LSA là bước dự phòng, ghi 121 luật confirm. Chỉ giữ 234 ở Baseline.
- Mục 5.1 và 8 lấy ảnh giao diện từ phiên bản demo hiện tại. Che key. Tách ngày tham khảo của UI khỏi dữ kiện gốc của Benchmark.
- Mục 6.1–6.3 ghi rõ Strict Pass và rubric, phân biệt 360 dự đoán Hybrid với 460 lần gửi. Dùng 13/22 khi nói riêng về câu cần kết luận của Hybrid Gemini trên Holdout-30.
- Mục 7.2 và 7.4–7.5 nêu phạm vi lịch sử, thiên lệch nguồn, hỏi lại quá mức và giới hạn của AI review.

Báo cáo dùng để trình bày là bản có hậu tố `_v2`. Dùng số liệu đợt chính của CS217-Official-v2 cho bảng so sánh và trình bày kết quả sau bổ sung riêng.
