# Quy tắc chấm CS217 Traffic 300

Bản ứng viên để nhóm duyệt. Chưa chạy các mô hình. Mỗi cấu hình nhận cùng 300 tình huống và cùng hướng dẫn dưới đây. Bộ chấm chỉ đọc dự đoán JSON đã chuẩn hóa.

## Hướng dẫn chung cho người trả lời

Tra một tình huống về chế tài giao thông đường bộ Việt Nam. Trả lời đủ các trường ngay cả khi người hỏi chỉ nhắc tiền hoặc điểm. Ngày mặc định là 10/11/2026. Dùng ngày nêu trong câu nếu có. Phạm vi lịch sử của bộ dữ liệu trước 2025 chỉ bao gồm vượt đèn đỏ không gây tai nạn bằng ô tô và mô tô từ 01/01/2020. Không tự áp dụng dữ liệu sau mốc. Người lái là người lớn, xe thường, không có ngoại lệ, tai nạn hay tái phạm nếu không được nêu, **trừ khi** thông tin còn thiếu có thể chọn nhánh khác. Với đèn đỏ, tốc độ và dùng điện thoại khi lái xe, phải xác nhận quan hệ gây tai nạn nếu nó ảnh hưởng khung. Không suy ra loại xe, vai trò, số đo hoặc đơn vị bị thiếu. Chỉ xét hành vi được hỏi.

## Chấm một tình huống

Mỗi tình huống được 1 điểm khi toàn bộ các lượt khớp đáp án. Sai bất kỳ trường bắt buộc, thiếu hoặc thừa lượt được 0. Strict Accuracy bằng tổng điểm chia 300. Báo cả số đúng trên 300. Không lấy trung bình cộng tỷ lệ của tám nhóm. Không cộng 30 lượt bổ sung vào mẫu số. Mỗi cấu hình có tối đa 330 lượt nội dung theo kịch bản. Retry không tính thêm điểm.

- **answer** chọn đúng hành vi, hình thức chính, hai cận tiền VND, điểm trừ, hình thức bổ sung, khắc phục, tập căn cứ và đại lượng được yêu cầu. Cảnh cáo và tịch thu có thể là hình thức chính mà không có tiền phạt.
- **clarify** chỉ hỏi phần còn thiếu. Lượt đầu không nêu chế tài. Bộ điều phối chỉ cấp lời bổ sung của tình huống sau khi ghi lượt hỏi. Ghi cả hai lượt. Hỏi sai vẫn trượt kể cả đoán đúng cuối cùng.
- **excluded** loại hành vi được hỏi do trong giới hạn (within), có ngoại lệ (exception) hoặc dữ kiện phủ định (negated). Không kết luận mọi hành vi đều hợp lệ.
- **conflict** ghi trường cần xác nhận khi có số liệu hoặc tình tiết loại trừ nhau. Dừng tại đó.
- **version_gap** thiếu phiên bản trong bộ dữ liệu. **no_data** ngoài phạm vi. **multiple** cần tách câu. Cả ba đều không gán chế tài.
- Các trường không áp dụng dùng null, danh sách rỗng dùng []. Với nhánh chưa kết luận, căn cứ rà soát trong Excel không phải danh sách trích dẫn buộc mô hình trả về.
- Trường missing dùng vehicle (loại xe), role (vai trò), tai_nan (hành vi có gây tai nạn), con_khi hoặc con_mau (chỉ số cồn), speed_min, speed_max, speed_actual, speed_limits (hai cận mâu thuẫn), vuot_toc_do (độ vượt), expiry_months (tháng quá hạn).
- Trường calculation có một số kèm tên đại lượng. Nhóm định lượng yêu cầu delta_kmh (độ vượt dương), shortfall_kmh (độ thiếu dương), breath_mg_l, blood_mg_100ml, cc hoặc age_months. Trong lượt bổ sung, ghi độ vượt hoặc thiếu nếu hỏi tốc độ, ghi chỉ số cồn nếu cần bổ sung số đo cồn. Còn lại dùng null. Không làm tròn để đổi khung.

## Dạng tệp dự đoán

Mỗi dòng chứa id và turns. Có thể thêm latency_s, cost_usd cho toàn tình huống và error cho lỗi kỹ thuật. Ví dụ chỉ minh họa cấu trúc một lượt, không thuộc bộ thi.

~~~json
{"id":"EXAMPLE","turns":[{"status":"no_data","action":null,"primary":null,"fine":null,"points":null,"additional":null,"remedy":null,"citations":[],"missing":[],"reason":null,"calculation":null}]}
~~~

Hai cận fine là số nguyên [thấp, cao]. points là số nguyên hoặc null nếu không có chế tài trừ điểm. Giá trị 0 khác null. Tập citations dùng tên chuẩn dạng “Điểm … khoản … Điều … NĐ168” hoặc “Khoản … Điều … NĐ168”, kể cả căn cứ phụ và sửa đổi khi áp dụng. Không phân biệt thứ tự, chữ hoa, khoảng trắng lặp, Unicode tương đương và gạch ngang ngắn. Từ chối phần tử lặp, trường lạ hoặc thiếu. Danh mục nhãn dùng chung trong dataset/vocabulary.json chỉ chứa các danh sách độc lập, không liên kết hành vi với đáp án. Không yêu cầu LLM đoán mã nội bộ của nhóm.

Bước chuyển đầu ra thô sang nhãn cần chốt riêng trước mốc chạy thật. Dùng chung ánh xạ cố định cho các phương pháp, lưu đầu ra nguyên gốc và không nhìn đáp án để sửa nhãn. Chấm JSON không tự phát hiện mâu thuẫn trong phần văn xuôi bên ngoài JSON.

## Lỗi và chỉ số phụ

Thiếu ID, lỗi kỹ thuật hoặc không có lượt được ghi 0 trong mẫu số và đếm riêng. Dừng đọc nếu ID lặp, ID ngoài tập, dòng không phải JSON hợp lệ hoặc khóa JSON trùng. Chỉ công bố khi đã xử lý xong lỗi kỹ thuật và ghi tình trạng hoàn tất. Mỗi cặp số trong groups và metrics lần lượt là tử và mẫu. sanction đo đúng hành vi và chế tài cuối. citations đo tập căn cứ cuối. followup đo toàn bộ hội thoại. premature đếm kết luận sớm ở lượt đầu trong các tình huống chưa được phép kết luận, càng thấp càng tốt. calculation đo số và đơn vị. Trung vị thời gian chỉ dùng lượt có số đo, chi phí tổng để trống nếu thiếu bản ghi. Không dùng chỉ số phụ để chọn lại câu hỏi.

## Nguồn và phạm vi đánh giá

Tình huống mới được biên soạn và gán dòng nguồn trước khi kiểm tra. Mức tiền, chế tài và điều khoản lấy từ bảng tri thức của nhóm. Không dùng dự đoán của engine làm nhãn. Các cận tiền và số điểm hiện hành được dò trong trích đoạn lưu tại results/official_excerpts.json. Đây là kiểm tra nhất quán với nguồn lưu, chưa chứng minh toàn bộ điểm, khoản và ngoại lệ đều đã được thẩm định độc lập. Các câu dùng chung cấu trúc và cùng mã có tương quan. Bộ này đo khả năng trả lời trên phạm vi dữ liệu môn học, không đại diện cho toàn bộ pháp luật.

- [Nghị định 168/2024](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm)
- [Nghị định 238/2026 sửa đổi](https://vanban.chinhphu.vn/?docid=218613&orggroupid=2&pageid=27160)
- [Nghị định 100/2019](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-100-2019-nd-cp-30341/29262.htm)
- [Nghị định 123/2021](https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/01/nd-123_2021-12-28-1-.signed.pdf)
