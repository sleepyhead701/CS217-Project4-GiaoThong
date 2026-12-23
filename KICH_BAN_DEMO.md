# Kịch bản demo Project 4

Dự kiến trình bày trong 8–10 phút. Mở PowerShell tại thư mục CS217-Project4-GiaoThong và chạy ứng dụng bằng lệnh dưới đây.

~~~powershell
python -m streamlit run app.py
~~~

## 1 Giới thiệu phạm vi

Nêu mục tiêu tra cứu một hành vi, điều kiện áp dụng, chế tài và căn cứ. Giới thiệu bộ 300 trường hợp, mốc dữ liệu 10/11/2026 và ba tab. Nếu chưa có API key, chọn **Mẫu câu + cơ sở tri thức**. Hãy dùng chế độ này khi demo offline.

## 2 Một câu hỏi đủ dữ kiện

Nhập câu sau và bấm Tra cứu.

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn. Khung phạt thế nào?

Kết quả cần thấy là 18–20 triệu đồng theo điểm b khoản 9 Điều 6 và trừ 4 điểm GPLX theo điểm b khoản 16 Điều 6 Nghị định 168. Mở các link nguồn, sau đó mở Vết suy diễn.

Chuyển sang tab Knowledge Graph và xem hành vi OT06. Chỉ ra đường đi đến quy tắc, điều kiện, phạt tiền, điểm GPLX, điều khoản và văn bản. Trong tab Luật IF–THEN, chỉ ra điều kiện vi phạm hiệu lệnh và không gây tai nạn.

## 3 Câu hỏi thiếu dữ kiện

> Tôi vượt đèn đỏ thì bị phạt bao nhiêu?

UI dùng ngày tham khảo 10/11/2026 khi thiếu ngày. Chọn Ô tô và Không ở trường gây tai nạn. Muốn tra ngày khác, dùng **Đổi ngày**. Đối chiếu nhãn tham khảo với Inference Trace. Benchmark chạy Engine trực tiếp và có thể hỏi thêm ngày.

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

Trong **Cài đặt**, chọn **LLM + cơ sở tri thức**, chọn Kaggle, Gemini hoặc OpenAI và dùng key đúng nhà cung cấp. Không chiếu key. Câu sau cũng được mẫu câu nhận diện, vì vậy cần mở Dữ kiện từ câu hỏi để minh họa bước LLM.

> Hôm 10/11/2026 tôi lái xế hộp, cột đèn bắt dừng mà tôi vẫn chạy qua ngã tư; chẳng có tai nạn nào.

Mở Dữ kiện từ câu hỏi để đối chiếu loại xe, hành vi, ngày và đoạn trích. Model có thể cần xác nhận dữ kiện. Chỉ kết luận khi các điều kiện đủ.

Khi chưa có key, giới thiệu llm.py và chạy kiểm thử hợp đồng dưới đây. Nêu rõ kiểm thử này dùng phản hồi giả lập.

~~~powershell
python -m unittest -v test_llm.LLMTests.test_api_contract_and_semantic_route
~~~

## 8 Kiểm tra phủ định và ngoại lệ

- Nhập “Ô tô vượt đèn đỏ theo hiệu lệnh của CSGT ngày 10/11/2026, không gây tai nạn.” Chọn Có khi xác nhận đúng hướng xe, bấm Xem kết quả và xem căn cứ ngoại lệ.
- Nhập “Tôi lái ô tô ngày 10/11/2026, không chạy quá tốc độ 15 km/h, không gây tai nạn.” Hệ thống hỏi độ vượt, chưa gán 15 km/h.
- Nhập “Ô tô lùi xe trong hầm đường bộ ngày 10/11/2026, không gây tai nạn.” Xem GT-6-4-Đ và Vết suy diễn.

## 9 Kết quả đánh giá

Mở [báo cáo v2, trang 21–24](report/Bao_cao_Project4_v2.pdf#page=21) và [bảng điểm chính thức](results/official_v2/REPORT.md). Ở đợt chính, Hybrid Gemini đạt 78/100 trên IT100 v1.1 và 20/30 trên Holdout-30. Riêng 22 câu cần kết luận, 13 câu đạt. Rule-based đạt 36/100 và 7/30. IT100 đã dùng để cải tiến, Holdout-30 đã mở nhãn ở v1. Trên RealWorld-50, Handling đạt 15/50 với Hybrid Gemini và 8/50 với Hybrid GPT. Không có kết luận để chấm Grounding.

## Các điểm cần giải thích khi bảo vệ

- Vì sao chọn đồ thị và luật. Đồ thị liên kết hành vi, quy tắc theo phiên bản, chế tài và văn bản. Luật kiểm tra điều kiện và cho phép giải thích các bước đi đến kết luận.
- LLM làm gì. LLM trích xuất dữ kiện và đề xuất hành vi. Bộ suy diễn chọn chế tài từ tri thức có nguồn.
- Vì sao còn câu hỏi bổ sung. Thiếu dữ kiện làm thay đổi khung phạt và nhiều dòng chứa điều kiện cần xác nhận.
- So sánh ba phương pháp trên IT100 và Holdout-30 theo Strict Pass. Rule-based chạy lại offline. LLM-only dùng lại dự đoán v1. V2 chạy lại Hybrid với hai model trên ba tập, gồm cả RealWorld-50. Số dự đoán Hybrid hợp lệ là 353/360 ở đợt chính và 360/360 sau bổ sung. Điểm Hybrid GPT trên IT100 là 36/100 ở đợt chính và 39/100 sau bổ sung.
- Độ chính xác được hiểu thế nào. Các tỷ lệ thuộc bộ đánh giá nội bộ, có công bố ca thất bại, chưa phải chứng nhận pháp lý độc lập.

## 10 Kiểm tra giới hạn

- Nhập “Tài xế và hành khách đều không cài dây, mỗi người bị phạt thế nào?” và tách câu theo hướng dẫn.
- Hỏi học phí thi bằng lái. UI thông báo ngoài phạm vi trước khi gửi tới model.
- Thử ngày 15/12/2026. UI không có phiên bản tương ứng. Nếu bật xem tham khảo, giải thích rõ mốc dữ liệu.
- Hai hướng dẫn đầu là biện pháp ở giao diện sau khi khóa Benchmark. Các điểm đã công bố giữ nguyên.

## 11 Tình huống phản biện về tốc độ trên cao tốc

Chọn chế độ ngoại tuyến. Hỏi “Tôi chạy xe trên cao tốc với tốc độ 60km/h thì tôi có bị phạt không?”

1. Chỉ ra rằng 60 km/h là tốc độ thực tế. Hệ thống chưa có giới hạn để tính độ vượt.
2. Chọn ô tô và điền **tốc độ tối đa** 50 km/h. Đây là số giả định để thử phép tính. Để trống ô tối thiểu. Bấm Xem kết quả.
3. Xác nhận không gây tai nạn. Mở phần giải thích để xem phép trừ 60 − 50 = 10 km/h. Chuyển sang Luật IF–THEN, đối chiếu hai điều kiện của OT05 và mở Đồ thị tri thức để xem căn cứ.
4. Quay lại Hỏi đáp, mở Thông tin đã bổ sung và chọn Nhập lại. Với ô tô, thử khoảng 60–100 km/h. Giá trị bằng cận dưới nằm trong khoảng. Kết luận chỉ xét các giới hạn đã nhập.
5. Thử câu mới “Tôi lái ô tô trên cao tốc chạy 60 km/h, biển tốc độ tối thiểu 80 km/h, không gây tai nạn.” Kiểm tra phép so sánh 60 < 80 và mã GT-6-3-O.
6. Thử đảo hai cận, tối thiểu 100 và tối đa 60. Hệ thống yêu cầu sửa số liệu.

**Khi giảng viên hỏi về ngữ nghĩa**, giải thích cách tách vai trò của số đo, so sánh các cận và chọn nhóm quy tắc trước khi kiểm tra điều kiện. Hệ thống chưa tự biết biển báo theo vị trí thực tế. Dữ kiện bổ sung được giữ trong phạm vi một câu hỏi qua biểu mẫu. Kết quả benchmark đã công bố thuộc phiên bản cũ.
