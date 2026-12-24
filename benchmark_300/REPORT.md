# Traffic 300 – Kết quả sau hiệu chỉnh V3

**Hybrid Gemini đạt 236 trên 300 tình huống, hơn hệ luật 92 câu.** Đây là kết quả chấm lại trên cùng bộ đề sau khi phân tích lỗi RC2. Ba cấu hình dùng chung cơ sở tri thức, LSA dự phòng và bộ chấm. Hai cấu hình Hybrid dùng lại phản hồi của mô hình đã lưu.

## Kết quả chính

| Cấu hình | RC2 | V3 | Tỷ lệ V3 | Lỗi kỹ thuật V3 |
|---|---:|---:|---:|---:|
| Hệ luật + LSA | 85/300 | 144/300 | 48,00% | 0 |
| Hybrid GPT-5.4 nano | 99/300 | 130/300 | 43,33% | 18 |
| Hybrid Gemini 3 Flash Preview | 177/300 | 236/300 | 78,67% | 3 |

Mỗi tình huống chỉ tính một lần. Tất cả trường bắt buộc và lượt hội thoại phải khớp. Lỗi kỹ thuật nhận 0 điểm. Số liệu của hai cấu hình độc lập được giữ trong [bảng tổng hợp đầy đủ](review_v3/summary.json).

## Số đạt theo nhóm

| Nhóm | Hệ luật + LSA | Hybrid GPT | Hybrid Gemini |
|---|---:|---:|---:|
| Tra cứu | 45/120 | 49/120 | 89/120 |
| Định lượng | 40/45 | 29/45 | 42/45 |
| Đời thường | 12/45 | 10/45 | 35/45 |
| Hỏi bổ sung | 7/30 | 6/30 | 19/30 |
| Phủ định và ngoại lệ | 16/24 | 7/24 | 17/24 |
| Theo thời điểm | 13/15 | 9/15 | 13/15 |
| Ngoài phạm vi | 11/12 | 12/12 | 12/12 |
| Nhiều hành vi hoặc chủ thể | 0/9 | 8/9 | 9/9 |
| **Tổng** | **144/300** | **130/300** | **236/300** |

Hybrid Gemini đạt thêm 23 câu đời thường so với hệ luật. Trong 64 tình huống Hybrid Gemini chưa đạt, 31 thuộc nhóm tra cứu và 11 thuộc nhóm hỏi bổ sung. Nhóm nhiều hành vi chỉ có 9 câu nên cần thêm dữ liệu trước khi suy rộng.

## Giới hạn và kiểm chứng

Kết quả V3 trên 111 câu còn lại sau bước chia dữ liệu của Hybrid Gemini là 70/111, so với 65/111 ở RC2. Cả hai phần đều thuộc bộ đề nhóm đã xem kết quả. Xem [phương pháp, giả định riêng của benchmark và cách chấm](../docs/EVALUATION.md).

Dùng `python -B -X utf8 benchmark_300/verify_v3.py --groups` từ thư mục dự án để đối chiếu bảng với dự đoán. Xem [kết quả RC2](results_rc2/REPORT.md) và [hướng dẫn bộ đề](README.md).
