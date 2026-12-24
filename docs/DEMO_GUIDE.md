# Hướng dẫn demo V3

Cài thư viện theo [README](../README.md), rồi chạy `python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8513` trong môi trường đã cài. Trên Windows có thể nhấp đúp [Mo_Demo_V3.bat](../Mo_Demo_V3.bat). Mở [127.0.0.1:8513](http://127.0.0.1:8513). Dùng Ctrl+C trong cửa sổ máy chủ để dừng. Nếu cổng này đã có ứng dụng khác, đổi số cổng trong lệnh.

## Kịch bản 1. Hỏi bổ sung và giải thích OT06

1. Giữ chế độ **Mẫu câu + cơ sở tri thức**. Nhập “Tôi vượt đèn đỏ thì bị phạt bao nhiêu?” rồi bấm **Tra cứu**.
2. Ở phần **Bổ sung thông tin**, chọn ô tô và xác nhận không gây tai nạn. Nếu câu chưa nêu ngày, xem mốc tham khảo 10/11/2026 hoặc bấm **Đổi ngày**. Bấm **Xem kết quả**.
3. Thử lại bằng câu đầy đủ “Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn.” Kiểm tra mã OT06 và phần **Căn cứ áp dụng**.
4. Mở **Vì sao hệ thống đưa ra kết quả này?** để xem các điều kiện. Chọn **Đồ thị tri thức** rồi **Luật IF–THEN** để đối chiếu cùng mã và phiên bản.
5. Đổi năm trong câu đầy đủ thành 2020 và tra cứu lại. Phiên bản được chọn trong đồ thị phải thay đổi theo thời điểm. Chọn phiên bản thủ công trong đồ thị chỉ thay đổi nội dung xem thêm.

## Kịch bản 2. Tốc độ thực tế và giới hạn

Nhập “Tôi chạy xe trên cao tốc với tốc độ 60 km/h thì tôi có bị phạt không?”. Ứng dụng cần hỏi phương tiện và giới hạn áp dụng. Con số 60 trong câu chỉ là tốc độ thực tế. Xem [biểu mẫu hỏi lại](../report/Streamlit_UI/speed.jpg).

Dùng **Câu hỏi mới** để bắt đầu tình huống khác. Thử “Tôi lái ô tô chạy 75 km/h ở đoạn đường giới hạn 60 km/h ngày 10/11/2026 và không gây tai nạn.” Đối chiếu phép tính chênh lệch 15 km/h trong phần giải thích.

## Kịch bản 3. Dữ kiện chưa chắc chắn

So sánh “Tôi lái ô tô lùi xe trên đường một chiều, không gây tai nạn.” với “Tôi định lùi xe trên đường một chiều.” Ở câu thứ hai, kiểm tra xem hệ thống có tránh kết luận hành vi đã xảy ra hay không. Với một câu ngoài phạm vi như “Học phí thi bằng lái xe ô tô bao nhiêu tiền?”, hệ thống cần báo giới hạn dữ liệu.

## Chế độ Hybrid tùy chọn

Trong **Cài đặt**, chọn **LLM + cơ sở tri thức** rồi chọn nhà cung cấp. Với Kaggle, cài thêm bằng `python -m pip install -r requirements-kaggle.txt` trong môi trường đang chạy. Nhập khóa trong trường được che. OpenAI và Gemini cũng có thể dùng biến môi trường tương ứng `OPENAI_API_KEY` hoặc `GEMINI_API_KEY`.

Trước khi gửi, kiểm tra đúng nhà cung cấp và mô hình. Chỉ dùng dữ liệu mẫu. Chế độ này có thể gửi câu hỏi và danh mục hành vi ra ngoài, phát sinh chi phí theo tài khoản. Không chụp khóa hoặc chia sẻ tệp tải về có dữ liệu cá nhân. Nếu không có khóa, chuyển về **Mẫu câu + cơ sở tri thức**. Lệnh [chấm điểm](../benchmark_300/README.md) luôn dùng dữ liệu đã lưu.
