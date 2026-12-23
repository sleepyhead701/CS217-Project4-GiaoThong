# Rà soát EV044 và các câu thiếu ngữ cảnh đo

Nhánh phát triển `fix/measurement-clarification` tách từ `fef0ca5`. Bản đối chiếu là mã đã đưa lên GitHub trước khi sửa. Tag `CS217-Official-v2` tiếp tục trỏ tới `c61c4da`. Không thay đổi tập câu hỏi, Ground Truth, ngưỡng LSA, bộ chấm, manifest hay kết quả chính thức.

## Hiện tượng và cách sửa

Với câu “Tôi lái ô tô được đo 0,25 nhưng chưa rõ đơn vị ngày 10/11/2026”, bản cũ chọn GT-17-3 do LSA trả điểm 0,582. Nhánh hỏi về đại lượng chưa xác định chỉ chạy khi tập ứng viên rỗng. Uncertainty Detection còn làm mất ngày vì xét cả phần đứng sau “chưa rõ đơn vị”.

Bản sửa xác định ngữ cảnh số đo trước bước chọn ứng viên. Nếu chưa biết đại lượng, hệ thống yêu cầu người dùng bổ sung tên đại lượng, giá trị và đơn vị trực tiếp trong câu hỏi. Không tự gán nồng độ cồn, tốc độ hoặc một hành vi khác. Ngày đã nêu vẫn được giữ. Nếu biết là nồng độ cồn nhưng thiếu đơn vị, có thể tiếp tục qua biểu mẫu khí thở hoặc máu. Nếu có hai đơn vị thay thế nhau hoặc đơn vị bị nghi ngờ, hệ thống yêu cầu kiểm tra lại. Câu có số đo tốc độ cụ thể được tách khỏi giới hạn trên biển và mức vượt.

Giao diện kiểm tra đầu vào mơ hồ trước khi gửi đến nhà cung cấp. Đường xử lý Hybrid cũng kiểm tra lại đề xuất từ LLM. Các kiểm tra Hybrid dùng mock và dữ kiện giả lập, chưa thử dịch vụ trực tiếp.

## Kết quả ngoại tuyến

| Kiểm tra | Kết quả |
|---|---|
| Toàn bộ unittest | 146 bài, 145 đạt, 1 bỏ qua vì cần OpenAI thật |
| Regression-61 | Strict Pass 61/61 ở cả hai bản. EV044 chuyển từ hỏi nhầm luật và ngày sang hỏi đại lượng và đơn vị. |
| IT100 v1.1 | Rule-based 36/100 ở cả hai bản |
| Holdout-30 | Rule-based 7/30 ở cả hai bản |
| RealWorld-50 | 50/50 đầu ra Rule-based không đổi ở các trường đối chiếu. Không chấm lại rubric. |
| Biến thể tổng hợp | 135/135 ca hỏi lại đúng chủ đề, không gắn mã và giữ ngày. Đây là kiểm tra theo mẫu. |

Trên 241 câu, phần so sánh gồm trạng thái, mã ứng viên, các trường cần hỏi, chế tài và trích dẫn. Chỉ EV044 thay đổi trong các trường này. Không so khớp nguyên văn câu trả lời hoặc vết suy diễn. Điểm Strict Pass cũ không phát hiện câu hỏi lại sai vì nhãn EV044 có danh sách trường bắt buộc rỗng. Bài kiểm thử bổ sung kiểm tra cả nội dung gợi ý, mã hành vi, căn cứ, các trường bổ sung và giao diện Streamlit.

135 biến thể được tạo bằng cách kết hợp 3 cách nêu phương tiện, 5 cách diễn đạt số đo, 3 giá trị và 3 cách nêu ngày hoặc tình trạng chưa rõ đơn vị. Những biến thể có chung khuôn câu. Không gộp vào các tập chính thức và không suy rộng kết quả này thành độ chính xác thực tế.

## Kiểm tra lại

Từ nhánh sửa, dùng Python 3.12 có đủ thư viện. Cần lịch sử Git chứa commit v2 để đối chiếu các tệp đã khóa. Không chạy benchmark chính thức bằng mã đã sửa. Trình xác minh v2 phải từ chối mã khác SHA-256.

~~~powershell
$env:RUN_LLM_LIVE = "0"
python -B -m unittest -v test_measurement_context
python -B -m unittest discover
~~~

Các bài kiểm tra lịch sử đọc đúng mã nguồn gốc từ Git trong thư mục tạm. Bài kiểm tra riêng xác nhận bộ chạy v2 từ chối phiên bản phát triển. Bản v2 gốc vẫn khớp cả 50 tệp của manifest và 9 đầu vào chấm điểm.
