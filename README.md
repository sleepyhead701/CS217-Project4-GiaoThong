# CS217 · Project 4 · Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa

> **Nhánh phát triển sau v2.** [Bản sửa xử lý số đo chưa rõ đại lượng hoặc đơn vị](report/Ra_soat_so_do.md) có kiểm thử riêng. Các kết quả đã công bố dưới đây thuộc phiên bản đã khóa.

[Báo cáo Word](report/Bao_cao_Project4_v2.docx) · [Báo cáo PDF](report/Bao_cao_Project4_v2.pdf) · [Bảng điểm v2](results/official_v2/REPORT.md) · [Bàn giao nội dung slide](report/bangiao_noidung_cs217.md) · [Kịch bản demo](KICH_BAN_DEMO.md) · [Tiến độ](TIEN_DO_PROJECT4.md)

**CS217-Official-v2** dùng bộ suy diễn tại `2294b72`, mốc CSTT 10/11/2026 và kết quả Hybrid ngày 23/12/2026. [Giao thức và lệnh tái lập](BENCHMARK_V2.md) · [Manifest](release/official_v2.json).

Nhóm đã mã hóa 300 trường hợp và sáu phiên bản lịch sử cho bốn mã. Dữ liệu dùng cho nghiên cứu, chưa qua thẩm định pháp lý độc lập.

## Kết quả CS217-Official-v2

| Cấu hình | Strict Pass IT100 v1.1 | Strict Pass Holdout-30 | Trong đó, Holdout cần kết luận |
|---|---:|---:|---:|
| Rule-based + KB | 36/100 | 7/30 | 1/22 |
| LLM-only Gemini | 11/100 | 7/30 | 0/22 |
| LLM-only GPT | 4/100 | 3/30 | 0/22 |
| Hybrid Gemini | 78/100 | 20/30 | 13/22 |
| Hybrid GPT | 36/100 | 8/30 | 2/22 |

Bảng dùng [đợt chính](results/official_v2/strict_metrics.csv). Rule-based chạy lại offline, LLM-only chấm lại dự đoán v1 và Hybrid chạy lại hai model. Đợt chính có 353/360 dự đoán Hybrid hợp lệ. Sau bổ sung có 360/360 với tổng cộng 460 lần gửi. Hybrid GPT đạt 39/100 trên IT100 sau bổ sung. IT100 đã dùng để hiệu chỉnh và Holdout-30 đã mở nhãn từ v1.

RealWorld-50 dùng rubric riêng. Hybrid Gemini đạt Handling 15/50, Hybrid GPT đạt 8/50. Cả hai chỉ hỏi lại hoặc từ chối nên Grounding là N/A. Xem [bảng tổng hợp](results/official_v2/rw50_summary.json).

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

Ứng dụng dùng giới hạn do người dùng cung cấp. Bảng v2 đo hiệu quả trên truy vấn một lượt. Xem [kịch bản demo](KICH_BAN_DEMO.md) và kiểm thử riêng hội thoại nhiều lượt bằng `python -m unittest test_speed_dialog`.

### Tra cứu với mô hình ngôn ngữ

Chế độ **LLM + cơ sở tri thức** trong **Cài đặt** hỗ trợ Gemini, OpenAI hoặc Kaggle. Với Kaggle, cài thêm requirements-kaggle.txt. Dùng ô nhập key đã che và xóa sau khi demo. Khi bấm Tra cứu ở chế độ LLM, dữ liệu truy vấn có thể được gửi ra ngoài và tiêu hao quota. Không nhập dữ liệu cá nhân. LLM-only là phương pháp đối chứng trong Benchmark.

## Tái lập v2 từ checkpoint

Chỉ chạy các lệnh của mục này ở bản gốc `c61c4da` hoặc `fef0ca5`. Có thể tạo thư mục riêng bằng `git worktree add --detach ../CS217-v2-replay c61c4da`. Nhánh sửa lỗi có mã SHA-256 khác với manifest chính thức.

Trong môi trường Python 3.12 đã kích hoạt, chạy các lệnh sau từ thư mục gốc. Tệp constraints cố định phiên bản các thư viện mà manifest kiểm tra. Bước cài đặt có thể cần Internet. Các lệnh kiểm tra và chấm điểm dùng dữ liệu đã lưu, không gọi API model.

~~~powershell
python -m pip install -r requirements-kaggle.txt -c requirements-v2-constraints.txt
$env:RUN_LLM_LIVE = "0"
python -B official_v2.py
python -B score_v2.py
python -B verify_holdout30.py
python -B -m unittest discover
~~~

Để chạy lại kiểm tra cấu trúc và bộ test trên một bản sao, dùng `python -B audit_project.py --tests`. Lệnh này ghi lại các tệp trong `results/validation/`. Bản kiểm tra đầy đủ ở v2 có 136 test, trong đó 135 đạt và 1 test OpenAI trực tiếp được bỏ qua khi chạy offline.

## Số liệu lịch sử của CS217-Official-v1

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

## Tách phiên bản demo và thực nghiệm

| Mục đích | Phiên bản | Cách sử dụng |
|---|---|---|
| Demo Streamlit và hội thoại tốc độ | Mốc mã nguồn `2294b72` trên nhánh demo | Chạy ở thư mục hiện tại. Rule-based kiểm tra lại đạt 36/100 trên IT100 v1.1 và 7/30 trên Holdout-30. |
| CS217-Official-v1 | Commit `09a17bd98c525ef1792ecd8bcd6fdabe3fa1dc15` | Dùng để so sánh lịch sử với v2 và giải thích Ablation Study. |

V1 và v2 dùng cùng mốc tri thức. Các thay đổi trong engine.py và measures.py khiến bước kiểm tra v1 cần đúng commit cũ. Để đối chiếu hai phiên bản, xem [báo cáo kết quả v2](results/official_v2/REPORT.md).

### Tái lập riêng số liệu v1 từ thư mục demo

Dùng Python 3.12, Git có đủ lịch sử chứa commit nêu trên và môi trường đã cài dependency. Các lệnh kiểm thử và tái lập sử dụng dữ liệu đã lưu. Bước cài thư viện cần Internet nếu máy chưa có sẵn gói.

~~~powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-kaggle.txt -r requirements-report.txt
$env:RUN_LLM_LIVE = "0"
python -B -m unittest discover
python -B reproduce_official.py
~~~

Lệnh cuối tạo bản sao Git tạm từ máy, chọn đúng commit v1, kiểm tra manifest, Holdout-30, dựng lại phân tích, biểu đồ và báo cáo. Lệnh so khớp bốn bảng CSV cùng hai tệp Markdown với bản v1 gốc rồi dọn bản sao. Không gọi API model hay ghi đè demo. Cần bản Git có lịch sử, bản ZIP chỉ chứa source sẽ thiếu commit.

### Dựng lại tài liệu lịch sử v1

Từ thư mục demo đã kích hoạt môi trường, dùng worktree riêng. Trên máy nhóm đã tạo sẵn thư mục này. Khi chuyển máy, đoạn lệnh sau tạo nó nếu còn thiếu và kiểm tra đúng phiên bản trước khi chạy. Dành thư mục này cho việc tái lập vì các lệnh tạo lại tệp kết quả tại chỗ.

~~~powershell
$ref = "09a17bd98c525ef1792ecd8bcd6fdabe3fa1dc15"
$dir = "../CS217-Official-v1-reproduce"
if (-not (Test-Path -LiteralPath $dir)) {
    git worktree add --detach $dir $ref
    if ($LASTEXITCODE -ne 0) { throw "Không tạo được worktree." }
}
if ((git -C $dir rev-parse HEAD) -ne $ref) { throw "Sai phiên bản Benchmark." }
Push-Location -LiteralPath $dir
try {
    $env:RUN_LLM_LIVE = "0"
    foreach ($file in @("official_benchmark.py", "verify_holdout30.py", "analyze_official_offline.py", "build_evaluation_charts.py", "build_report.py")) {
        python -B $file
        if ($LASTEXITCODE -ne 0) { throw "Lỗi tại $file" }
    }
} finally {
    Pop-Location
}
~~~

Nếu cần PDF, trong thư mục `../CS217-Official-v1-reproduce` trên Windows có Microsoft Word, chạy hai lệnh sau.

~~~powershell
.\export_report.ps1 -ReportPath report/DE_CUONG_PROJECT4.docx
.\export_report.ps1
~~~

Bản Markdown và Word được dựng từ report/outline.md.in, report/draft.md.in và report/sections_v1.json. Giữ bản v1 để đối chiếu và thực hiện biên tập trên bản sao riêng.

**Tài liệu lịch sử.** BENCHMARK_OFFICIAL.md mô tả v1. Các tệp report/bao_cao.md, report/Bao_cao_Project4.docx và report/Bao_cao_Project4.pdf là bản cũ. Tham khảo [đề cương](report/DE_CUONG_PROJECT4.md) nếu cần. Khi trình bày bản mới, dùng báo cáo có hậu tố `_v2` và số liệu trong `results/official_v2/`.
