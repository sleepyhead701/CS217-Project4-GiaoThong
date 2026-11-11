# Kịch bản demo Project 4

Dự kiến trình bày trong 8–10 phút. Mở PowerShell tại thư mục Project4_GiaoThong và chạy ứng dụng bằng lệnh dưới đây.

~~~powershell
python -m streamlit run app.py
~~~

## 1 Giới thiệu phạm vi

Nêu mục tiêu tra cứu một hành vi, điều kiện áp dụng, chế tài và căn cứ. Giới thiệu bộ 300 trường hợp, mốc dữ liệu 10/11/2026 và ba tab. Nếu chưa có API key, chọn **Mẫu câu + cơ sở tri thức**. Phần gọi model thật hiện chờ cấu hình key.

## 2 Một câu hỏi đủ dữ kiện

Nhập câu sau và bấm Tra cứu.

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn. Khung phạt thế nào?

Kết quả cần thấy là 18–20 triệu đồng theo điểm b khoản 9 Điều 6 và trừ 4 điểm GPLX theo điểm b khoản 16 Điều 6 Nghị định 168. Mở các link nguồn, sau đó mở Vết suy diễn.

Chuyển sang tab Đồ thị tri thức và xem hành vi OT06. Chỉ ra đường đi đến quy tắc, điều kiện, phạt tiền, điểm GPLX, điều khoản và văn bản. Trong tab Bộ luật, chỉ ra điều kiện vi phạm hiệu lệnh và không gây tai nạn.

## 3 Câu hỏi thiếu dữ kiện

> Tôi vượt đèn đỏ thì bị phạt bao nhiêu?

Hệ thống cần hỏi loại phương tiện, ngày và quan hệ gây tai nạn. Chọn Ô tô, ngày 01/01/2025 và Không ở trường gây tai nạn, rồi bấm Tiếp tục suy diễn. Chỉ sau bước này mới thấy mức phạt của trường hợp đã xác nhận.

## 4 Hai phía của ngày đổi luật

Lần lượt tra hai câu sau.

> Ngày 14/08/2026, ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau và không dùng thiết bị an toàn.

> Ngày 15/08/2026, ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau và không dùng thiết bị an toàn.

Ngày 14/08 cần thấy 800.000–1.000.000 đồng theo điểm m khoản 3 Điều 6. Ngày 15/08 cần thấy cảnh cáo theo khoản 1a Điều 6, bổ sung bởi khoản 1 Điều 2 Nghị định 238. Nêu rõ đây là trường hợp ô tô gia đình và thiết bị an toàn. Vị trí ngồi cùng hàng người lái có nhánh riêng.

## 5 Ngày nhận thông báo khác ngày xảy ra

> Ô tô vượt đèn đỏ ngày 31/12/2024, nhưng đến 02/01/2025 mới nhận thông báo. Không gây tai nạn.

Kết quả cần thấy là 4–6 triệu đồng và tước GPLX 1–3 tháng theo phiên bản Nghị định 100 đã sửa bởi Nghị định 123. Hệ thống dẫn thêm khoản 1 Điều 54 Nghị định 168 để giải thích chuyển tiếp.

## 6 Ngoại lệ và giới hạn dữ liệu

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 vì CSGT cho tôi đi.

Hệ thống loại quy tắc đèn đỏ khi đi đúng hiệu lệnh cho phép, kèm căn cứ khoản 2 Điều 11 Luật Trật tự an toàn giao thông đường bộ.

> Tôi lái ô tô gắn biển số không khớp đăng ký ngày 10/11/2026. Tôi là chủ xe.

Hệ thống dẫn sang nhánh chủ phương tiện tại Điều 32 qua khoản 3 Điều 47. Chỉ ra giới hạn corpus ở Điều 6–19 và việc cần dữ liệu riêng để tính chế tài Điều 32.

## 7 Phần LLM

Khi có key, chọn **LLM + cơ sở tri thức** và thử câu sau.

> Hôm 10/11/2026 tôi lái xế hộp, cột đèn bắt dừng mà tôi vẫn chạy qua ngã tư; chẳng có tai nạn nào.

Mở Dữ kiện từ câu hỏi để đối chiếu loại xe, hành vi, ngày và đoạn trích. Model có thể cần xác nhận dữ kiện. Chỉ kết luận khi các điều kiện đủ.

Khi chưa có key, giới thiệu llm.py và chạy kiểm thử hợp đồng dưới đây. Nêu rõ kiểm thử này dùng phản hồi giả lập.

~~~powershell
python -m unittest -v test_llm.LLMTests.test_api_contract_and_semantic_route
~~~

## 8 Kết quả đánh giá

Mở report/Bao_cao_Project4.pdf và results/evaluation.json. Nêu 61 câu nội bộ, mẫu câu đạt 61/61 sau khi sửa và bốn cấu hình OpenAI chưa chạy. Mở results/fix_six_cases.json để đối chiếu sáu ca trước và sau sửa, đồng thời giải thích đây là bộ kiểm thử đã tham gia sửa lỗi.

Các số đếm trên thuộc bản dữ liệu và mã nguồn trong kết quả. Khi cập nhật, chạy lại công cụ và tạo lại báo cáo trước khi sử dụng số mới.

## Các điểm cần giải thích khi bảo vệ

- Vì sao chọn đồ thị và luật. Đồ thị liên kết hành vi, quy tắc theo phiên bản, chế tài và văn bản. Luật kiểm tra điều kiện và cho phép giải thích các bước đi đến kết luận.
- LLM làm gì. LLM trích xuất dữ kiện và đề xuất hành vi. Bộ suy diễn chọn chế tài từ tri thức có nguồn.
- Vì sao còn câu hỏi bổ sung. Thiếu dữ kiện làm thay đổi khung phạt và nhiều dòng chứa điều kiện cần xác nhận.
- So sánh như thế nào. Hai model mặc định được chạy độc lập và kết hợp CSTT trên cùng bộ câu hỏi, cùng bộ chấm. Mẫu câu là cấu hình cục bộ để đối chiếu.
- Độ chính xác được hiểu thế nào. Các tỷ lệ thuộc bộ đánh giá nội bộ, có công bố ca thất bại, chưa phải chứng nhận pháp lý độc lập.
