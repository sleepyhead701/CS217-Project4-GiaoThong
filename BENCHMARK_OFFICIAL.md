# CS217 Project 4 · Benchmark chính thức v1

**Trạng thái** Đã chốt thuật toán sau V3 và kiểm tra trước chạy. Không gọi Kaggle, không dò quota hay tính khả dụng của model. H30 chưa có dự đoán. Không sửa code, dữ liệu hoặc prompt trong cùng một phiên bản. Nếu thay đổi, tạo manifest và thư mục checkpoint mới.

## 1. Phiên bản

[Manifest](release/official_v1.json) khóa SHA-256 cho Engine, biểu diễn tri thức, LSA, Fact Extraction, Role Disambiguation, xử lý xung đột, bộ chấm, prompts, adapter, dataset, kết quả được tái sử dụng và các phiên bản dependency liên quan. Mốc tri thức 10/11/2026. Chốt theo nội dung file local, không phải commit GitHub. ZIP cục bộ có chứa nhãn, không chia sẻ như bộ blind.

## 2. Thiết kế thực nghiệm

| Tập | Rule-based | LLM-only | Hybrid | Lượt Kaggle mới |
|---|---|---|---|---:|
| IT100 v1.1 | Dùng lại 35/100 từ results/validation | Dùng lại 200 kết quả | 2 × 100 | 200 |
| RealWorld-50 | Dùng lại kết quả và phiếu V3 | 2 × 50 | 2 × 50 | 200 |
| H30-v1 | 30 câu offline, chưa chạy | 2 × 30 | 2 × 30 | 120 |
| **Tổng** | | | | **520** |

Hai model đã khóa là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17. 520 là số dự đoán mới nếu chạy hết, chưa tính retry, không phải số lượt đã dùng. Chưa xác nhận quota/khả dụng tại thời điểm chạy. Không tự chuyển sang nhà cung cấp khác.

IT100 là Regression Testing sau hiệu chỉnh. LLM-only IT100 là dữ liệu lịch sử, đã có điều chỉnh định dạng trong lần chạy cũ. Phải trình bày giới hạn này, không gọi đó là so sánh cùng một prompt ở mọi lượt. Chỉ Hybrid IT100 được chạy lại. RealWorld-50 dùng rubric riêng và nhật ký Retrieval nếu có. Không chấm điểm 0 khi thiếu nhật ký hoặc thiếu bằng chứng. H30 là phép đo cuối trên câu mới. So sánh chính dùng Strict Pass Rate của 5 cấu hình trên H30, kèm số câu đạt /30, số câu kết luận đúng /22, Unsafe Answers /8, Citation Precision và Recall. H30 nhỏ nên báo cáo số đếm. Không gộp mẫu số của ba tập.

## 3. Rà soát H30

[Phiếu 30 câu](report/H30_review.csv) đối chiếu câu, ngày, tình tiết, điều kiện, tiền và điểm với workbook và trích đoạn đã lưu tại results/official_excerpts.json. 22 answer, 4 clarify, 4 no_data. H006 và H016 có căn cứ sửa đổi NĐ238. H010 thiếu tình tiết tai nạn, H022–H024 thiếu ngày. Với câu chưa kết luận, source_basis ghi nội dung cần tham khảo còn expected.citations là tập rỗng theo rubric. 26 mã mục tiêu khác các nhãn tham chiếu của tập trước. Không sửa câu hoặc nhãn. Đây là rà soát kỹ thuật bằng AI dựa trên hồ sơ đã có, chưa phải thẩm định pháp lý độc lập hay xác minh lại toàn văn đang có hiệu lực. Không dùng câu, gold hoặc dự đoán H30 để sửa luật.

## 4. Vận hành

Mặc định chỉ kiểm tra, không có hoạt động gửi yêu cầu, không chạy Engine trên Holdout. Cài dependency trong môi trường riêng nếu cần. Các lệnh dưới đây chỉ để kiểm tra.

```powershell
python -B official_benchmark.py
python -B audit_h30.py
```

Để chạy thật sau khi được phép, dùng cùng script với một hành động trong bảng. Mỗi lệnh chỉ thực hiện phần đã chọn. Khuyến nghị chạy H30 cuối cùng và không thay đổi thuật toán sau khi xem các kết quả khác.

| Đối số của official_benchmark.py | Tác dụng |
|---|---|
| --live it100 --limit 1 | Gửi tối đa 1 lượt Kaggle thuộc IT100 Hybrid, tính vào checkpoint thật |
| --live rw50 --limit 1 | Gửi tối đa 1 lượt Kaggle của RealWorld-50 |
| --h30-rules | Chạy riêng Rule-based H30 một lần, không đọc gold để dự đoán |
| --live h30 --limit 1 | Gửi tối đa 1 lượt H30 sau khi đã chốt |
| --score it100 hoặc --score h30 | Chỉ đọc kết quả đủ số lượng, chấm 5 cấu hình |
| --score rw50 | Tạo 4 phiếu riêng chờ chấm, không tự suy điểm pháp lý |

--limit nhận 1 đến 200, mặc định 1. Chạy lại cùng lệnh để tiếp tục. Trình chạy chỉ đọc id và question từ các tệp blind khi dự đoán. Chi tiết từng lần gửi lưu tại results/official_v1, tách khỏi các bản trước. Luôn kiểm tra số dư ngày/tháng trước mỗi lượt, dùng ngưỡng dự phòng 0,05 USD và giữ lại 2 USD, trần đã dùng 8 USD/ngày theo cấu hình local. Các ngưỡng này không bảo đảm số dư thực tế. Khi gặp 429, lỗi mạng, lỗi HTTP hoặc không xác nhận được quota thì dừng. Tối đa 4 lần thử cho một khóa, mỗi khóa được thử tối đa một lần trong một lần khởi chạy. Chỉ thử lại khi chưa có dự đoán hợp lệ. Lỗi định dạng được phản hồi theo chính sách cố định của adapter, không chọn lại theo điểm. Nếu lỗi 4 lần, cần phân tích checkpoint trước khi thiết kế phiên mới.

Không chạy benchmark IT100 hoặc Kaggle bằng runner cũ vì chúng khóa phiên bản Baseline. Không gửi tệp gold.json, manifest chứa nhãn hay báo cáo rà soát cho model. Đầu ra chưa tồn tại cho đến khi thực hiện hành động tương ứng.
