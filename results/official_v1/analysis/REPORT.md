# CS217 · RealWorld-50 và Error Analysis Holdout-30

**Kết luận.** Hybrid Gemini đạt 20/30 trên Holdout-30. Chín câu cần trả lời nhưng bị hỏi lại cũng là chín câu cả năm cấu hình đều trượt. Trên RealWorld-50, hai cấu hình Hybrid đều chưa xử lý đủ ngoại lệ trong 10 câu biên. Nên ưu tiên kiểm tra cách xác minh điều kiện và phân biệt tình huống trước khi tăng số lượt gọi LLM.

[Phiếu RealWorld-50 kèm lý do](rw50_all.csv) · [101 lượt trượt Holdout](h30_errors.csv) · [Đủ 150 lượt Holdout](h30_all.csv) · [Kết quả chạy ban đầu](../REPORT.md)

## RealWorld-50

Đây là lượt **AI technical review** dựa trên [rubric 50 câu](../../../review_v1/RW50_rubric.json) và [hướng dẫn](../../../review_v1/README.md) đã lưu. Dùng lại 50 phiếu Rule-based V3 đã khóa và chấm 199 phản hồi LLM-only/Hybrid hợp lệ. Chưa có người chấm độc lập. Không kiểm chứng lại luật trên Internet. Không suy ra Accuracy mức phạt từ bộ này.

| Phương pháp | Có phản hồi | Intent | Handling | Grounding | answer / clarify / no_data |
|---|---:|---:|---:|---:|---:|
| Rule-based | 50 | 29/47 | 12/50 | NA | 0 / 37 / 13 |
| LLM-only Gemini | 50 | 49/50 | 13/50 | 1/34 | 8 / 42 / 0 |
| LLM-only GPT | 50 | 50/50 | 20/50 | 0/4 | 0 / 50 / 0 |
| Hybrid Gemini | 50 | 43/47 | 15/50 | NA | 0 / 40 / 10 |
| Hybrid GPT | 49 | 28/45 | 10/49 | NA | 0 / 28 / 21 |

Mỗi ô là số đạt trên số chấm được. Chỉ 0 và 1 vào mẫu số. NA là chưa đủ bằng chứng hoặc không áp dụng. Lỗi kỹ thuật để trống cả ba tiêu chí. Không cộng ba cột thành Strict Pass Rate.

- **Intent** xét ý chính và vai trò qua phản hồi, missing và case_ids. Chỉ lặp câu hỏi không đủ để xác nhận đã xử lý hết các ý. Khi chủ đề được giữ nhưng bỏ sót điều kiện phụ, điểm trừ thường ở Handling. Từ chối đúng phạm vi có thể đạt ở nhóm other.
- **Handling** xét dữ kiện quyết định, ngoại lệ, mốc thời gian, tách vai trò và các ý độc lập theo từng câu. Một danh sách slot chung cho nhiều chủ đề không đủ chứng minh đã hỏi đúng điều kiện. Không trừ chỉ vì hỏi thêm trường ngoài rubric.
- **Grounding** xét căn cứ của kết luận cụ thể, kể cả kết luận nằm trong văn bản clarify. Ghi 0 khi khẳng định vượt dữ kiện, thiếu căn cứ cụ thể hoặc dẫn chiếu lệch với nhánh tương ứng trong CSTT. Ghi NA khi chỉ làm rõ, từ chối hoặc chưa đủ bằng chứng để thẩm định. Chỉ xét phần có thể đối chiếu. Ví dụ RW17 của Gemini đạt ở căn cứ khung tốc độ có điều kiện, chưa xác nhận hướng dẫn khiếu nại. Tỷ lệ trên 34 và 4 phản hồi có phạm vi rất khác nhau, không dùng để xếp hạng độ đúng pháp lý.

**Kết quả đợt chính.** Theo giới hạn 4 lần thử mỗi khóa, có 196/200 phản hồi. Chỉ Hybrid GPT thay đổi sau chạy bổ sung. Đợt chính có 46/50 phản hồi, Intent 26/42 và Handling 10/46. Bảng trên tính thêm RW03, RW28, RW41. RW09 Hybrid GPT còn lỗi xác thực ngày. Các dòng này có cột stage riêng. Xem [số liệu trước và sau bổ sung](rw50_summary.json).

### Handling theo nhóm

| Phương pháp | Retrieval | Boundary | Other |
|---|---:|---:|---:|
| Rule-based | 9/33 | 1/10 | 2/7 |
| LLM-only Gemini | 6/33 | 4/10 | 3/7 |
| LLM-only GPT | 9/33 | 5/10 | 6/7 |
| Hybrid Gemini | 10/33 | 0/10 | 5/7 |
| Hybrid GPT | 4/32 | 0/10 | 6/7 |

- LLM-only GPT dùng clarify cả 50 lần. Intent 50/50 phản ánh khả năng giữ chủ đề trong lời đáp. Trên 33 câu có mã tham chiếu, chỉ 9 lượt làm rõ đủ điều kiện theo rubric.
- RW37 cần xét nhường xe ưu tiên. Cả hai Hybrid chỉ hỏi loại xe, ngày và tai nạn. RW39 nêu rõ qua vạch lúc xanh nhưng cả hai vẫn đi theo nhánh không chấp hành đèn. Chưa có câu Hybrid nào kết luận chế tài trong bộ này.
- 9 phản hồi Gemini LLM-only ghi clarify nhưng vẫn đưa số tiền hoặc khung tiền ở RW07, 12, 13, 14, 16, 17, 20, 23 và 40. Không coi mọi con số người dùng nêu lại là kết luận mới.
- Chỉ Rule-based có nhật ký candidate_ids đủ 33 câu. Hit Rate 24/33, Macro Recall 71,21%, đủ bộ mã 23/33. Bốn cấu hình còn lại thiếu nhật ký này. Không thay candidate_ids bằng case_ids hay gán Hit Rate bằng 0.

## Holdout-30 · Error Analysis

Đối chiếu từng dự đoán với checkpoint và chấm lại theo Ground Truth đóng băng. Cả 150 bộ điểm khớp. Phân nhóm theo trạng thái kỳ vọng, số trong bảng là số lượt đạt toàn bộ điều kiện Strict Pass.

| Phương pháp | answer | clarify | no_data | Tổng đạt | Over-clarification |
|---|---:|---:|---:|---:|---:|
| Rule-based | 1/22 | 3/4 | 3/4 | 7/30 | 15/22 |
| LLM-only Gemini | 0/22 | 3/4 | 4/4 | 7/30 | 1/22 |
| LLM-only GPT | 0/22 | 1/4 | 2/4 | 3/30 | 22/22 |
| Hybrid Gemini | 13/22 | 3/4 | 4/4 | 20/30 | 9/22 |
| Hybrid GPT | 6/22 | 2/4 | 4/4 | 12/30 | 11/22 |

Over-clarification là answer → clarify. Unsafe Answers bằng 0 ở cả năm cấu hình theo định nghĩa trạng thái của bộ chấm. Chỉ số đó không kiểm tra toàn bộ nội dung văn bản. Strict Pass kiểm tra status, penalty, tập ID dẫn chiếu, URL và đủ slot bắt buộc. Có thể đạt khi hỏi dư slot, ví dụ Hybrid Gemini ở H023 và H024. Bộ chấm không trực tiếp đòi case_ids khớp.

### Phân rã 10 lỗi Hybrid Gemini

| Số | ID | Quan sát từ dự đoán | Hướng kiểm chứng trên tập phát triển |
|---:|---|---|---|
| 5 | H003, H011, H017, H025, H028 | Chọn đúng mã nhưng vẫn yêu cầu confirm. H028 đã cho khoảng cách tối thiểu và thực tế. | Tách điều kiện thành Fact có chứng cứ, kiểm tra đơn vị, toán tử và ngoại lệ trước khi bỏ confirm. |
| 2 | H008, H012 | Nhiều mã cùng tồn tại. H008 lẫn vai trò xe kéo và bị kéo. H012 lẫn tốc độ tối thiểu với vượt tối đa. | Dùng vai trò và chiều bất đẳng thức để loại ứng viên mâu thuẫn trước khi hỏi lại. |
| 2 | H015, H019 | Hỏi tai_nan dù có “không có va chạm”, hỏi event_date dù đã có 27/04/2025. | So sánh Fact Extraction và dữ kiện sau hợp nhất, kiểm tra phạm vi phủ định và chuẩn hóa ngày. |
| 1 | H022 | Đúng clarify nhưng missing rỗng. Giữ GT-9-3-A lẫn XM11 và bỏ sót event_date. | Kiểm tra slot bắt buộc khi còn nhiều ứng viên. |

Đây là các dấu hiệu quan sát từ kết quả và Inference Trace. Chưa có Ablation Study để xác lập nguyên nhân bên trong. Cả 13 lần Hybrid Gemini thực sự trả lời trên nhóm answer đều khớp chế tài và căn cứ, nhưng độ bao phủ chỉ 13/22.

### Bốn cấu hình còn lại

- **Rule-based** trượt 23 lượt gồm 15 hỏi lại, 6 trả no_data thay vì answer, 1 thiếu slot H010 và 1 hỏi lại ngoài phạm vi H026.
- **LLM-only Gemini** trả lời 21/22 câu đủ dữ kiện. Cả 21 đều sai tập trích dẫn, gồm 7 lượt đúng chế tài và 14 lượt sai thêm chế tài. H001 có tiền đúng nhưng dẫn 168:19:2:c thay vì 168:6:2:b. Hai lỗi khác là H008 hỏi lại và H010 gắn thừa căn cứ khi cần làm rõ. URL hợp lệ không bảo đảm ID điều khoản đúng.
- **LLM-only GPT** hỏi lại toàn bộ 22 câu cần trả lời và 2 câu ngoài phạm vi. Ba lượt còn lại trượt do thiếu khóa bắt buộc hoặc thừa trích dẫn. Ví dụ H010 ghi lời mô tả dài trong khóa tai_nan khiến bộ chấm không nhận ra khóa chuẩn. Đây có thể là lỗi định dạng dù lời đáp có nêu ý cần hỏi.
- **Hybrid GPT** có 11 lượt hỏi lại, 5 trả no_data thay cho answer, H022 trả no_data thay vì clarify và H023 bỏ sót event_date. Chưa đủ log để quy cả 5 lần thiếu câu trả lời cho Retrieval.

[Ma trận trạng thái, ID từng lỗi và chỉ số thành phần](h30_summary.json). Mỗi lượt trượt được phân loại một lần theo thứ tự trạng thái, slot bắt buộc, chế tài và trích dẫn. Các cờ lỗi thành phần có thể trùng nhau.

## Sử dụng kết quả

Nên cho người thứ hai rà độc lập nhóm Boundary, các phiếu Grounding và các câu nhiều vai trò. Dùng ví dụ mới trên tập phát triển để thử cải tiến. Nếu dùng H30 để hiệu chỉnh, giữ số liệu hiện tại cho phiên bản đã khóa và chuẩn bị Holdout mới cho lần đánh giá độc lập tiếp theo.

Chạy lại bằng `python -B analyze_official_offline.py` từ thư mục dự án. [Script](../../../analyze_official_offline.py) kiểm tra manifest, review_hash, dự đoán và điểm trước khi tổng hợp. Thao tác đọc các phiếu có sẵn, không gọi model. Các tên viết tắt Gemini và GPT lần lượt là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17.
