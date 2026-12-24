# CS217 – Hệ thống hỏi đáp luật giao thông theo ngữ nghĩa

**Nhóm 3, môn Các hệ cơ sở tri thức, Trường Đại học Công nghệ Thông tin.**

Giảng viên hướng dẫn: PGS.TS. Nguyễn Đình Hiển.

Người dùng mô tả tình huống bằng tiếng Việt. Hệ thống kiểm tra hành vi, phương tiện, thời điểm và các điều kiện liên quan. Nếu thiếu dữ kiện có thể thay đổi kết quả, ứng dụng hỏi thêm. Người dùng có thể xem quy tắc, căn cứ và từng bước suy diễn.

**Bản V3 chạy ngoại tuyến mặc định**, không cần khóa API. Dữ liệu phục vụ học tập, giới hạn ở mốc 10/11/2026. Cần kiểm tra văn bản gốc trước khi áp dụng.

[Hướng dẫn demo](docs/DEMO_GUIDE.md) · [Kiến trúc](docs/ARCHITECTURE.md) · [Đánh giá Traffic 300](benchmark_300/REPORT.md) · [Ảnh giao diện](report/Streamlit_UI/README.md)

![Giao diện tra cứu tiếng Việt ở chế độ ngoại tuyến](report/Streamlit_UI/desktop.jpg)

## Chạy tại máy

Từ thư mục có `app.py`, dùng Python 3.12. Các lệnh dưới đây tạo môi trường riêng và khởi động ứng dụng trên Windows.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8513
```

Mở [demo tại máy](http://127.0.0.1:8513). Lần sau có thể nhấp đúp [Mo_Demo_V3.bat](Mo_Demo_V3.bat). Nếu đã kích hoạt môi trường có đủ thư viện, lệnh `python -m streamlit run app.py` cũng khởi động V3. Xem địa chỉ do Streamlit in ra, cổng mặc định có thể khác.

Trên macOS hoặc Linux, dùng `python3 -m venv .venv` rồi thay `.\.venv\Scripts\python.exe` bằng `.venv/bin/python` trong hai lệnh tiếp theo.

### Thử hai câu hỏi

1. “Tôi chạy xe trên cao tốc với tốc độ 60 km/h thì tôi có bị phạt không?” Kiểm tra biểu mẫu yêu cầu loại xe và giới hạn của đoạn đường.
2. “Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn.” Mở **Vì sao hệ thống đưa ra kết quả này?** rồi chọn **Đồ thị tri thức** hoặc **Luật IF–THEN** để kiểm tra mã OT06.

Để thử Hybrid, vào **Cài đặt → LLM + cơ sở tri thức**. Có thể chọn OpenAI, Gemini hoặc Kaggle. Riêng Kaggle cần [thư viện bổ sung](requirements-kaggle.txt). Bấm **Tra cứu** trong chế độ này có thể gửi nội dung đến nhà cung cấp và tiêu hao quota. Không nhập thông tin nhận dạng cá nhân hoặc lưu khóa trong mã nguồn.

## Hệ thống hoạt động thế nào?

- Mẫu câu hoặc LLM trích xuất dữ kiện. Với Hybrid, bộ kiểm tra đối chiếu dữ kiện với đoạn trích từ câu hỏi.
- Hệ thống ưu tiên cách diễn đạt đã biết. Nếu chưa có ứng viên phù hợp với phương tiện, hệ thống tìm thêm bằng LSA trên TF-IDF và Truncated SVD.
- Hệ luật kiểm tra điều kiện, ngoại lệ và phiên bản theo thời gian. Đồ thị liên kết hành vi với quy tắc, chế tài và căn cứ.

| Quy mô cơ sở tri thức | Số lượng |
|---|---:|
| Trường hợp xử phạt | 300 |
| Phiên bản quy tắc | 306 |
| Đỉnh thuộc 13 loại | 2.622 |
| Cạnh thuộc 9 loại quan hệ | 4.286 |

## Kết quả Traffic 300 sau hiệu chỉnh

Cùng một bộ đề gồm 300 tình huống thuộc 8 nhóm, bao phủ 173 mã hành vi. Cả ba cấu hình dùng chung cơ sở tri thức và LSA dự phòng, không dùng RAG. Một tình huống chỉ đạt khi mọi trường bắt buộc ở tất cả các lượt đều khớp. Lỗi kỹ thuật nhận 0 điểm.

| Cấu hình V3 | Số đạt | Tỷ lệ đạt | Lỗi kỹ thuật |
|---|---:|---:|---:|
| Hệ luật + LSA | 144/300 | 48,00% | 0 |
| Hybrid GPT-5.4 nano | 130/300 | 43,33% | 18 |
| **Hybrid Gemini 3 Flash Preview** | **236/300** | **78,67%** | **3** |

**Phạm vi kết quả.** Nhóm đã xem lỗi của lần chạy [RC2](benchmark_300/results_rc2/REPORT.md) trước khi sửa và chấm lại V3 trên chính bộ đề này. Hybrid dùng lại phản hồi đã lưu. Điểm trên chưa đo khả năng tổng quát hóa trên tập độc lập. Demo tắt giả định riêng của bộ chấm về tai nạn. Xem [phương pháp và giới hạn](docs/EVALUATION.md).

Chấm lại dự đoán đã lưu bằng Python, không cần Streamlit, khóa API hay kết nối mạng.

```powershell
python -B -X utf8 benchmark_300/verify_v3.py
python -B -X utf8 benchmark_300/verify_v3.py --groups --case VN023
python -B -X utf8 benchmark_300/verify_results.py
```

## Cấu trúc dự án

| Vị trí | Nội dung |
|---|---|
| [app.py](app.py), [traffic_view.py](traffic_view.py), [ui_assets/](ui_assets/) | Giao diện, lịch sử áp dụng và đồ thị tương tác |
| [traffic_engine_v3.py](traffic_engine_v3.py), [traffic_evidence_v3.py](traffic_evidence_v3.py) | Bộ suy diễn mặc định và kiểm tra bằng chứng |
| [engine.py](engine.py), [knowledge.py](knowledge.py), [rules.py](rules.py) | Suy diễn nền, tạo đồ thị và biên dịch luật |
| [semantic_search.py](semantic_search.py), [llm.py](llm.py) | Tìm kiếm ngữ nghĩa và phân tích Hybrid |
| [data/](data/) | Bảng tri thức, đồ thị, nguồn và dữ liệu hồi quy |
| [benchmark_300/](benchmark_300/README.md) | Bộ đánh giá chính, dự đoán và công cụ kiểm tra |
| [tests/](tests/), [results/](results/) | Kiểm thử phần mềm và đối chiếu nguồn, tính nhất quán |
| [docs/](docs/DEMO_GUIDE.md), [report/](report/README.md) | Hướng dẫn, phương pháp và tư liệu trình bày |

Sau khi cài thư viện, chạy `python -B -X utf8 -m unittest discover -s tests` bằng Python của môi trường đã tạo. Kiểm thử dịch vụ thật bị tắt mặc định. Xem [hướng dẫn kiểm thử](docs/EVALUATION.md) để kiểm tra thêm bộ chấm.

## Giới hạn

Phạm vi hành vi và dữ liệu lịch sử còn giới hạn. Câu hỏi nhiều chủ thể hoặc thiếu ngữ cảnh có thể cần tách riêng và hỏi bổ sung. Mốc tiếp theo là kiểm thử trên bộ đề độc lập và mở rộng các phiên bản quy định có nguồn đối chiếu.

Nguồn dữ liệu nằm trong [bảng tri thức](data/300_loi_giao_thong.xlsx), [danh sách nguồn](release/sources.json) và [bảng đối chiếu](data/doi_chieu_nguon.csv).
