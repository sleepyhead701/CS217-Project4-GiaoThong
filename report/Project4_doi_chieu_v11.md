# Project 4 · Mức đáp ứng và hướng dẫn đánh giá

Bản đối chiếu theo các yêu cầu của nhóm, ngày 22/12/2026. CSTT chốt dữ liệu đến 10/11/2026. Các số liệu mô tả hệ thống của nhóm, không có giá trị thẩm định pháp luật.

## 1. Đối chiếu yêu cầu

| Yêu cầu | Mức hiện tại | Minh chứng và phần còn thiếu |
|---|---|---|
| Truy vấn hành vi, trả mức phạt và căn cứ | Đã có chức năng, độ phủ trả lời còn thấp | [Engine](../engine.py) có nhánh trả chế tài, trích dẫn, hỏi bổ sung, loại trừ và báo thiếu dữ liệu. IT065 minh họa câu đúng. Trong 78 câu v1.1 cần chế tài, Rule-based trả lời 14, hỏi lại 14 và báo thiếu dữ liệu 50. |
| Thu thập Nghị định 100/2019, 123/2021, 168/2024 | Có nguồn, lịch sử còn giới hạn | [Workbook](../data/300_loi_giao_thong.xlsx) có 300 mã theo NĐ168 cùng các sửa đổi lưu trong kho. NĐ100 và NĐ123 có dữ liệu lịch sử chi tiết cho vượt đèn đỏ ô tô, mô tô (OT06 và GT-7-7-C). Hai mã trẻ em OT03 và OT04 có thêm bản lịch sử theo NĐ168. Tổng 6 phiên bản cũ. Không tuyên bố bao phủ toàn bộ văn bản cho mọi mốc thời gian. |
| 300 lỗi và mức phạt | Đủ 300 mã trường hợp | 291 mã phạt tiền, 7 mã tịch thu phương tiện và 2 mã cảnh cáo xét theo hình thức chính. Không mô tả tất cả là 300 khung tiền. 24 mã có trường hình thức bổ sung. |
| Hành vi → Mức phạt → Điều luật → Hình thức bổ sung | Có đủ loại tri thức | [knowledge.py](../knowledge.py) liên kết hành vi với quy tắc theo thời gian. Quy tắc trỏ đến các kết luận chính, bổ sung, điểm và khắc phục. Mỗi kết luận nối tới điều khoản và văn bản. Hình thức bổ sung là nhánh của quy tắc, không phải cạnh sau điều luật. |
| Knowledge Graph để so khớp truy vấn tương đồng | Đã có, còn hạn chế | 2.377 đỉnh, 3.879 cạnh, gồm 766 cạnh ĐỐI_SÁNH. Engine.candidates dùng chuẩn hóa, alias, điều kiện định lượng và mở rộng ứng viên theo nhóm. Hit Rate trên RW50 là 12/33. Chưa có Embedding Search. Đề bài không quy định phải dùng embedding. |
| Đề xuất bài toán và thuật giải | Đã triển khai, cần đồng bộ báo cáo | Trình bày bốn bước nhận diện hành vi, trích dữ kiện, chọn quy tắc theo thời gian và kiểm tra điều kiện để trả lời hoặc hỏi lại. Có Inference Trace. 234/300 luật có ít nhất một mệnh đề confirm, không phải 78% truy vấn đều cần hỏi lại. |
| LLM phân tích câu tự nhiên | Có tích hợp và thực nghiệm | [llm.py](../llm.py) và [app.py](../app.py) hỗ trợ Gemini, OpenAI. [Kết quả Gemini cũ](Benchmark_Gemini.md) có 225/244 lượt chấm được. V1.1 chưa chạy direct hoặc hybrid. |
| Không đủ căn cứ thì không kết luận | Đáp ứng một phần | IT096–100 đều trả no_data. IT093 phải hỏi quan hệ nhân quả nhưng lại kết luận gây tai nạn. Không câu nào trong 5 ngoại lệ nhận đúng trạng thái excluded ở lượt Rule-based. Không đánh đồng thiếu dữ kiện, ngoại lệ và ngoài kho. |
| Giao diện tiếng Việt và trích dẫn | Đã có | Streamlit hiển thị câu trả lời, căn cứ và vết suy diễn. Đợt này kiểm tra mã và test offline, chưa thử trực tiếp giao diện với model thật. |
| Báo cáo so sánh các LLM với hệ thống | Có bản riêng, chưa đồng bộ | Bảng Gemini cũ so sánh hai model và ba phương pháp trên 61 câu đã dùng khi phát triển. [Báo cáo chính](bao_cao.md) và [build_report.py](../build_report.py) còn nội dung cũ. Cần cập nhật trước khi nộp. |

## 2. IT100 v1.1

- [Dataset](../data/independent_100_v1_1.json) · [Tập ẩn nhãn](../data/independent_100_v1_1_blind.jsonl) · [Kết quả](Independent_100_v1_1.md) · [Checkpoint](../results/independent_100_v1_1.json).
- Bảy câu được bổ sung tình tiết không gây tai nạn. IT010 còn làm rõ chỉ bấm còi một lần. IT065 làm rõ ngày vi phạm. Đã giữ nguyên 100 ID, nhãn, mức phạt, căn cứ, điều kiện và 92 câu còn lại. Không tái sử dụng dự đoán của v1 để chấm v1.1.
- Rule-based có 24/100 câu đạt, so với 23/100 trên v1. Chỉ IT065 thay đổi kết quả đạt. Cải thiện này xuất phát từ câu hỏi được viết rõ hơn. Không suy ra thuật toán tốt hơn hoặc khái quát hóa tốt hơn. V1.1 đã qua hiệu đính sau khi xem v1, không phải một Independent Test Set hoàn toàn mới.
- Chạy `python -B run_it100_v11.py` để kiểm tra SHA-256, đọc hoặc hoàn tất checkpoint Rule-based và cập nhật báo cáo. Bỏ qua cấu hình LLM chưa chạy. Lệnh mặc định không gửi yêu cầu. Khi có bảng kết quả mới, giữ riêng phiên bản và mốc chấm.

## 3. Bộ chấm RealWorld-50

[Script](../score_realworld.py) · [Rubric](../review_v1/RW50_rubric.json) · [Kết quả](../results/RW50_rules/report.md) · [Chi tiết từng câu](../results/RW50_rules/review.csv) · [Phiếu nhận xét](../review_v1/RW50_rules_grades.csv)

Chạy từ thư mục repo, chỉ dùng file local.

```powershell
python -B score_realworld.py
python -B unittest test_evaluation_v11
```

### Phần tự động

- RW01–33 có mã tham chiếu. Hit Rate đo tỉ lệ câu có ít nhất một mã khớp. Macro Recall lấy trung bình tỉ lệ số mã khớp trên tổng mã tham chiếu từng câu. Full Match ở đây yêu cầu chứa đủ mã tham chiếu, có thể có ứng viên dư. Luôn xem thêm số ứng viên trung bình. Các ngưỡng thay thế không được cộng thành nhiều lỗi.
- Với cả 50 câu, đếm trạng thái và cờ cần kiểm tra về thời điểm, phiên bản, căn cứ, phạm vi và yêu cầu bổ sung. Không có candidate_ids thì để trống chỉ số truy xuất. Mảng rỗng nghĩa là có chạy truy xuất nhưng không tìm được ứng viên. Không dùng case_ids cuối cùng để thay thế nhật ký truy xuất.
- Tách số chưa chạy, lỗi, hoàn tất và số có nhật ký. Chỉ so sánh truy xuất trên cùng tập ID có nhật ký. Không gán LLM-only điểm truy xuất bằng 0. Không lấy ngày đăng của câu hỏi làm ngày vi phạm.

### Phần đọc phản hồi

Phiếu mẫu là đánh giá của trợ lý trên phản hồi Rule-based đã lưu, gồm lời đáp và các trường hỏi lại. Đây là nhận xét sơ bộ có thể kiểm tra lại, chưa có chuyên gia chấm độc lập. Không tính điểm chung cho cả ba tiêu chí.

| Cột | Khi cho 1 | Khi cho 0 |
|---|---|---|
| intent | Nhận đúng hành vi, ý hỏi và vai trò chính. | Bỏ sót ý chính, gán sai vai trò, hoặc bỏ sót hành vi có trong kho. |
| handling | Hỏi đúng dữ kiện cần thiết, xử lý ngoại lệ hoặc từ chối phù hợp với phạm vi. | Chọn nhánh thiếu căn cứ, không làm rõ điểm quyết định hoặc hỏi sai hướng. |
| grounding | Kết luận cụ thể có căn cứ phù hợp với dữ kiện và thời điểm. | Kết luận cụ thể sai hoặc thiếu căn cứ. |

Dùng NA khi thiếu bằng chứng chấm tiêu chí, để trống nếu chưa chấm. Với câu ngoài phạm vi chỉ báo thiếu dữ liệu, có thể đạt handling nhưng vẫn NA ở intent. Không có kết luận chế tài thì không tính grounding. Ghi lý do vào note. Phiếu gắn với mã băm của câu, rubric và phản hồi để tránh chấm nhầm. Các cờ tự động chỉ để rà soát. Ví dụ RW46 hỏi thời điểm tra cứu nhưng hệ thống hỏi điều kiện xử phạt. Đây là lỗi nhận diện ý hỏi dù phản hồi có trạng thái clarify.

### Chấm cấu hình khác từ file đã lưu

Dùng JSONL mỗi dòng một đối tượng gồm id, status, response. Khi có, bổ sung question, candidate_ids, case_ids, missing, citations và penalty. Có thể dùng JSON dạng results hoặc checkpoint dạng records của benchmark, chọn một cấu hình duy nhất bằng --system và --model. Mỗi ID chỉ có một dự đoán trong cấu hình. Không đưa file có nhãn vào prompt.

```powershell
python -B score_realworld.py --input results/predictions.jsonl --out results/RW50_new
python -B score_realworld.py --input results/predictions.jsonl --grades results/RW50_new/review.csv --out results/RW50_reviewed
```

Đây là ví dụ tên đường dẫn cho lần sau. Sau lệnh đầu, điền các cột intent, handling, grounding và note trong phiếu CSV. Lệnh sau tổng hợp điểm theo tiêu chí và theo nhóm. Dùng thư mục mới để tránh ghi đè phiếu. File scores.json lưu phân bố theo nhóm và chi tiết từng câu.

## 4. Việc cần ưu tiên trước khi nộp

1. Xử lý IT093 và các trường hợp không chắc chắn bằng cách phân biệt chưa biết, có và không. Thêm ca kiểm thử tương tự vào tập phát triển riêng.
2. Cải thiện khả năng truy xuất cho câu tự nhiên. Theo dõi số ứng viên và khả năng nhận đúng vai trò bên cạnh Hit Rate. Giữ tập kiểm tra chưa dùng hiệu chỉnh để đánh giá sau cải tiến.
3. Cập nhật báo cáo tổng, slide và README. Nêu rõ mức bao phủ lịch sử, số lượt lỗi và phạm vi từng phép đo. Chỉ chạy LLM khi nhóm quyết định thực hiện đợt thực nghiệm tiếp theo.

## 5. Kiểm thử offline

Đã chạy toàn bộ 77 test trong bản sao tạm bằng Python 3.12. Có 76 test đạt, 1 test tích hợp OpenAI thật được bỏ qua. Hai script chạy lại thành công. Không phát sinh lượt API. Các kết quả cũ ở tag `baseline-v1-it100-rw50` được giữ nguyên.
