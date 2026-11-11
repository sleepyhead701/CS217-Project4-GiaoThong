# CS217 Project 4 · Hỏi đáp vi phạm giao thông

Bản demo chạy cục bộ trên **300 trường hợp xử phạt** từ Điều 6–19 Nghị định 168/2024/NĐ-CP, đối chiếu các sửa đổi liên quan tại Nghị định 238/2026/NĐ-CP. Mốc đối chiếu là **10/11/2026**.

## Chạy thử

Mở PowerShell trong thư mục dự án và dùng Python 3.12.

~~~powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
~~~

Trong tab **Hỏi đáp**, chọn câu từ Excel hoặc nhập một tình huống. Có thể nhập trực tiếp mã trong bảng, chẳng hạn **GT-13-8-B** cho ca ô tô che biển số. Bấm **Tra cứu**. Nếu hệ thống yêu cầu thêm dữ kiện hoặc xác nhận điều kiện, điền các trường cần thiết rồi bấm **Tiếp tục suy diễn**. Hai tab còn lại hiển thị đường đi trong đồ thị và các điều kiện, chế tài cùng căn cứ.

## Phân tích câu hỏi bằng OpenAI

Ở thanh bên, chọn **LLM + cơ sở tri thức**, nhập API key vào ô mật khẩu và chọn model. Giá trị mặc định là **gpt-5-mini**. Cũng có thể cấu hình hai biến môi trường **OPENAI_API_KEY** và **OPENAI_MODEL** trước khi chạy Streamlit. Key nhập trên giao diện nằm trong phiên làm việc, ứng dụng dùng nó để gọi API.

Sau khi bấm **Tra cứu**, ứng dụng gửi câu hỏi, danh mục hành vi và định nghĩa các trường dữ kiện đến OpenAI Responses API. Yêu cầu dùng Structured Outputs với JSON Schema và `store=false`. Model chọn hành vi tương đương và trích dữ kiện kèm nguyên văn đoạn câu hỏi làm căn cứ. Bộ kiểm tra kiểm tra mã hành vi, kiểu dữ liệu, ngày, đơn vị chuẩn và đoạn trích. Dữ kiện mâu thuẫn với bộ phân tích mẫu câu sẽ được đưa ra để người dùng xác nhận.

Kết quả trích xuất đi vào **engine.py**. Bộ suy diễn mở rộng các nhánh cùng hành vi, xét phương tiện, mốc hiệu lực, điều kiện và ngoại lệ. Mức phạt, trừ điểm, tước GPLX và các trích dẫn được lấy từ đồ thị. Các điều kiện dạng `confirm:...` vẫn được hỏi người dùng. Với tốc độ thực tế và giới hạn, chương trình dùng Decimal để tính chênh lệch trước khi chọn khung.

Trong phần **Dữ kiện từ câu hỏi**, người dùng có thể xem dữ kiện đã trích và câu gốc. Mỗi lần bấm **Tra cứu** gọi API một lần. Các lượt **Tiếp tục suy diễn** dùng lại kết quả phân tích trong phiên. Khi API lỗi, ứng dụng hiển thị lỗi và cho phép bấm Tra cứu để thử lại. Chế độ **Mẫu câu + cơ sở tri thức** vẫn dùng được để kiểm tra bộ suy diễn cục bộ.

Tài liệu API dùng để triển khai gồm [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) và [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create).

| Câu mẫu | Kết quả từ bộ dữ liệu |
|---|---|
| Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn. Khung phạt thế nào? | 18.000.000–20.000.000 đồng theo điểm b khoản 9 Điều 6 và trừ 4 điểm GPLX theo điểm b khoản 16 Điều 6 Nghị định 168/2024/NĐ-CP. |
| Tôi vượt đèn đỏ thì bị phạt bao nhiêu? | Hỏi loại phương tiện, ngày xảy ra và việc có gây tai nạn hay không. |
| Tôi lái ô tô vượt đèn đỏ, không gây tai nạn, ngày 15/04/2023. | 4.000.000–6.000.000 đồng và tước quyền sử dụng GPLX 1–3 tháng theo Nghị định 100/2019/NĐ-CP đã được sửa đổi bởi Nghị định 123/2021/NĐ-CP. |
| Ngày 10/11/2026, ô tô gia đình chở trẻ 8 tuổi cao 1,20 m ngồi sau và không dùng thiết bị an toàn phù hợp. Phạt gì? | Cảnh cáo theo khoản 1a Điều 6 Nghị định 168/2024/NĐ-CP, được bổ sung bởi khoản 1 Điều 2 Nghị định 238/2026/NĐ-CP. |
| Cùng tình huống chở trẻ nêu trên nhưng xảy ra ngày 01/08/2026. | 800.000–1.000.000 đồng theo điểm m khoản 3 Điều 6 Nghị định 168/2024/NĐ-CP ở phiên bản áp dụng trước 15/08/2026. |

## Tổ chức dữ liệu và suy diễn

- **data/300_loi_giao_thong.xlsx** là nguồn dữ liệu đang dùng. Cột D giữ điều kiện đã chuẩn hóa. Cột U–X lưu nguyên văn và siêu liên kết Công báo cho căn cứ gốc và sửa đổi. Sáu dòng trong **Phiên bản lịch sử** bao gồm đèn tín hiệu của ô tô, mô tô và hai trường hợp chở trẻ em trên ô tô.
- **knowledge.py** tạo đồ thị có hướng. Cách diễn đạt dẫn đến hành vi, quy tắc, điều kiện, phương tiện và từng chế tài. Mỗi chế tài dẫn đến điều khoản rồi đến văn bản. **data/do_thi.graphml** chứa toàn bộ đồ thị và có thể mở bằng trình xem GraphML.
- **rules.py** định nghĩa các dữ kiện có kiểu và điều kiện cho các hành vi mẫu. **knowledge.py** biên dịch thêm điều kiện từ bảng. Các nhóm vượt tốc độ, nồng độ cồn và đèn tín hiệu dùng dữ kiện có kiểu để chọn nhánh. Các trường hợp bổ sung khác dùng các mệnh đề cần xác nhận, lấy trực tiếp từ cột IF. Các mục cấp ngoài kết hợp bằng VÀ. Một nhóm điều kiện đặt trong cùng cặp ngoặc có thể khớp bằng HOẶC. Khoảng số ghi rõ biên đóng hoặc mở.
- **engine.py** truy đồ thị để tìm ứng viên từ từ khóa và biến thể, đọc dữ kiện có trong câu, kiểm tra IF và lấy THEN kèm nguồn qua các cạnh căn cứ. Dữ kiện chưa xác định được giữ ở trạng thái thiếu. Các ca nhiều hành vi cần tách thành từng câu.
- **llm.py** gọi OpenAI Responses API, kiểm tra kết quả phân tích và nối dữ kiện với bộ suy diễn. Giao diện lưu kết quả phân tích cho từng lượt Tra cứu để các lượt xác nhận tiếp theo dùng lại.

Tạo lại GraphML và chạy kiểm thử sau khi cập nhật dữ liệu hoặc bộ luật.

~~~powershell
python knowledge.py
python -m unittest discover -v
~~~

Các ca trong `RealQuestionTests` dùng câu hỏi tiếng Việt và kiểm tra cả câu trả lời lẫn URL đi kèm từng căn cứ. Chúng bao phủ khung nồng độ cồn ở hai đơn vị, tốc độ ngay hai phía của ngưỡng, ngày liền trước và đúng ngày đổi luật, ngày nhận thông báo khác ngày xảy ra, và các trường hợp phải hỏi bổ sung. Với hành vi đã kết thúc trước mốc đổi luật, ngày xảy ra dùng để tra phiên bản theo khoản 1 Điều 54 Nghị định 168/2024/NĐ-CP hoặc Điều 21 Nghị định 238/2026/NĐ-CP. Các tình huống chở trẻ cần tách vị trí ngồi và thiết bị an toàn khi hai căn cứ cùng có khả năng áp dụng.

**test_llm.py** có các kiểm thử dùng phản hồi API giả lập để kiểm tra đường truyền dữ liệu, mức phạt, căn cứ và URL, dữ kiện thiếu, mâu thuẫn, lỗi API và luồng hỏi bổ sung trên giao diện. Các kiểm thử này xác nhận việc xử lý kết quả model, còn chất lượng model phân tích câu thực tế được kiểm tra bằng nhóm **LiveLLMTests**. Nhóm này cần API key trong biến môi trường và cờ chạy bên dưới. Các yêu cầu OpenAI phát sinh phí theo model và tài khoản đang cấu hình.

~~~powershell
$env:RUN_LLM_LIVE = "1"
python -m unittest -v test_llm.LiveLLMTests
~~~

## Tải lại nghị định và đối chiếu bảng

Chạy lệnh dưới đây từ thư mục dự án. Chế độ kiểm tra lịch sử cần lệnh **pdftotext** có sẵn trong PATH.

~~~powershell
python crawl_nguon.py --lich-su --csv data/doi_chieu_nguon.csv
~~~

Lệnh tải toàn văn Nghị định 168 từ cổng Chính phủ và tệp Nghị định 238 từ Công báo. Chế độ lịch sử tải bản Công báo của Nghị định 100 và bản ký của Nghị định 123. Dùng thêm tùy chọn **--nguyen-van-json** kèm đường dẫn xuất JSON để tải hai phần PDF Công báo của Nghị định 168 và so sánh trực tiếp cột U–X. Chương trình đối chiếu căn cứ, khung tiền, hình thức xử phạt chính và các dẫn chiếu được ghi cho trừ điểm, tước GPLX, tịch thu và khắc phục.

Tên hành vi, điều kiện theo trường hợp mẫu và từ khóa là phần biên tập cho đồ án. Có thể mở URL theo từng mã để kiểm tra phần diễn giải với điều khoản đầy đủ.

## Phạm vi bản mẫu

Chế độ mẫu câu dùng từ khóa và biểu thức nhận diện tiếng Việt, hỗ trợ nhập có dấu hoặc không dấu. Chế độ LLM bổ sung cách diễn đạt mới thông qua danh mục hành vi và các trường dữ kiện đã định nghĩa. Khi khớp nhiều trường hợp, hệ thống có thể yêu cầu mô tả rõ hơn hoặc chọn mã. Một số điểm của nghị định chứa nhiều hành vi. Mỗi dòng chỉ bao phủ trường hợp được ghi trong cột điều kiện. Với các trường hợp thuộc khoản 3 Điều 47, hệ thống xác nhận vai trò người lái trước khi trả khung phạt của người điều khiển. Nếu người lái đồng thời là chủ phương tiện, ứng dụng dẫn sang Điều 32 để tra nhánh tương ứng. Câu hỏi ngoài phạm vi hoặc thiếu phiên bản nhận kết quả **Không có dữ liệu**. Với câu hỏi giờ bấm còi, mẫu dùng khoảng từ 22:00 đến trước 05:00.

## Đánh giá và báo cáo

**data/evaluation.json** chứa 61 câu được biên tập với đáp án riêng, trong đó 43 câu có chế tài. Mỗi câu có nhóm, phạm vi, căn cứ đối chiếu và ghi chú rà soát. Đây là bộ đánh giá nội bộ, chưa được người thẩm định pháp lý độc lập xác nhận.

~~~powershell
python audit_project.py --crawl --tests
python benchmark.py --systems rules
~~~

**results/audit.json** lưu kiểm tra Excel, GraphML, nguồn, đáp án và unittest. **results/evaluation.json** lưu kết quả từng câu, lỗi và mã kiểm tra phiên bản. Kết quả chưa chạy của các cấu hình OpenAI được ghi rõ, với metrics=null.

Công cụ so sánh hai model mặc định **gpt-4.1-mini** và **gpt-5-mini**, mỗi model chạy độc lập và kết hợp CSTT. Cấu hình độc lập nhận câu hỏi, chỉ dẫn trả lời và danh sách URL nguồn để thống nhất trích dẫn. Cấu hình kết hợp nhận danh mục hành vi để phân tích rồi dùng đồ thị và luật. Đáp án đối chiếu được giữ riêng với các prompt.

Khi đã cấu hình OPENAI_API_KEY, chạy đủ các cấu hình bằng lệnh dưới đây. Hai model trên bộ 61 câu có tổng 244 lượt API. Có thể dùng **--limit 3 --out results/smoke.json** để thử trong một tệp riêng trước.

~~~powershell
python benchmark.py --systems rules direct hybrid
~~~

Chương trình ghi tiến độ sau từng câu và dùng lại lượt đã hoàn thành khi chạy tiếp. Dùng **--retry-errors** để thử lại các lượt lỗi. Khi dữ liệu hoặc mã nguồn đổi, chương trình yêu cầu một đường dẫn **--out** mới. Chạy từng tiến trình benchmark một lần tại một thời điểm.

Bộ chấm kiểm tra trạng thái, hình thức xử phạt, tiền, điểm GPLX, tước GPLX, tập căn cứ, URL nguồn và dữ kiện cần hỏi. Nó thống kê riêng các câu cần hỏi hoặc từ chối mà lại bị trả mức phạt. Các câu thất bại được giữ nguyên trong kết quả để phân tích.

Sau đợt sửa nhận diện tiếng Việt, chế độ mẫu câu đạt 61/61 câu đã có. **results/evaluation_before_language_fix.json** lưu lượt đo 55/61 trước đó và **results/fix_six_cases.json** đối chiếu sáu ca sửa cùng 55 ca hồi quy. Bộ câu hỏi và đáp án được giữ nguyên. Vì đã dùng bộ này để sửa lỗi, cần tập câu hỏi độc lập khi đánh giá khả năng khái quát.

Để cập nhật báo cáo Word từ kết quả đã lưu và xuất PDF trên Windows có Microsoft Word, chạy các lệnh sau.

~~~powershell
python -m pip install -r requirements-report.txt
python build_report.py
powershell -NoProfile -ExecutionPolicy Bypass -File export_report.ps1
~~~

**report/Bao_cao_Project4.docx** là bản chỉnh sửa được, **report/Bao_cao_Project4.pdf** là bản xem. **KICH_BAN_DEMO.md** hướng dẫn demo và các điểm cần giải thích khi bảo vệ. Phần còn chờ để hoàn tất thực nghiệm so sánh là API key và các lượt gọi model thật.
