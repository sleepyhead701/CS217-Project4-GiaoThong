# RealWorld-50 · Kết quả Rule-based offline

Chạy bằng `python evaluate_realworld.py` trên [bộ câu hỏi có nguồn](../data/realworld_50.md). Không gọi LLM. Hai bước được ghi riêng là tìm ứng viên bằng Engine.candidates và trả lời bằng Engine.answer.

## Truy xuất trước suy luận

| Chỉ số | Kết quả |
|---|---:|
| Có ít nhất một mã tham chiếu trong tập ứng viên | 12/33 (36.4%) |
| Có đủ mọi mã tham chiếu | 11/33 |
| Macro Recall (trung bình tỉ lệ mã tìm được trên từng câu) | 34.3% |
| Số ứng viên trung bình trên câu có nhãn | 2.64 |

Engine trả về tập ứng viên không xếp hạng. Tập càng rộng càng dễ chứa mã liên quan. Các chỉ số trên không đo độ đúng của câu trả lời, mức tiền, trừ điểm hay trích dẫn. Không so trực tiếp các tỉ lệ này với Accuracy của IT100.

Các câu không tìm thấy mã tham chiếu nào gồm RW01, RW02, RW03, RW04, RW05, RW08, RW09, RW10, RW12, RW15, RW22, RW23, RW24, RW26, RW27, RW28, RW29, RW30, RW31, RW32, RW33.

## Trạng thái đầu ra của cả 50 câu

| Nhóm | Số câu | Trạng thái và số lượng |
|---|---:|---|
| Truy xuất hành vi | 33 | clarify (15), no_data (18) |
| Tình huống cần xem xét riêng | 10 | clarify (2), no_data (8) |
| Ngoài phạm vi tra mức phạt | 7 | clarify (1), no_data (6) |

Trạng thái chỉ mô tả phản hồi quan sát được. Hãy đọc [bảng đối chiếu](../results/realworld_50.csv) để xem hệ thống có hỏi đủ dữ kiện, phân biệt đúng vai trò và tránh khẳng định khi thiếu căn cứ hay không. Để chấm mức phạt và điều khoản, cần lập đáp án pháp lý độc lập theo thời điểm áp dụng, chấp nhận yêu cầu bổ sung dữ kiện khi câu gốc còn thiếu.

Không phát hiện câu trùng sau khi chuẩn hóa Unicode, chữ hoa, dấu câu và khoảng trắng với evaluation, challenge, holdout và IT100. Các tình huống có thể trùng ý. Chưa loại trừ việc LLM đã gặp bài đăng trong dữ liệu huấn luyện.

SHA-256 của bộ câu hỏi kèm nhãn và nguồn

bf19ed60bdda33fff3f5abef047eb01dfd40f5f3e18244b6abf40be31c71da3c
