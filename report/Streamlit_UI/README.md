# Demo Streamlit · Project 4

Từ thư mục dự án, chạy `python -m streamlit run app.py`. Bản này dùng các thư viện sẵn có trong requirements.txt. Khi chuyển máy cần sao chép cả traffic_view.py và thư mục ui_assets.

1. Vào **Hỏi đáp**, chọn **Vượt đèn đỏ** rồi bấm **Tra cứu**. Chế độ mặc định là Rule-based + Knowledge Base, chạy offline. Muốn dùng Hybrid LLM + Knowledge Base, mở **Cài đặt**, chọn nhà cung cấp và model. Chỉ gửi câu hỏi tới nhà cung cấp khi bấm Tra cứu ở chế độ Hybrid.
2. Đọc chế tài, căn cứ và **Inference Trace**. Xem giá trị yêu cầu tại bước điều kiện đạt. Mở nhật ký gốc để đối chiếu với phản hồi của Engine. Nút tải TXT xuất câu hỏi, kết quả, căn cứ và nhật ký gốc. Không chia sẻ tệp nếu có dữ liệu cá nhân.
3. Mở **Knowledge Graph**. Chọn nút Quy tắc để tô các liên kết trực tiếp. Chọn lại để bỏ chọn. Dùng phím Tab và Enter hoặc chuột, nút phóng to và Đặt lại. Trên màn hình nhỏ, cuộn ngang trong khung. Tải SVG cho slide, mở đồ thị chi tiết để xem mọi phiên bản hoặc tải toàn bộ GraphML.
4. Đổi ngày xảy ra trong câu mẫu thành 10/11/2020 và tra cứu lại. Xem phiên bản tương ứng trong đồ thị. Chọn thủ công một phiên bản khác chỉ thay đổi nội dung tham khảo. Thẻ **Luật IF–THEN** hiển thị quy tắc chính của bảng dữ liệu.
5. Thử câu “Tôi vượt đèn đỏ thì phạt sao?” để xem biểu mẫu bổ sung. Thử “Học phí lái xe bao nhiêu?” để minh họa ngoài phạm vi. Khi chưa có kết luận, không dùng chế tài trong sơ đồ tham khảo làm câu trả lời.

## Ảnh giao diện local

[Trang chủ](desktop.jpg) · [Điện thoại](mobile.jpg) · [Kết quả](answer.jpg) · [Knowledge Graph](graph.jpg) · [Inference Trace](trace.jpg)

## Tra cứu khi không nêu ngày

- Với câu hỏi chung, ví dụ “Tôi lái ô tô vượt đèn đỏ, không gây tai nạn. Phạt bao nhiêu?”, kết quả tham khảo dùng mốc chốt dữ liệu 10/11/2026. **Đổi ngày** cho phép chọn ngày khác riêng cho câu đang xem, không cần gọi lại LLM.
- Ngày xảy ra đã nêu được ưu tiên. Nếu ngày đó là 15/12/2026, ứng dụng thông báo vượt mốc dữ liệu và cho bật **Xem bản tham khảo ngày 10/11/2026**. Không dùng bản tham khảo làm kết luận cho ngày 15/12/2026.
- Khi ngày chưa rõ, có nhiều ngày mâu thuẫn hoặc chỉ có ngày nhận thông báo, hệ thống vẫn có thể hỏi thêm. Cơ chế mặc định chỉ nằm ở giao diện. Bộ chấm và Benchmark giữ nguyên.

## Demo với Kaggle Model Proxy

Nếu cần, cài thư viện tùy chọn bằng `python -m pip install -r requirements-kaggle.txt` trong môi trường chạy Streamlit. Mở **Cài đặt → LLM + cơ sở tri thức → Nhà cung cấp → Kaggle**. Dán Kaggle API Token vào ô **Kaggle API key** trên máy, chọn Gemini 3 Flash Preview hoặc GPT-5.4 nano. Không dán nội dung kaggle.json, key của nhà cung cấp khác hoặc token tạm thời của Model Proxy.

Bấm **Tra cứu** để kiểm tra quota ngày và tháng rồi gửi câu hỏi và danh mục hành vi qua Kaggle. Mỗi lượt gửi thực có thể tiêu hao quota. Nếu không đủ dự phòng hoặc không xác minh được quyền truy cập thì ứng dụng dừng. Không tự gửi lại hoặc chuyển nhà cung cấp. Bấm **Xóa key Kaggle** sau khi demo.
