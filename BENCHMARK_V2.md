# CS217-Official-v2 · Giao thức đánh giá Hybrid

**Bản thuật toán** dùng Engine và xử lý hội thoại tốc độ từ commit `2294b72`, mốc tri thức 10/11/2026. [Manifest](release/official_v2.json) cố định 50 tệp, phiên bản thư viện, model và số lượng câu. SHA-256 của manifest là `836127280ae68066184896e721f197a55e349c6a84936b4e7e64b95a5be2a612`. Không sửa manifest v1.

## Thiết kế

| Tập | Số câu | Hybrid Gemini | Hybrid GPT | Cách chấm |
|---|---:|---:|---:|---|
| IT100 v1.1 | 100 | 100 | 100 | Strict Pass, tập đã sử dụng để cải tiến |
| Holdout-30 | 30 | 30 | 30 | Strict Pass, đánh giá lại sau khi đã mở nhãn v1 |
| RealWorld-50 | 50 | 50 | 50 | Intent, Handling, Grounding theo rubric |
| Tổng | 180 | 180 | 180 | 360 dự đoán mới, thống kê retry riêng |

- Hai model là `google/gemini-3-flash-preview` và `openai/gpt-5.4-nano-2026-03-17`. Chỉ gửi câu hỏi từ các tệp blind cùng mô tả phục vụ phân tích. Không gửi đáp án chấm điểm cho model.
- Giữ adapter, schema, chuẩn hóa và bộ chấm v1. Rule-based được chạy lại offline trên IT100 và Holdout-30. Đối chứng LLM-only trên hai tập này dùng lại phản hồi v1 và chấm lại cùng nhãn. Không coi đây là một đợt LLM-only mới.
- Báo cáo đợt chính trong tối đa 4 lần thử mỗi khóa câu hỏi × model. Lỗi kỹ thuật tính trượt trong Strict Pass. Nếu cần, có tối đa hai đợt bổ sung cùng giới hạn, khởi tạo lại phản hồi lỗi định dạng tại đầu mỗi đợt. Chỉ thực hiện lại đầu ra chưa hợp lệ. Không dùng điểm số để chọn phản hồi.
- Mỗi lượt có checkpoint trước và sau khi gửi. Tối đa 8 yêu cầu đồng thời, kiểm tra quota sau tối đa 6 lần gửi, dự phòng cả các yêu cầu đang chờ. Giữ tối thiểu 2 đơn vị quota ngày và tháng theo kiểm tra trước khi gửi. Dừng khi mất quyền truy cập, không đọc được số dư, có lỗi vận chuyển hoặc chạm giới hạn tổng 540 lần gửi. Không chuyển sang nhà cung cấp khác.
- RealWorld-50 dùng lại phiếu AI review của cùng model khi ID và `review_hash` trùng hoàn toàn, gồm phản hồi, rubric và cờ kiểm tra. Các phiếu khác phải được đánh giá riêng. N/A bị loại khỏi mẫu số. Kết quả chưa được thẩm định pháp lý độc lập.

## Kiểm tra tại máy

Cần Python 3.12 và các thư viện của `requirements-kaggle.txt` đúng phiên bản trong manifest. Chạy ở thư mục dự án với checkpoint đã lưu trong `results/official_v2`.

~~~powershell
python -B -m unittest test_v2
python -B official_v2.py
python -B score_v2.py
~~~

Hai lệnh đầu chỉ kiểm tra offline. Lệnh cuối dùng các checkpoint đã hoàn thành để tạo lại bảng điểm, bảng lượt gửi và phiếu RealWorld-50. Nếu thiếu checkpoint thì lệnh dừng. Phiếu bổ sung dùng `votes_Gemini.csv` hoặc `votes_GPT.csv` trong thư mục kết quả, gồm id, review_hash, intent, handling, grounding và note. Không ghi đè phiếu trùng với v1.

Chỉ khi cần tiếp tục công việc chưa xong và tài khoản có đủ quota miễn phí, chạy `python -B official_v2.py --live`. Không xóa checkpoint để chạy lại. Trước khi chia sẻ, loại nhật ký số dư tài khoản và mọi tệp chứa thông tin xác thực.

## Cách đọc kết quả

- [Bảng điểm chi tiết](results/official_v2/strict_metrics.csv) phân biệt primary và combined. Cột v1_combined_passed ghi số đạt ở bản cũ sau bổ sung.
- [Số lượt và token](results/official_v2/usage.csv) tách số dự đoán khỏi số lần gửi.
- [Tổng hợp RealWorld-50](results/official_v2/rw50_summary.json) ghi số phiếu đã chấm, chưa chấm và không áp dụng.
- [Dữ liệu đầu vào](results/official_v2/sources.json) lưu SHA-256 phục vụ đối chiếu. Kết quả cũ, Word, PDF và biểu đồ của v1 tiếp tục có giá trị cho v1.
- Chênh lệch giữa hai đợt Hybrid có thể đến từ cả phiên bản xử lý tốc độ và biến động đầu ra của model. Không dùng chênh lệch này như một Ablation Study, không coi Holdout-30 đã mở nhãn là một tập kiểm thử độc lập mới.
