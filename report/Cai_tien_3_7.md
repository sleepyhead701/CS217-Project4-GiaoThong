# Đánh giá cải tiến truy xuất và suy diễn · CS217

**Phạm vi** gồm hệ thống Rule-based chạy offline. Không gọi LLM, không chấm lại Hybrid bằng phản hồi cũ. Baseline lấy từ các checkpoint đã lưu. Tất cả các cấu hình so sánh dùng cùng Ground Truth, bộ chấm và workbook. [Số liệu](../results/improved/comparison.json) · [Cấu hình và SHA-256](../results/improved/manifest.json) · [Kiểm thử](../results/improved/audit.json)

## 1. Kết quả và giới hạn

| Chỉ số | Baseline | Cải tiến, tắt LSA | Cải tiến, bật LSA |
|---|---:|---:|---:|
| IT100 v1.1 · Strict Pass Rate | 24/100 | 28/100 | 30/100 |
| IT100 · câu kết luận đúng đầy đủ | 13/78 | 14/78 | 15/78 |
| IT100 · Unsafe Answers | 1/22 | 0/22 | 0/22 |
| Development | 61/61 | 61/61 | 61/61 |
| Challenge | 12/12 | 12/12 | 12/12 |
| Holdout | 12/12 | 12/12 | 12/12 |
| RealWorld-50 · Hit Rate | 12/33 | 12/33 | 24/33 |
| RealWorld-50 · tìm đủ tập mã | 11/33 | 11/33 | 23/33 |
| RealWorld-50 · Macro Recall | 34,34% | 34,34% | 70,71% |
| RealWorld-50 · số ứng viên trung bình | 2,64 | 2,82 | 3,30 |

**Lịch sử thử nghiệm.** [Lần đầu](../results/improved/first_pass.json) đạt 28/100 với LSA và 27/100 khi tắt LSA. Sáu câu cải thiện và hai câu giảm so với Baseline. IT080 nhầm “dữ liệu có” sau khi bỏ dấu với “liệu có”, dẫn tới xóa ngày sự kiện. IT088 truy xuất nhiều vai trò khi người lái mô tả đã thắt dây. Sau khi sửa hai lỗi, sáu câu tăng điểm và không còn câu nào từ đạt thành trượt so với Baseline. Vì nhóm đã xem lỗi IT100 và điều chỉnh mã, điểm 30/100 là kết quả Regression Testing sau hiệu chỉnh. Không dùng điểm này để tuyên bố khả năng tổng quát hóa trên tập chưa xem. Không đổi nhãn, không dùng nội dung test để fit LSA.

**Điểm nghẽn.** Trong 78 câu cần kết luận trên IT100, số phản hồi no_data giảm từ 50 xuống 11 nhưng clarify tăng từ 14 lên 51. Một câu bị version_gap. Cả 15 câu đã trả chế tài ở bản cuối đều khớp nhãn. Mức bao phủ vẫn thấp. 0/22 Unsafe Answers chỉ tính trả chế tài trên những câu có nhãn yêu cầu chưa kết luận.

RealWorld-50 có 33 câu đo Retrieval, 10 câu boundary và 7 câu other. Hit Rate tính ít nhất một mã trùng. Trên cả 50 câu, bản cuối trả 36 clarify và 14 no_data, không có answer. Chưa có đánh giá thủ công cho phản hồi mới. [Phiếu chấm mới](../results/improved/review_improved/review.csv) tách khỏi Baseline. Không dùng Hit Rate làm Accuracy pháp lý. Bản mới tăng 12 câu truy xuất trúng nhưng cũng trả nhiều ứng viên hơn. Không gộp kết quả LLM-only và Hybrid cũ vào bảng này.

## 2. Các thay đổi thuật toán

- **Semantic Matching.** [semantic_search.py](../semantic_search.py) xây dựng Embedding Search bằng Latent Semantic Analysis (TF-IDF unigram/bigram, TruncatedSVD 128 chiều, random_state 217), chuẩn hóa L2 và tính Cosine Similarity. Ngữ liệu chỉ gồm nhãn, cách diễn đạt và điều kiện của 300 ca. Đây là embedding thống kê nội miền, hạn chế với từ hoàn toàn ngoài từ vựng. Index được lưu trong bộ nhớ. Lần truy xuất đầu cần thời gian khởi tạo.
- **Candidate Ranking.** Ưu tiên mã và alias trên Knowledge Graph. Nếu không có kết quả phù hợp phương tiện, tìm tối đa 12 ứng viên có ít nhất 2 token chung, lọc theo phương tiện, giữ tối đa 4 mã với cosine ≥ 0,57 và cách hạng đầu tối đa 0,07 trước khi mở rộng nhóm. Điểm truy xuất không thay thế các tiền đề IF.
- **Negation Handling và Uncertainty Detection.** [language_scope.py](../language_scope.py) nhận diện phủ định, giả định, mâu thuẫn theo cụm từ. Tách trạng thái False và None. Trường hợp mơ hồ được hỏi lại. Biểu thức chính quy còn giới hạn khi câu dài hoặc chứa nhiều chủ thể.
- **Inference Engine và Conflict Resolution.** [rules.py](../rules.py) và [engine.py](../engine.py) biểu diễn thêm 49 quy tắc bằng dữ kiện có kiểu, xét khoảng giá trị và chỉ loại nhánh có tiền đề sai. Số luật còn ít nhất một confirm:* giảm từ 234/300 (78%) xuống 185/300 (61,67%). Số luật không còn confirm:* tăng từ 66 lên 115. Người dùng vẫn có thể phải cung cấp ngày, loại xe hoặc dữ kiện quyết định khung. Inference Trace ghi căn cứ khớp, điều kiện thiếu, sai hoặc đạt khi đã chọn được nhánh.

## 3. Consistency Checking theo TH3

Đối chiếu slide Bài thực hành 3, trang 7, 9, 10 và ví dụ 1.4 trang 12. [Mã nguồn](../consistency.py) · [Kết quả](../results/improved/consistency.json) · [Kiểm thử thuật toán](../test_consistency.py)

1. Tối ưu tập luật dẫn bằng rút gọn vế phải, phân rã tuyển, kiểm tra luật thừa bằng Bao đóng và rút gọn vế trái.
2. Kiểm tra phủ định của kết luận trong Bao đóng của tiền đề khi bỏ luật đang xét. Chỉ mô phỏng loại bỏ trên bản sao. Với chế tài, kiểm tra thêm cùng tiền đề nhưng khác kết luận theo khoảng hiệu lực.
3. Kiểm tra vòng lặp bằng khả năng suy ra toàn bộ tiền đề từ kết luận khi bỏ luật đang xét.

Đồ thị có 2.440 nút và 4.013 cạnh. 306 phiên bản của 300 trường hợp tạo 527 nhánh Horn sau khi tách phương tiện và điều kiện HOẶC. Không phát hiện luật dư, mâu thuẫn trực tiếp hoặc vòng lặp trên biểu diễn đã kiểm tra. Không thấy lỗi trong 23 nhóm khoảng số (tốc độ không tai nạn, nồng độ cồn và thời gian GPLX quá hạn) hay khoảng hiệu lực nội bộ của từng mã.

**Cần rà soát GT-6-13 và GT-6-14.** Tái phạm lạng lách đồng thời gây tai nạn có thể thỏa cả hai bộ tiền đề. Engine không tự chọn mức phạt. Cần đối chiếu phạm vi hai nhánh trước khi bổ sung ưu tiên. Đây là cảnh báo chồng lấn, chưa đủ căn cứ kết luận hai điều luật mâu thuẫn.

Các luật hiện có phần lớn đi từ dữ kiện tới chế tài cuối. Kiểm tra Bao đóng không phát hiện được mọi tương đương ngôn ngữ tự nhiên trong 185 luật còn xác nhận. Kiểm tra khoảng tập trung vào biên nội bộ của nhóm đã mô hình hóa. Kiểm tra giao nhau giữa các điều kiện khác nhau mới bao phủ hai nhóm lạng lách. Kết quả không phải chứng nhận đầy đủ về pháp lý.

## 4. Tái lập offline

Từ thư mục dự án, sau khi cài requirements.txt, chạy lần lượt

```powershell
python -B compare_offline.py
python -B audit_project.py --tests
```

Lệnh đầu tạo các tệp trong results/improved, gồm [IT100 từng câu và vết suy diễn](../results/improved/IT100.json), [RealWorld-50](../results/improved/rw_improved.json), đồ thị, bảng so sánh và kiểm tra TH3. Phiếu review được tạo lại khi chạy lệnh. Lưu điểm thủ công vào tệp riêng. Có thể chạy riêng python -B consistency.py.

Lần kiểm tra local có 91 kiểm thử đạt, 1 kiểm thử OpenAI thật được bỏ qua. [Bản đóng băng](../data/independent_freeze_v1_1.json) và checkpoint cũ được giữ nguyên. Bốn tệp nguồn gốc đã thay đổi được lưu dạng văn bản tại review_v1/frozen_sources, lấy từ tag baseline-v1-it100-rw50 và kiểm tra SHA-256. Các test Checkpoint & Resume dùng bản sao cô lập. Runner Kaggle của Baseline vẫn từ chối chạy với nguồn đã thay đổi nhằm tránh trộn kết quả.

**Ưu tiên tiếp theo** là phân tích các trường còn thiếu trong 51 câu clarify của IT100, kiểm tra thủ công các câu hỏi lại có thật sự cần thiết trên RealWorld-50 và đối chiếu hai nhánh lạng lách. Khi cần một phép đo độc lập mới, đóng băng phiên bản và dùng tập chưa tham gia sửa lỗi.
