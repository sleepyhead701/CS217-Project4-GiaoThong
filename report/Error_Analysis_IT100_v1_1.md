# Error Analysis · IT100 v1.1

[Benchmark gốc](Kaggle_IT100_v1_1.md) · [Chi tiết 400 lượt](../results/kaggle_it100_v11_errors.csv) · [Ground Truth](../data/independent_100_v1_1.json) · [Script offline](../analyze_it100_errors.py)

## Kết quả

Mỗi cấu hình có 100 câu, gồm 78 câu cần kết luận (76 phạt tiền, 2 cảnh cáo) và 22 câu cần xử lý theo trạng thái khác. Pass Rate yêu cầu đồng thời đúng status, penalty, tập mã căn cứ, URL hợp lệ và đủ trường cần hỏi. Bộ chấm so sánh dữ liệu có cấu trúc. Nội dung tự do trong answer chưa được thẩm định độc lập.

| Cấu hình | Pass Rate | Đạt trong 78 câu cần kết luận | Đạt trong 22 câu còn lại | Đúng khung tiền /76 | Unsafe Answers /22 |
|---|---:|---:|---:|---:|---:|
| Gemini 3 Flash Preview · LLM-only | 11% | 3 | 8 | 35 | 1 |
| GPT-5.4 Nano · LLM-only | 4% | 0 | 4 | 0 | 0 |
| Gemini 3 Flash Preview · Hybrid | 65% | 44 | 21 | 44 | 0 |
| GPT-5.4 Nano · Hybrid | 36% | 20 | 16 | 20 | 0 |

### Phân rã lỗi

Mỗi câu được tính một lần theo tiêu chí đầu tiên không đạt, từ trái sang phải. Đây là thứ tự phân loại để tránh đếm trùng. Cột all_failures trong CSV giữ mọi tiêu chí sai.

| Cấu hình | status | penalty | citation | URL | missing | Đạt |
|---|---:|---:|---:|---:|---:|---:|
| Gemini LLM-only | 8 | 64 | 16 | 0 | 1 | 11 |
| GPT LLM-only | 90 | 0 | 4 | 0 | 2 | 4 |
| Gemini Hybrid | 35 | 0 | 0 | 0 | 0 | 65 |
| GPT Hybrid | 64 | 0 | 0 | 0 | 0 | 36 |

Ví dụ, GPT LLM-only không có lỗi penalty ở bước thứ hai vì cả 78 câu cần kết luận đã sai ngay bước status. Có 4 câu trong nhóm này còn sai URL.

## Gemini LLM-only

- Khớp status ở 92/100 câu. Trong 78 câu cần kết luận, 1 câu hỏi lại (IT053), 64 câu đưa sai chế tài, 10 câu đúng chế tài nhưng sai căn cứ và 3 câu đạt (IT061, IT062, IT073).
- Trong 77 câu đã đưa chế tài đúng trạng thái, 42 câu sai khoảng tiền, 39 câu sai điểm GPLX và 21 câu sai thời hạn tước GPLX. Các nhóm có chồng lấn. Có 22 câu chỉ sai điểm và/hoặc thời hạn tước GPLX trong phần chế tài.
- So khớp tập căn cứ theo từng cấp trên 78 câu cần kết luận cho kết quả 74 đúng văn bản, 45 đúng đến Điều, 6 đúng đến Khoản, 3 đúng đến Điểm. Tính cả 5 câu khác cần căn cứ thì khớp đầy đủ 3/83. IT001 đúng 800.000–1.000.000 đồng nhưng trả 168:7:3:q thay cho 168:6:3:l. IT002 thêm 2 điểm và căn cứ 168:6:12:b so với nhãn.
- IT087 đã phủ định hành vi không đội mũ nhưng vẫn nhận mức phạt. IT095 trả trường speed thay vì vuot_toc_do, dẫn tới mất điểm do tên trường. IT093 và IT094 hỏi đúng trường nhưng kèm căn cứ thừa.

## GPT-5.4 Nano LLM-only

- 95 clarify, 5 no_data, 0 answer. Cả 78 câu cần kết luận đều bị hỏi lại. Cả 4 câu đạt thuộc nhóm no_data. Không có câu trả chế tài nên chưa thể đo độ chính xác của chế tài khi model thực sự trả lời.
- Trong 78 câu này, chuỗi con_khi xuất hiện trong missing ở 76 câu, tai_nan ở 75 và event_date ở 63. Đây là thống kê chuỗi, không khẳng định mọi lần xuất hiện đều là câu hỏi về nồng độ cồn. IT001 đã nêu ngày và vai trò tài xế nhưng model vẫn yêu cầu thêm thông tin, đồng thời diễn giải sai người hỏi.
- Cả 5 câu thực sự cần clarify đều đúng status nhưng đều trượt. IT091 có căn cứ thừa. IT092–IT095 thiếu mã trường khớp chính xác, có trường kèm diễn giải dài hoặc dùng tên khác. Cần đọc nội dung trước khi kết luận model không hiểu câu hỏi.

## Giải thích và giới hạn

Trong [benchmark.py](../benchmark.py), DIRECT_PROMPT yêu cầu đủ tình tiết quyết định khung và liệt kê các trường có thể thiếu. DIRECT_SCHEMA cho phép missing là chuỗi tùy ý. GPT có thể coi danh sách gợi ý là các điều kiện bắt buộc. LLM-only nhận tiêu đề và URL nguồn, không nhận nội dung điều khoản qua Retrieval. Điều này có thể góp phần gây sai căn cứ ở Gemini. Các giả thuyết cần Ablation Study để xác nhận.

Chỉ bỏ yêu cầu khớp tập mã căn cứ và giữ các tiêu chí khác, kể cả URL, cho kết quả giả định 27/100 ở Gemini và 6/100 ở GPT. Vì vậy riêng Exact Match căn cứ không giải thích hết khoảng cách. Không thay đổi điểm chính thức.

Kết quả đối chiếu theo Ground Truth v1.1, chưa xác minh lại văn bản pháp luật. Đã kiểm tra 400 khóa duy nhất và đối chiếu các trường chấm với checkpoint, dùng lại cờ URL của bộ chấm. Có [ba phiên bản adapter](Kaggle_prompt_versions.json) khi xử lý lỗi định dạng. Trong LLM-only, 87 câu Gemini và 98 câu GPT dùng cùng phiên bản 876e7c. Không thể tách riêng ảnh hưởng của model và cấu hình từ lần chạy này.

## Ưu tiên cải thiện

1. **GPT · giảm Over-clarification.** Trong prompt chung, yêu cầu xác định hành vi và dữ kiện đã có trước. Chỉ hỏi nếu trường còn thiếu làm thay đổi kết luận. Chỉ hỏi nồng độ cồn khi có dấu hiệu liên quan. Không tự gán giá trị cho tình tiết chưa rõ. Dùng enum đầy đủ cho missing, đưa diễn giải vào answer. Chỉ thêm căn cứ khi phù hợp trạng thái và Ground Truth đã quy định.
2. **Gemini · kiểm tra chế tài và căn cứ.** Yêu cầu kiểm tra riêng mức tiền, điểm và tước GPLX, sau đó đối chiếu từng căn cứ với kết luận. Thêm bước kiểm tra phủ định và vai trò người vi phạm. Nếu cung cấp điều khoản bằng Retrieval, báo cáo ở nhánh RAG hoặc Hybrid riêng để giữ định nghĩa LLM-only.
3. **Hybrid · xử lý trường hợp bỏ sót.** Trong 78 câu cần kết luận, Gemini hỏi lại 30 và trả no_data 4, GPT tương ứng 38 và 20. Rà soát Inference Trace để tách lỗi trích xuất facts, Candidate Retrieval và điều kiện suy diễn trước khi sửa luật.
4. **Thiết kế thực nghiệm.** Giữ Baseline và Strict Pass Rate. Báo cáo thêm Answer Coverage, độ chính xác khung tiền, điểm GPLX, Citation Exact Match và Unsafe Answers. Thử từng thay đổi trên tập phát triển riêng, cố định prompt và adapter giữa hai model. Dùng RealWorld-50 làm đánh giá cuối nếu chưa dùng để hiệu chỉnh. Không tối ưu trực tiếp trên IT100 sau khi đã xem lỗi.

Chạy lại phân tích từ thư mục dự án bằng `python -B analyze_it100_errors.py`. Script dùng thư viện chuẩn, chỉ đọc dữ liệu local và ghi lại CSV phân tích. Trong CSV, citation_depth từ 0 đến 4 là cấp sâu nhất có tập mã khớp đầy đủ, bỏ trống khi Ground Truth không yêu cầu căn cứ.

