# Đề cương báo cáo Project 4
**Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa**

CS217 · Hệ Cơ sở tri thức · Nhóm 3 · CS217-Official-v1 · Mốc dữ liệu 10/11/2026

## Phần đầu báo cáo
- Trang bìa theo mẫu của lớp, danh sách thành viên, MSSV và bảng phân công theo sản phẩm thực tế. Bổ sung mục lục, danh mục hình, bảng và từ viết tắt.
- Tóm tắt khoảng 150–200 từ. Nêu nhu cầu tra cứu bằng tiếng Việt, 300 trường hợp, Hệ luật dẫn kết hợp Knowledge Graph, cách dùng LLM và kết quả Holdout-30. Ghi cả hạn chế về phạm vi pháp lý và số câu hỏi lại.
- Từ khóa đề xuất gồm Knowledge Base, Semantic Matching, Inference Engine, Knowledge Graph và Large Language Model (LLM).

## Chương 1. Giới thiệu đề tài (2–3 trang)
### 1.1 Bối cảnh và bài toán
Mở đầu bằng hai cách diễn đạt cùng một hành vi, chẳng hạn “vượt đèn đỏ” và “đèn đã chuyển đỏ mà vẫn chạy qua”. Đặt vấn đề về sự khác nhau giữa nhận diện ý định, xác định điều kiện và tìm đúng căn cứ. Dùng cả một ví dụ nhận diện chưa thành công để minh họa giới hạn.

### 1.2 Mục tiêu và phạm vi
Đầu vào là câu hỏi tự nhiên, có thể thiếu phương tiện, vai trò, thời điểm hoặc hậu quả. Đầu ra gồm hành vi, chế tài, hình thức bổ sung nếu có và căn cứ cụ thể. Nếu chưa đủ dữ kiện thì hỏi lại. Nếu thiếu căn cứ, phải thông báo “Không biết / Không có dữ liệu”.

### 1.3 Câu hỏi nghiên cứu
- RQ1. So với Rule-based và LLM-only, Hybrid thay đổi Strict Pass Rate và khả năng trích dẫn trên Holdout-30 như thế nào?
- RQ2. Khi tắt Embedding Search, số câu đạt của Rule-based trên IT100 v1.1 thay đổi bao nhiêu?
- RQ3. Những trường hợp nào khiến hệ thống hỏi lại quá mức hoặc xử lý thiếu ý trên câu hỏi thực tế?

### 1.4 Đóng góp và bố cục
Nêu ba sản phẩm có thể kiểm chứng gồm CSTT có phiên bản, bộ suy diễn có Inference Trace và thí nghiệm so sánh ba phương pháp. Dẫn chiếu đề bài Project 4, tr. 3–4. Số trang gợi ý trong đề cương là phương án phân bổ của nhóm.

<!-- page -->
## Chương 2. Cơ sở lý thuyết (3–4 trang)
### 2.1 Hệ Cơ sở tri thức
Định nghĩa tri thức, sự kiện, luật dẫn, Cơ sở tri thức và bộ suy diễn. Dựa vào Bài 2, 4, 7a và chương 10 của tài liệu tham khảo [7], giải thích cách tách tri thức miền, dữ kiện người dùng, chiến lược suy diễn và giao diện giải thích.

### 2.2 Biểu diễn và truy xuất
So sánh Hệ luật dẫn với biểu diễn đồ thị theo hai nhu cầu kiểm tra điều kiện và lần theo căn cứ. Giải thích Semantic Matching, Keyword Matching, TF-IDF, Latent Semantic Analysis (LSA), TruncatedSVD và Cosine Similarity. Tách độ tương đồng ngôn ngữ khỏi tính đúng của điều kiện pháp lý.

### 2.3 Chiến lược suy diễn và LLM
Giới thiệu suy diễn tiến, Bao đóng và kiểm tra tính nhất quán. Phân biệt đánh giá tiền đề theo dữ kiện trên tập ứng viên với tính Bao đóng nhiều bước trong TH3. So sánh vai trò sinh câu trả lời của LLM-only với vai trò phân tích truy vấn của Hybrid.

## Chương 3. Thu thập và phân loại tri thức (3–4 trang)
### 3.1 Nguồn và chuẩn hóa theo TH1
Trong bảng nguồn, tách Nghị định 100/2019/NĐ-CP, 123/2021/NĐ-CP và 168/2024/NĐ-CP theo đề bài. Ghi riêng Nghị định 238/2026/NĐ-CP được nhóm bổ sung trong workbook. Với từng trích đoạn, lưu văn bản, điểm, khoản, điều, URL và khoảng áp dụng. Mô tả quy trình trích xuất, chuẩn hóa IF, kiểm tra biên, đối chiếu trích đoạn và quản lý sửa đổi.

### 3.2 Thống kê và giới hạn của corpus
Trong 300 mã, 291 có hình thức chính là phạt tiền, 7 tịch thu phương tiện và 2 cảnh cáo. Có 72 dòng liên quan đến điểm GPLX, 24 có hình thức bổ sung, 22 có biện pháp khắc phục và 23 có trường sửa đổi. Các nhóm sau có thể trùng nhau.

Sáu phiên bản lịch sử chỉ thuộc OT06, GT-7-7-C, OT03 và OT04. Tổng cộng có 306 phiên bản luật. Số luật hiện hành trong snapshot có điều kiện confirm giảm từ 234 xuống 121/300 (40,33%). Tỷ lệ này đo cấu trúc luật. Tần suất hỏi lại phải đo trên truy vấn.

### 3.3 Thu thập bài toán mẫu
Phân loại truy vấn đủ dữ kiện, thiếu dữ kiện, ngoại lệ, hỏi nhiều chủ thể, sai phiên bản và ngoài miền. Lập bảng nguồn, câu đã diễn đạt lại và mục đích sử dụng. Phân biệt 300 trường hợp trong CSTT với 61 + 100 + 50 + 30 = 241 mục đánh giá chính. Không giả định tất cả độc lập hoặc cùng cách chấm.

**Minh chứng** Ảnh một dòng Excel đã chuẩn hóa, trích đoạn tương ứng, biểu đồ cơ cấu chế tài chính. Dùng data/300_loi_giao_thong.xlsx và results/official_excerpts.json.

<!-- page -->
## Chương 4. Thiết kế CSTT và thuật giải (6–8 trang)
### 4.1 Mô hình biểu diễn tri thức theo TH2
Quy ước trình bày K = (C, F, R, G, T), lần lượt gồm khái niệm, dữ kiện có kiểu, tập luật, đồ thị và các khoảng hiệu lực. Phân biệt dữ kiện đầu vào với điều kiện của luật. Biểu diễn mỗi luật bằng mã hành vi, phiên bản, tiền đề, kết luận và căn cứ. Đây là ký hiệu mô tả mô hình của nhóm.

Chuỗi nghiệp vụ Hành vi → Mức phạt → Điều luật → Hình thức bổ sung được hiện thực bằng đồ thị 2.622 nút, 4.286 cạnh. Từ cách diễn đạt, hệ thống tìm hành vi, quy tắc theo phiên bản, các nhánh chế tài, điều khoản và văn bản. Điểm GPLX, hình thức bổ sung và khắc phục có căn cứ riêng.
### 4.2 Bài toán và phương pháp giải theo TH4
| Bài toán | Đầu vào, xử lý và đầu ra |
|---|---|
| Trích xuất dữ kiện | Text Normalization → Fact Extraction → Role Disambiguation. Kiểm tra phạm vi phủ định, độ chắc chắn, đơn vị và dữ kiện thiếu. |
| Truy xuất hành vi | Từ mã, alias và loại xe tìm ứng viên trên đồ thị. Nếu cần, dùng LSA để truy xuất bổ sung và Candidate Ranking. |
| Chọn luật | Lọc phiên bản, kiểm tra AND, OR, điều kiện loại trừ, biên đóng và mở. Tách điều kiện sai khỏi chưa biết. |
| Giải quyết xung đột | Xét ngoại lệ, điều kiện phân biệt và khả năng phối hợp. Nếu thiếu căn cứ phối hợp, giữ lý do và dừng. |
| Giải thích | Trả chế tài, căn cứ và Inference Trace hoặc chỉ rõ dữ kiện cần bổ sung, phiên bản bị thiếu hay lý do từ chối. |

### 4.3 Giả mã và ví dụ xuyên suốt
Cosine Similarity = (u · v)/(‖u‖ × ‖v‖) với hai vector khác 0. LSA dùng TF-IDF và TruncatedSVD tối đa 128 chiều. Bộ tìm kiếm yêu cầu hai token chung và ngưỡng 0,48. Khi thiếu ứng viên phù hợp phương tiện, Engine dùng ngưỡng 0,57, giữ tối đa 4 ứng viên cách điểm cao nhất không quá 0,07 trước khi mở rộng.
Ví dụ OT06 theo dữ liệu nhóm. IF phương tiện là ô tô AND vi phạm hiệu lệnh đèn AND không gây tai nạn, sau khi xét ngoại lệ và phiên bản ngày 10/11/2026, THEN truy xuất khung 18–20 triệu đồng và trừ 4 điểm GPLX. Đối chiếu điểm b khoản 9 và điểm b khoản 16 Điều 6 của NĐ168 trong workbook. Nếu hậu quả chưa rõ thì hỏi lại.

## Chương 5. Kiểm tra tính nhất quán theo TH3 (2–3 trang)
Mô tả phép chiếu sang luật Horn và Bao đóng của tập sự kiện. Trình bày ba thuật toán theo thứ tự tối ưu Hệ luật dẫn (loại dư thừa, rút gọn tiền đề có kiểm tra bảo toàn), phát hiện và thử loại bỏ mâu thuẫn trên bản sao, phát hiện vòng lặp. Bổ sung kiểm tra khoảng chồng lấn, bỏ sót và Temporal Consistency Checking.

Kết quả kiểm tra gồm 527 → 527 luật Horn, 16.144 cặp so sánh và 25 nhóm khoảng. Không ghi nhận lỗi cấu trúc, khoảng hoặc thời gian trong phạm vi đã kiểm tra. Có 12 cặp trùng cách diễn đạt và một cặp có thể cùng khớp. Với GT-6-13 và GT-6-14, nếu cả tai nạn và tái phạm đều đúng, hệ thống trả no_data cho cách phối hợp, giữ căn cứ và không tự cộng tiền.

<!-- page -->
## Chương 6. Cài đặt và minh họa (3–4 trang)
### 6.1 Kiến trúc và luồng hoạt động
Vẽ hai luồng. Luồng xây dựng đọc workbook, biên dịch điều kiện và tạo Knowledge Graph bằng NetworkX. Luồng tra cứu tiếp nhận truy vấn từ Streamlit, phân tích theo chế độ, gọi Inference Engine rồi trình bày kết quả. Đánh dấu ranh giới gửi dữ liệu ra nhà cung cấp. LLM-only chỉ dùng trong Benchmark.

| Thành phần | Mã nguồn và hình cần chèn |
|---|---|
| CSTT và đồ thị | knowledge.py, rules.py. Chèn sơ đồ nút, cạnh và các phiên bản OT06. |
| Xử lý câu hỏi | language_scope.py, participants.py, measures.py, semantic_search.py. Minh họa câu có phủ định và dữ kiện chưa chắc chắn. |
| Suy diễn | engine.py, consistency.py. Chèn lưu đồ lọc ứng viên và nhánh dừng. |
| Phân tích bằng LLM | llm.py, kaggle_demo.py. Minh họa dữ kiện và đoạn trích làm bằng chứng. Ẩn khóa truy cập. |
| Giao diện | app.py, traffic_view.py. Chụp câu hỏi, kết quả, Knowledge Graph và Inference Trace của cùng một tình huống. |

### 6.2 Kịch bản kiểm chứng
- Đủ dữ kiện. Tra OT06, mở căn cứ và đối chiếu từng bước suy diễn. Thử diễn đạt tương đương và ghi nhận cả trường hợp thất bại.
- Thiếu dữ kiện. Bỏ phương tiện và hậu quả, điền từng trường rồi so sánh kết quả. Thử “không gây tai nạn” và “chưa rõ có gây tai nạn hay không”.
- Phiên bản. So sánh hai ngày liền kề có chuyển phiên bản theo kịch bản demo. Với ngày sau mốc dữ liệu, minh họa giới hạn tra cứu.
- Nhiều chủ thể và ngoài miền. Minh họa gợi ý tách người lái với hành khách và câu hỏi chi phí học lái xe.

### 6.3 Phân biệt demo với giao thức đánh giá
Benchmark dùng đầu vào gốc. UI mặc định tham khảo ngày 10/11/2026 khi thiếu ngày và cho phép đổi ngày. Ngày vượt mốc cần chủ động chọn xem tham khảo. Hai hướng dẫn về nhiều chủ thể và chi phí học lái được thêm ở UI sau khi khóa phiên bản. Hiệu quả của chúng chưa được đo trong các bảng điểm.

**Tệp đối chiếu** KICH_BAN_DEMO.md, test_traffic_view.py, results/validation/audit.json. Ghi rõ trường hợp dùng mock khi thử provider. Tránh dùng ảnh có API key, token hoặc thông tin cá nhân.

<!-- page -->
## Chương 7. Thiết kế thực nghiệm và kết quả (6–8 trang)
### 7.1 Dữ liệu và quy trình
Rule-based + Knowledge Base chạy offline. LLM-only trả lời trực tiếp. Hybrid LLM + Knowledge Base dùng LLM trích xuất dữ kiện rồi giao việc chọn chế tài cho Engine. Hai model qua Kaggle Model Proxy là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17.

IT100 v1.1 là tập tổng hợp đã dùng để phân tích lỗi. Nhóm dùng lại 200 dự đoán LLM-only có điều chỉnh định dạng trước đó. Holdout-30 được giữ riêng đến khi khóa thuật toán. Đợt mới có 200 dự đoán Hybrid IT100, 200 RealWorld-50 và 120 Holdout-30. Đợt chính hợp lệ 515/520, sau bổ sung 519/520, với 613 lần gửi tính cả retry. Riêng 30 lượt Rule-based Holdout chạy offline.

### 7.2 Evaluation Metrics
Strict Pass Rate = số câu đạt mọi tiêu chí / tổng số câu. Chấm trạng thái, chế tài, tập căn cứ và URL theo yêu cầu, đồng thời kiểm tra đủ slot cần hỏi. Missing Exact kiểm tra khớp toàn bộ tập slot. Bảng dùng đợt chính, tính lỗi kỹ thuật là trượt. Báo cáo thêm Citation Precision, Recall, F1 và số lần trả lời khi nhãn yêu cầu trạng thái khác.

### 7.3 So sánh ba phương pháp
| Cấu hình | IT100 v1.1 | Holdout-30 |
| --- | --- | --- |
| Rule-based | 35/100 | 7/30 |
| LLM-only Gemini | 11/100 | 7/30 |
| LLM-only GPT | 4/100 | 3/30 |
| Hybrid Gemini | 81/100 | 20/30 |
| Hybrid GPT | 41/100 | 12/30 |

Hybrid Gemini đạt 20/30 (66,67%), gồm 13/22 câu cần trả lời, 3/4 câu cần hỏi lại và 4/4 câu ngoài phạm vi. Trong 10 câu trượt, 9 câu hỏi lại quá mức (5 cần confirm, 2 có nhiều ứng viên, 2 thiếu dữ kiện trích xuất) và H022 thiếu slot. Gemini LLM-only đưa ra 21 câu trả lời nhưng không khớp chính xác tập căn cứ ở cả 21 câu. GPT LLM-only hỏi lại cả 22 câu cần trả lời.

### 7.4 Ablation Study và Regression Testing
Trên IT100 v1.1, Rule-based tăng từ 24 lên 35 câu đạt. Khi tắt Embedding Search, kết quả là 33/100. Chênh lệch quan sát được khi bật lại là 2 điểm phần trăm. Hybrid Gemini tăng 65 → 81 và Hybrid GPT tăng 36 → 41. Nhiều thành phần cùng thay đổi giữa hai phiên bản.

Regression-61 thuộc lần chạy cũ. Rule-based đạt 61/61. Với Gemini 3.1 và 3.5 Flash Lite theo thứ tự, LLM-only đạt 4 và 10 câu, Hybrid đạt 53 và 40 câu. Có 19 lỗi kỹ thuật trong 244 lượt có model. Tập này dùng kiểm tra hồi quy.

### 7.5 Biểu đồ cần sử dụng
Dùng hình 01 cho Strict Pass Rate, hình 02–04 cho hành vi và chỉ số thành phần, hình 07 cho thay đổi trên IT100. Đặt hình 06 của Regression-61 trong phụ lục vì khác model. Mỗi hình cần ghi rõ tập dữ liệu, mẫu số, phiên bản và nguồn từ results/official_v1/evaluation.

<!-- page -->
### 7.6 RealWorld-50 và Error Analysis
50 câu diễn đạt lại từ 50 URL, gồm 33 Retrieval, 10 Boundary và 7 Other. Có 31 nguồn cùng nhà xuất bản. Bảng dùng 249 phiếu AI review sau bổ sung, kể cả 50 phiếu Rule-based. RW09 của Hybrid GPT vẫn lỗi. Intent xét ý và vai trò, Handling xét cách xử lý dữ kiện và ngoại lệ, Grounding xét căn cứ. Mỗi cột loại các trường hợp không áp dụng (N/A).

| Cấu hình | Intent | Handling | Grounding |
| --- | --- | --- | --- |
| Rule-based | 29/47 | 12/50 | N/A |
| LLM-only Gemini | 49/50 | 13/50 | 1/34 |
| LLM-only GPT | 50/50 | 20/50 | 0/4 |
| Hybrid Gemini | 43/47 | 15/50 | N/A |
| Hybrid GPT | 28/45 | 10/49 | N/A |

GPT LLM-only đạt Intent 50/50 nhưng hỏi lại cả 50 câu. Hai cấu hình Hybrid đều đạt Handling 0/10 ở nhóm Boundary. Rule-based có nhật ký Retrieval với Hit Rate 24/33 và Macro Recall 71,21%. Kết quả cho thấy nhận ra ý định vẫn có thể dẫn đến phản hồi thiếu thông tin. Rubric chưa được chuyên gia pháp lý chấm độc lập.

## Chương 8. Kết luận và hướng phát triển (1–2 trang)
Trả lời RQ1 bằng kết quả Holdout-30 và phân rã theo trạng thái, RQ2 bằng Ablation Study, RQ3 bằng lỗi hỏi lại và rubric. Phân tích nguy cơ thiên lệch do tập nhỏ, nguồn tập trung, dữ liệu tổng hợp và tái dùng dự đoán. Ưu tiên bổ sung phiên bản, thẩm định căn cứ, giảm hỏi lại có kiểm soát và đánh giá lại trên tập độc lập mới.

## Tài liệu tham khảo và phụ lục
- [1] Đề tài môn Hệ CSTT 2026, Project 4, tr. 3–4. Đối chiếu yêu cầu và sản phẩm.
- [2] TH1, Thu thập và phân loại tri thức, tr. 5, 7, 21–30.
- [3] TH2, Thiết kế CSTT, tr. 5, 7–8, 17.
- [4] TH3, Kiểm tra tính nhất quán, tr. 5, 7, 9–10, 13.
- [5] TH4, Thiết kế thuật giải, tr. 8, 18. Chương 4 phần 1, tr. 5, 16, 20.
- [6] Slide bài giảng trong tltk, Bài 2 tr. 7–8, Bài 3 tr. 8, Bài 4 tr. 5, Bài 6 tr. 3–7, Bài 7a tr. 4, 19 và Bài 7b tr. 4.
- [7] Hien D. Nguyen và cộng sự (2022). A methodology for designing knowledge-based systems and applications. Chương 10, tr. 11–12 của tệp PDF trong tltk.
- [8] Nguyễn Đình Hiển, Phạm Thi Vương (2023). Phương pháp biểu diễn tri thức và các hệ thống ứng dụng thông minh. Tạp chí Khoa học Trường ĐHSP TP.HCM, 20(1), 135–152. DOI 10.54607/hcmue.js.20.1.3623(2023). Xem tr. PDF 7–10.
- [9] NĐ100/2019, NĐ123/2021, NĐ168/2024 và NĐ238/2026 theo bảng nguồn của nhóm. Đính kèm URL Công báo của từng căn cứ đã dùng từ cột U–X trong workbook.

**Phụ lục A–D** Bảng ánh xạ yêu cầu với minh chứng, từ điển dữ kiện và ví dụ luật, giao thức tái lập cùng bảng điểm chi tiết, kịch bản demo và phân công. Trước khi nộp, kiểm tra mọi con số trên Word, PDF và slide theo cùng nguồn. Chỉ dùng 234 luật cần xác nhận khi nói về Baseline.
