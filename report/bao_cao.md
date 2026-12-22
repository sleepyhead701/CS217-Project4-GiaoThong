# Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa
**CS217 · Project 4 · Nhóm 3 · Bản thảo kỹ thuật từ CS217-Official-v1**

## 1. Bài toán và phạm vi
Người dùng có thể hỏi cùng một hành vi bằng nhiều cách. Một câu hỏi tưởng như đủ ý vẫn có thể thiếu chủ thể, loại xe, thời điểm hoặc hậu quả quyết định chế tài. Hệ thống truy xuất ứng viên rồi kiểm tra từng điều kiện trước khi đưa ra kết luận. Mục tiêu đánh giá là xác định khi nào việc kết hợp LLM với CSTT giúp trả lời đúng và dẫn đúng căn cứ.

Bộ dữ liệu lấy mốc 10/11/2026. Workbook liên kết các trích đoạn Nghị định 100/2019/NĐ-CP, 123/2021/NĐ-CP, 168/2024/NĐ-CP và 238/2026/NĐ-CP. Các kết quả phản ánh dữ liệu đã lưu, chưa được thẩm định độc lập về hiệu lực và diễn giải pháp lý.

Trong 300 mã, 291 có hình thức chính là phạt tiền, 7 tịch thu phương tiện và 2 cảnh cáo. Có 72 dòng liên quan đến điểm GPLX, 24 có hình thức bổ sung, 22 có biện pháp khắc phục và 23 có trường sửa đổi. Các nhóm sau có thể trùng nhau.

Sáu phiên bản lịch sử chỉ thuộc OT06, GT-7-7-C, OT03 và OT04. Tổng cộng có 306 phiên bản luật. Số luật hiện hành trong snapshot có điều kiện confirm giảm từ 234 xuống 121/300 (40,33%). Tỷ lệ này đo cấu trúc luật. Tần suất hỏi lại phải đo trên truy vấn.

## 2. Biểu diễn và truy xuất tri thức
Chuỗi nghiệp vụ Hành vi → Mức phạt → Điều luật → Hình thức bổ sung được hiện thực bằng đồ thị 2.622 nút, 4.286 cạnh. Từ cách diễn đạt, hệ thống tìm hành vi, quy tắc theo phiên bản, các nhánh chế tài, điều khoản và văn bản. Điểm GPLX, hình thức bổ sung và khắc phục có căn cứ riêng.

Hệ luật dẫn mô tả điều kiện có kiểu, nhóm hội và tuyển, các khoảng giá trị cùng điều kiện ngoại lệ. Mô hình này cho phép tách việc tìm hành vi tương đồng khỏi việc kiểm tra đủ điều kiện. Kiến trúc tách CSTT, bộ suy diễn và giao diện dựa trên TH1–TH2 cùng tài liệu [7] và [8].

Cosine Similarity = (u · v)/(‖u‖ × ‖v‖) với hai vector khác 0. LSA dùng TF-IDF và TruncatedSVD tối đa 128 chiều. Bộ tìm kiếm yêu cầu hai token chung và ngưỡng 0,48. Khi thiếu ứng viên phù hợp phương tiện, Engine dùng ngưỡng 0,57, giữ tối đa 4 ứng viên cách điểm cao nhất không quá 0,07 trước khi mở rộng.

### Minh họa từ truy vấn đến căn cứ
Ví dụ OT06 theo dữ liệu nhóm. IF phương tiện là ô tô AND vi phạm hiệu lệnh đèn AND không gây tai nạn, sau khi xét ngoại lệ và phiên bản ngày 10/11/2026, THEN truy xuất khung 18–20 triệu đồng và trừ 4 điểm GPLX. Đối chiếu điểm b khoản 9 và điểm b khoản 16 Điều 6 của NĐ168 trong workbook. Nếu hậu quả chưa rõ thì hỏi lại.

<!-- page -->
## 3. Bộ suy diễn và kiểm tra tính nhất quán
### 3.1 Luồng tra cứu
Sau Text Normalization, hệ thống nhận diện vai trò, phương tiện, phủ định và độ chắc chắn. Ở chế độ Hybrid, LLM đề xuất hành vi và cung cấp dữ kiện kèm đoạn trích. Engine kiểm tra ứng viên, chọn phiên bản rồi đánh giá tiền đề. Dữ kiện chưa biết được giữ riêng với điều kiện đã xác định là sai.

| Trạng thái | Ý nghĩa của phản hồi |
|---|---|
| answer | Trả chế tài kèm căn cứ sau khi thỏa điều kiện. |
| clarify | Hỏi dữ kiện phân biệt các nhánh còn khả dĩ. |
| excluded | Nêu lý do loại trừ theo dữ kiện đã có. |
| version_gap | Thời điểm truy vấn thiếu phiên bản trong CSTT. |
| no_data | Không có căn cứ phù hợp để kết luận. |

Inference Trace cho phép xem điều kiện đã xét và lý do chọn nhánh. Người dùng có thể mở Knowledge Graph để lần từ hành vi sang phiên bản, chế tài và nguồn. Khi một câu diễn đạt lại chưa được nhận diện, việc nêu rõ hành vi và phương tiện giúp người dùng thử lại.

### 3.2 Kiểm tra theo TH3
Bộ kiểm tra sử dụng Bao đóng để phát hiện suy diễn dư thừa, thử rút gọn tiền đề có kiểm tra bảo toàn, kiểm tra mâu thuẫn và vòng lặp. Việc thử loại bỏ luật thực hiện trên bản sao. Kiểm tra logic trên phép chiếu Horn được bổ sung bằng kiểm tra khoảng và thời gian.

Kết quả kiểm tra gồm 527 → 527 luật Horn, 16.144 cặp so sánh và 25 nhóm khoảng. Không ghi nhận lỗi cấu trúc, khoảng hoặc thời gian trong phạm vi đã kiểm tra. Có 12 cặp trùng cách diễn đạt và một cặp có thể cùng khớp. Với GT-6-13 và GT-6-14, nếu cả tai nạn và tái phạm đều đúng, hệ thống trả no_data cho cách phối hợp, giữ căn cứ và không tự cộng tiền.

### 3.3 Giao diện Streamlit
Benchmark dùng đầu vào gốc. UI mặc định tham khảo ngày 10/11/2026 khi thiếu ngày và cho phép đổi ngày. Ngày vượt mốc cần chủ động chọn xem tham khảo. Hai hướng dẫn về nhiều chủ thể và chi phí học lái được thêm ở UI sau khi khóa phiên bản. Hiệu quả của chúng chưa được đo trong các bảng điểm.

<!-- page -->
## 4. So sánh Rule-based, LLM-only và Hybrid
Rule-based + Knowledge Base chạy offline. LLM-only trả lời trực tiếp. Hybrid LLM + Knowledge Base dùng LLM trích xuất dữ kiện rồi giao việc chọn chế tài cho Engine. Hai model qua Kaggle Model Proxy là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17.

IT100 v1.1 là tập tổng hợp đã dùng để phân tích lỗi. Nhóm dùng lại 200 dự đoán LLM-only có điều chỉnh định dạng trước đó. Holdout-30 được giữ riêng đến khi khóa thuật toán. Đợt mới có 200 dự đoán Hybrid IT100, 200 RealWorld-50 và 120 Holdout-30. Đợt chính hợp lệ 515/520, sau bổ sung 519/520, với 613 lần gửi tính cả retry. Riêng 30 lượt Rule-based Holdout chạy offline.

### 4.1 Phương pháp đo
Strict Pass Rate = số câu đạt mọi tiêu chí / tổng số câu. Chấm trạng thái, chế tài, tập căn cứ và URL theo yêu cầu, đồng thời kiểm tra đủ slot cần hỏi. Missing Exact kiểm tra khớp toàn bộ tập slot. Bảng dùng đợt chính, tính lỗi kỹ thuật là trượt. Báo cáo thêm Citation Precision, Recall, F1 và số lần trả lời khi nhãn yêu cầu trạng thái khác.

| Cấu hình | IT100 v1.1 | Holdout-30 |
| --- | --- | --- |
| Rule-based | 35/100 | 7/30 |
| LLM-only Gemini | 11/100 | 7/30 |
| LLM-only GPT | 4/100 | 3/30 |
| Hybrid Gemini | 81/100 | 20/30 |
| Hybrid GPT | 41/100 | 12/30 |

### 4.2 Error Analysis trên Holdout-30
Hybrid Gemini đạt 20/30 (66,67%), gồm 13/22 câu cần trả lời, 3/4 câu cần hỏi lại và 4/4 câu ngoài phạm vi. Trong 10 câu trượt, 9 câu hỏi lại quá mức (5 cần confirm, 2 có nhiều ứng viên, 2 thiếu dữ kiện trích xuất) và H022 thiếu slot. Gemini LLM-only đưa ra 21 câu trả lời nhưng không khớp chính xác tập căn cứ ở cả 21 câu. GPT LLM-only hỏi lại cả 22 câu cần trả lời.

Hybrid Gemini có kết quả cao nhất trong năm cấu hình ở hai tập trên. Tuy vậy, 20 câu đạt gồm cả các quyết định hỏi lại và từ chối đúng. Nếu chỉ xét nhóm phải trả lời, cấu hình này đạt 59,09%. Cỡ mẫu 30 câu giới hạn khả năng khái quát hóa.

### 4.3 Thay đổi so với Baseline
Trên IT100 v1.1, Rule-based tăng từ 24 lên 35 câu đạt. Khi tắt Embedding Search, kết quả là 33/100. Chênh lệch quan sát được khi bật lại là 2 điểm phần trăm. Hybrid Gemini tăng 65 → 81 và Hybrid GPT tăng 36 → 41. Nhiều thành phần cùng thay đổi giữa hai phiên bản.

Regression-61 thuộc lần chạy cũ. Rule-based đạt 61/61. Với Gemini 3.1 và 3.5 Flash Lite theo thứ tự, LLM-only đạt 4 và 10 câu, Hybrid đạt 53 và 40 câu. Có 19 lỗi kỹ thuật trong 244 lượt có model. Tập này dùng kiểm tra hồi quy.

<!-- page -->
## 5. Phân tích RealWorld-50
50 câu diễn đạt lại từ 50 URL, gồm 33 Retrieval, 10 Boundary và 7 Other. Có 31 nguồn cùng nhà xuất bản. Bảng dùng 249 phiếu AI review sau bổ sung, kể cả 50 phiếu Rule-based. RW09 của Hybrid GPT vẫn lỗi. Intent xét ý và vai trò, Handling xét cách xử lý dữ kiện và ngoại lệ, Grounding xét căn cứ. Mỗi cột loại các trường hợp không áp dụng (N/A).

| Cấu hình | Intent | Handling | Grounding |
| --- | --- | --- | --- |
| Rule-based | 29/47 | 12/50 | N/A |
| LLM-only Gemini | 49/50 | 13/50 | 1/34 |
| LLM-only GPT | 50/50 | 20/50 | 0/4 |
| Hybrid Gemini | 43/47 | 15/50 | N/A |
| Hybrid GPT | 28/45 | 10/49 | N/A |

GPT LLM-only đạt Intent 50/50 nhưng hỏi lại cả 50 câu. Hai cấu hình Hybrid đều đạt Handling 0/10 ở nhóm Boundary. Rule-based có nhật ký Retrieval với Hit Rate 24/33 và Macro Recall 71,21%. Kết quả cho thấy nhận ra ý định vẫn có thể dẫn đến phản hồi thiếu thông tin. Rubric chưa được chuyên gia pháp lý chấm độc lập.

## 6. Kết luận
Việc giao bước kiểm tra tiền đề và truy xuất căn cứ cho CSTT giúp Hybrid Gemini đạt 20/30 trên Holdout-30, so với 7/30 của từng phương pháp Rule-based và Gemini LLM-only. Điểm yếu nổi bật là hỏi lại khi câu đã có đủ thông tin. Cần bổ sung phiên bản lịch sử, kiểm tra câu nhiều vai trò, rà soát các phiếu Grounding và đo lại trên một tập độc lập mới nếu tiếp tục hiệu chỉnh.

Nguồn số liệu nằm trong results/official_v1/evaluation. Xem strict_metrics.csv, rw50_rubric.csv, it100_comparison.csv, rules_ablation.csv và báo cáo phân tích lỗi trong results/official_v1/analysis.

## Tài liệu đối chiếu
- [1] Đề tài môn Hệ CSTT 2026, Project 4, tr. 3–4. Đối chiếu yêu cầu và sản phẩm.
- [2] TH1, Thu thập và phân loại tri thức, tr. 5, 7, 21–30.
- [3] TH2, Thiết kế CSTT, tr. 5, 7–8, 17.
- [4] TH3, Kiểm tra tính nhất quán, tr. 5, 7, 9–10, 13.
- [5] TH4, Thiết kế thuật giải, tr. 8, 18. Chương 4 phần 1, tr. 5, 16, 20.
- [6] Slide bài giảng trong tltk, Bài 2 tr. 7–8, Bài 3 tr. 8, Bài 4 tr. 5, Bài 6 tr. 3–7, Bài 7a tr. 4, 19 và Bài 7b tr. 4.
- [7] Hien D. Nguyen và cộng sự (2022). A methodology for designing knowledge-based systems and applications. Chương 10, tr. 11–12 của tệp PDF trong tltk.
- [8] Nguyễn Đình Hiển, Phạm Thi Vương (2023). Phương pháp biểu diễn tri thức và các hệ thống ứng dụng thông minh. Tạp chí Khoa học Trường ĐHSP TP.HCM, 20(1), 135–152. DOI 10.54607/hcmue.js.20.1.3623(2023). Xem tr. PDF 7–10.
- [9] NĐ100/2019, NĐ123/2021, NĐ168/2024 và NĐ238/2026 theo bảng nguồn của nhóm. Đính kèm URL Công báo của từng căn cứ đã dùng từ cột U–X trong workbook.
