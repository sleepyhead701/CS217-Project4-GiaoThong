# CS217 · Project 4 · Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa

[Đề cương báo cáo](report/DE_CUONG_PROJECT4.md) · [Word](report/DE_CUONG_PROJECT4.docx) · [PDF](report/DE_CUONG_PROJECT4.pdf) · [Bản thảo kỹ thuật](report/bao_cao.md) · [Tiến độ](TIEN_DO_PROJECT4.md) · [Kịch bản demo](KICH_BAN_DEMO.md)

**CS217-Official-v1** đã hoàn tất đợt đánh giá. Mốc CSTT là 10/11/2026. Các mức phạt và căn cứ là dữ liệu nghiên cứu của nhóm. Phạm vi lịch sử chỉ có 6 phiên bản bổ sung cho 4 mã. Cần kiểm tra nguồn và hiệu lực trước khi dùng cho tình huống thực tế.

## Chạy thử offline

Dùng PowerShell với Python 3.12 tại thư mục gốc của repo.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

Chọn **Mẫu câu + cơ sở tri thức** trong **Cài đặt**. Thử “Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn”. Mở **Vì sao hệ thống đưa ra kết quả này?** để xem các bước suy diễn. Hai thẻ **Đồ thị tri thức** và **Luật IF–THEN** cho phép kiểm tra quy tắc liên quan. Nếu thiếu ngày, ứng dụng dùng ngày tham khảo và cho phép **Đổi ngày**. Khi ngày vượt mốc dữ liệu, bạn cần chủ động chọn xem bản tham khảo.

### Thử tra cứu qua nhiều lượt

1. Nhập “Tôi chạy xe trên cao tốc với tốc độ 60 km/h thì tôi có bị phạt không?”.
2. Chọn ô tô, nhập tốc độ tối đa giả định 50 km/h và để trống tốc độ tối thiểu. Bấm **Xem kết quả**.
3. Chọn **Không** khi được hỏi về tai nạn. Kiểm tra phép tính 60 − 50 = 10 km/h và quy tắc OT05.
4. Mở **Thông tin đã bổ sung** để nhập lại giới hạn hoặc chọn **Câu hỏi mới** để bắt đầu tình huống khác.

Ứng dụng dùng giới hạn do người dùng cung cấp. Các số liệu đánh giá bên dưới thuộc bản đã chốt trước lần cập nhật giao diện và xử lý tốc độ này. Xem [kịch bản demo](KICH_BAN_DEMO.md) và chạy kiểm thử bằng `python -m unittest test_speed_dialog`.

### Tra cứu với mô hình ngôn ngữ

Chế độ **LLM + cơ sở tri thức** trong **Cài đặt** hỗ trợ Gemini, OpenAI hoặc Kaggle. Với Kaggle, cài thêm requirements-kaggle.txt. Dùng ô nhập key đã che và xóa sau khi demo. Khi bấm Tra cứu ở chế độ LLM, dữ liệu truy vấn có thể được gửi ra ngoài và tiêu hao quota. Không nhập dữ liệu cá nhân. LLM-only là phương pháp đối chứng trong Benchmark.

## Kết quả đã chốt

| Cấu hình | IT100 v1.1 | Holdout-30 | RealWorld-50 Handling |
|---|---|---|---|
| Rule-based + KB | 35/100 | 7/30 | 12/50 |
| LLM-only Gemini | 11/100 | 7/30 | 13/50 |
| LLM-only GPT | 4/100 | 3/30 | 20/50 |
| Hybrid Gemini | 81/100 | 20/30 | 15/50 |
| Hybrid GPT | 41/100 | 12/30 | 10/49 |

Hai cột đầu dùng Strict Pass của đợt chính. IT100 v1.1 đã dùng phân tích lỗi. Holdout-30 được giữ riêng trước khi đánh giá và hiện đã công bố nhãn. Cột cuối là một tiêu chí rubric sau bổ sung, gồm AI review và chưa có thẩm định pháp lý độc lập. Không cộng gộp các cột.

Hai model là google/gemini-3-flash-preview và openai/gpt-5.4-nano-2026-03-17. Có 515/520 dự đoán mới hợp lệ ở đợt chính và 519/520 sau bổ sung. RW09 Hybrid GPT còn lỗi. Tái sử dụng 200 dự đoán LLM-only trên IT100. Regression-61 là đợt cũ với model khác.

[Evaluation Metrics và 7 biểu đồ](results/official_v1/evaluation/README.md) · [Error Analysis](results/official_v1/analysis/REPORT.md) · [Nguồn và SHA-256](results/official_v1/evaluation/sources.json) · [Manifest](release/official_v1.json)

## Tổ chức CSTT

- [Workbook](data/300_loi_giao_thong.xlsx) gồm 300 trường hợp, 291 phạt tiền, 7 tịch thu phương tiện và 2 cảnh cáo. Cột D chứa điều kiện, U–X lưu căn cứ và liên kết. 121/300 luật có confirm, đây là thống kê về luật.
- knowledge.py và rules.py tạo [Knowledge Graph](data/do_thi.graphml) gồm 306 phiên bản luật, 2.622 nút và 4.286 cạnh. Các nhánh chế tài có căn cứ riêng.
- engine.py lọc ứng viên, kiểm tra phiên bản và điều kiện. semantic_search.py dùng LSA làm bước dự phòng. llm.py kiểm tra dữ kiện Hybrid. consistency.py thực hiện kiểm tra TH3.
- app.py và traffic_view.py bổ sung hướng dẫn tách nhiều chủ thể và nhận biết câu hỏi chi phí học lái sau khi khóa thuật toán. Các số liệu ở trên đo giao thức Benchmark.

## Kiểm tra và dựng tài liệu từ dữ liệu có sẵn

Các lệnh sau chạy tại gốc repo trong môi trường đã kích hoạt. Phần kiểm tra benchmark cần cả các dependency của Kaggle. Để trống RUN_LLM_LIVE hoặc đặt bằng 0.

~~~powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-kaggle.txt -r requirements-report.txt
$env:RUN_LLM_LIVE = "0"
python -B official_benchmark.py
python -B audit_project.py --tests
python -B verify_holdout30.py
python -B analyze_official_offline.py
python -B build_evaluation_charts.py
python -B build_report.py
~~~

Trên Windows có Microsoft Word, xuất PDF bằng hai lệnh sau.

~~~powershell
.\export_report.ps1 -ReportPath report/DE_CUONG_PROJECT4.docx
.\export_report.ps1
~~~

Chỉnh nội dung gốc trong report/outline.md.in, report/draft.md.in và report/sections_v1.json. Bộ dựng kiểm tra các đầu vào trong report/inputs_v1.json, sources.json và manifest trước khi tạo Markdown và Word. Khi đổi dữ liệu hoặc thuật toán cần tạo phiên bản đánh giá mới.

**Tài liệu lịch sử** BENCHMARK_OFFICIAL.md ghi trạng thái trước chạy và thuộc 56 tệp đã khóa. Các báo cáo trong report về Baseline, V2, V3 và review trước phát hành phản ánh từng mốc. results/audit.json và results/test_output.txt lưu Baseline cho compare_offline.py. Dùng results/validation cho kiểm thử mới và results/official_v1 cho số liệu cuối. Các bản ZIP local, tệp khóa tiến trình và tài liệu lớp ngoài repo được giữ tại máy.
