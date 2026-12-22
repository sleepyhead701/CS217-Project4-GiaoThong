# Inference Engine v2 · Phân tích 51 câu hỏi lại trên IT100 v1.1

**Kết quả chính.** 39 quy tắc đã được chuyển từ điều kiện xác nhận thủ công sang kiểm tra dữ kiện có kiểu. Trên IT100 có thêm 3 câu trả lời đúng đầy đủ, không mất câu đã đạt. Số luật giảm mạnh hơn số lượt hỏi lại vì phần lớn 51 câu vướng trích xuất dữ kiện hoặc chọn ứng viên.

[51 câu và vết suy diễn](../results/inference_v2/clarify_51.csv) · [39 luật đã chuyển](../results/inference_v2/converted_rules.csv) · [Kết quả từng câu](../results/inference_v2/IT100.json) · [TH3](../results/inference_v2/consistency.json)

## 1. Phân tích theo nguyên nhân

Chọn các câu có Ground Truth là answer nhưng bản trước trả clarify. Đây là sai khác theo bộ chấm, chưa đủ để khẳng định mọi câu hỏi bổ sung đều vô lý về mặt pháp lý. Phân nhóm theo dấu hiệu đầu tiên trong bảng, mỗi câu tính một lần.

| Dấu hiệu ở bản trước | Số câu | Chuyển sang đúng | Còn hỏi lại |
|---|---:|---:|---:|
| Mã đúng không nằm trong danh sách case_ids khi hỏi lại | 6 | 0 | 6 |
| Có mã đúng nhưng luật tương ứng còn confirm:* | 7 | 0 | 7 |
| Thiếu độ vượt tốc độ, số đo nồng độ cồn hoặc thời hạn GPLX | 11 | 1 | 10 |
| Thiếu thông tin về hậu quả tai nạn | 3 | 0 | 3 |
| Các điều kiện có kiểu khác, gồm hành vi, vai trò và ngoại lệ | 24 | 2 | 22 |
| **Tổng** | **51** | **3** | **48** |

Trong 7 câu liên quan đến luật thủ công, 5 câu yêu cầu trực tiếp trường confirm:* của luật đúng và 2 câu còn nhiều ứng viên. Có thêm 3 câu hỏi trường confirm:* của ứng viên khác mã đúng. Do đó đếm chuỗi confirm:* trong missing cho ra 8 câu, không trùng với khái niệm trên. Nhóm định lượng gồm 8 câu tốc độ, 2 câu nồng độ cồn và 1 câu GPLX. Câu có nhiều trường thiếu có thể mang nhiều nguyên nhân.

IT010, IT043 và IT067 đạt Strict Pass sau sửa. IT035 chuyển từ no_data sang clarify. Như vậy 48 câu cũ và 1 câu mới tạo thành 49 câu cần hỏi lại trong 78 câu cần kết luận. Bản mới còn 9 câu có khóa confirm:* trong missing ở nhóm này, tăng 1 dù số luật chứa khóa đã giảm. Cả 7 câu ở nhóm luật thủ công ban đầu vẫn chưa đạt. Không thay các trường thiếu bằng giá trị mặc định để tăng điểm.

## 2. Cách sửa và giới hạn

- [rules.py](../rules.py) dùng lại các tiền đề về vận hành xe, tình trạng thiết bị, biển số, đăng kiểm, bảo hiểm, môi trường và tín hiệu theo điều kiện IF trong workbook. Các nhánh chủ phương tiện giữ nguyên điều kiện ngoại lệ. Khi chưa biết chủ xe, hệ thống hỏi tiếp. Tên hành vi hoặc điểm cosine không đủ để xác nhận toàn bộ tiền đề.
- [measures.py](../measures.py) tách tốc độ thực tế, giới hạn và độ vượt. Chỉ tính chênh lệch khi có đơn vị và số đo nhất quán. Tách thời hạn GPLX khỏi đăng kiểm. Không tự quy đổi số ngày thành tháng. [engine.py](../engine.py) phân biệt các nhánh đăng kiểm theo mốc một tháng và giữ kiểm tra ngày hiệu lực.
- [Kiểm thử riêng](../test_inference_v2.py) dùng tình huống dựng từ điều kiện workbook cho 39 mã cùng các ca phủ định, mơ hồ, thiếu đơn vị, sai vai trò và ranh giới. Các test này kiểm tra kỹ thuật, không thay thế thẩm định pháp lý.
- Trước sửa đã lưu [phân nhóm](../results/inference_v2/clarify_before.json) và [bản mã cũ](../results/inference_v2/previous). Không đưa ID câu hỏi, đáp án hay câu test vào Engine. Không thay nhãn, ngưỡng LSA hoặc bộ chấm. Chỉ đo lại IT100 sau khi kiểm thử riêng. IT100 đã được dùng phân tích lỗi, nên đây là kết quả hồi quy. Cần một tập chưa dùng trong phát triển để đo tổng quát hóa.

## 3. So sánh offline

| Chỉ số | Baseline | Trước đợt sửa | Inference Engine v2 |
|---|---:|---:|---:|
| Luật còn confirm:* | 234/300 | 185/300 | 146/300 |
| Strict Pass Rate IT100 | 24/100 | 30/100 | 33/100 |
| Đúng đầy đủ trong 78 câu cần kết luận | 13 | 15 | 18 |
| Hỏi lại trong 78 câu | 14 | 51 | 49 |
| no_data trong 78 câu | 50 | 11 | 10 |
| Unsafe Answers | 1/22 | 0/22 | 0/22 |
| RealWorld-50 · Hit Rate | 12/33 | 24/33 | 24/33 |

Bản cuối trả lời 18/78 câu cần kết luận, tất cả 18 câu khớp Ground Truth. Có 49 clarify, 10 no_data và 1 version_gap. RealWorld-50 trả 38 clarify, 12 no_data, chưa có answer. Chưa chấm tay lại phản hồi mới. Development 61/61, Challenge 12/12, Holdout cũ 12/12. Không chạy lại LLM-only hoặc Hybrid qua API.

[Audit](../results/inference_v2/audit.json) ghi nhận 97 kiểm thử đạt, bỏ qua một test API thật. Kiểm tra 25 nhóm khoảng số và 306 phiên bản không phát hiện khoảng trống nội bộ hoặc lỗi hiệu lực. Vẫn cần đối chiếu GT-6-13 và GT-6-14 khi đồng thời gây tai nạn và tái phạm.

## 4. Tái lập và ưu tiên tiếp theo

Chạy tại thư mục dự án. Các tệp sinh mới nằm trong results/inference_v2. Giữ bản so sánh trước ở results/improved. Nếu đã chấm thủ công, lưu phiếu riêng trước khi tạo lại thư mục review.

```powershell
python -B compare_offline.py
python -B analyze_clarify.py
python -B audit_project.py --tests
```

Ưu tiên đánh giá riêng khả năng phân biệt người lái và hành khách, đối sánh phương tiện, trích xuất đơn vị và các dữ kiện thiếu. Dùng câu mới có cả ví dụ dương và phản ví dụ khi mở rộng luật, sau đó đánh giá trên Holdout độc lập.
