# Fact Extraction và Role Disambiguation · Inference Engine V3

Trong 78 câu IT100 cần kết luận, số lần hỏi trực tiếp trường confirm:* giảm từ **9 xuống 1**. Tổng số câu hỏi lại chỉ giảm từ **49 xuống 47**. Hệ thống vẫn cần nhiều dữ kiện có kiểu để xác định được khung chế tài.

[Chi tiết 100 câu](../results/inference_v3/transitions.csv) · [25 luật chuyển đổi](../results/inference_v3/converted_rules.csv) · [Metrics](../results/inference_v3/comparison.json) · [Kiểm thử](../results/inference_v3/audit.json)

## So sánh Rule-based + Knowledge Base

| Tiêu chí | V2 | V3 |
|---|---:|---:|
| Luật có ít nhất một confirm:* | 146/300 | 121/300 |
| IT100 v1.1 · Strict Pass Rate | 33/100 | 35/100 |
| Đạt trong nhóm cần kết luận | 18/78 | 20/78 |
| clarify trong nhóm cần kết luận | 49/78 | 47/78 |
| no_data và version_gap trong nhóm này | 10 và 1 | 10 và 1 |
| Unsafe Answers | 0/22 | 0/22 |
| RealWorld-50 · Hit Rate | 24/33 | 24/33 |
| RealWorld-50 · Macro Recall | 70,71% | 71,21% |
| Số ứng viên trung bình ở nhóm Retrieval | 3,36 | 3,55 |

IT028 và IT053 chuyển từ clarify sang câu trả lời đúng đầy đủ. IT012 chuyển từ clarify sang no_data nên vẫn trượt. IT001 chuyển từ no_data sang clarify và còn 46 câu giữ nguyên clarify. Không câu đạt nào của V2 bị mất điểm. 20 câu đã kết luận đều đúng theo nhãn, nhưng chỉ bao phủ 20/78 câu cần trả lời.

RealWorld-50 có 37 clarify và 13 no_data, chưa trả được chế tài. Hit Rate chỉ đánh giá truy xuất. [Phiếu chấm V3](../results/inference_v3/review_improved/review.csv) chưa được chấm tay. Development 61/61, Challenge 12/12, Holdout cũ 12/12. Tổng cộng 106 kiểm thử offline đạt, bỏ qua một kiểm thử API thật.

## Thay đổi

- [participants.py](../participants.py) phân biệt chủ thể thực hiện hành vi với người được hỏi. Giữ ứng viên ở bước truy xuất, kiểm tra trách nhiệm khi suy diễn. Hỗ trợ hỏi lại nếu chưa rõ đang xét người lái hay hành khách. Không gán lỗi của hành khách cho người lái chỉ vì họ đi cùng xe. Nếu lái xe và chủ xe có dấu hiệu mâu thuẫn, giữ trạng thái chưa xác định.
- [engine.py](../engine.py) và [measures.py](../measures.py) mở rộng đơn vị đo, từ viết tắt, cách nói về vận tốc và hậu quả, tách tuổi người lái khỏi tuổi trẻ được chở. Điểm tương đồng không thay thế điều kiện IF.
- [rules.py](../rules.py) bổ sung 25 luật có điều kiện cấu trúc về người được chở, người đi bộ, người dẫn vật nuôi, phương tiện thô sơ, dừng đỗ, tuổi và sử dụng đường. Vẫn phải cung cấp thông tin khi chưa thể xác định điều kiện hoặc ngoại lệ. [TH3](../results/inference_v3/consistency.json) vẫn ghi nhận cặp GT-6-13 và GT-6-14 cần rà soát.

## Kiểm soát overfitting

Giữ riêng dữ liệu V2 và [mã trước sửa](../results/inference_v3/previous). Các điều kiện mới bám theo workbook và được kiểm tra bằng [tình huống tự dựng](../test_participants.py), gồm các cặp thay đổi chủ thể, phủ định, thiếu thông tin và mâu thuẫn. Không đổi Ground Truth, hàm chấm, ngưỡng LSA hoặc tra đáp án theo ID. Lần đo đầu phát hiện mất ứng viên do lọc vai trò quá sớm. Sau khi xem kết quả truy xuất và lỗi hồi quy về tuổi, đã sửa thứ tự xử lý và đo lại. [Kết quả ban đầu](../results/inference_v3/initial_comparison.json) được lưu riêng. IT100 và RealWorld-50 là dữ liệu đã quan sát. Cần Holdout mới để kết luận khả năng tổng quát hóa.

Giới hạn chính là liên kết chủ thể bằng cụm từ trong phạm vi gần. Đại từ, nhiều người cùng thực hiện hành vi hoặc mô tả nhiều thời điểm vẫn có thể gây nhầm lẫn. Trong 47 câu còn hỏi lại, 7 câu thiếu độ vượt tốc độ và 3 câu thiếu dữ kiện tai nạn. Không nên tự suy số đo hoặc mặc định không gây tai nạn.

## Tái lập offline

Chạy lần lượt trong thư mục dự án. Nếu đã chấm thủ công, lưu phiếu review sang tệp khác trước khi tạo lại.

```powershell
python -B compare_offline.py
python -B analyze_roles.py
python -B audit_project.py --tests
```
