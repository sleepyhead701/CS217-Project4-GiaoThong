# Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa

CS217 Project 4 Nhóm 3

Báo cáo thiết kế và thực nghiệm nội bộ. Ngày lập 11/11/2026. Mốc tri thức pháp luật 10/11/2026.

## 1 Mục tiêu và trạng thái sản phẩm

Hệ thống tiếp nhận một tình huống giao thông bằng tiếng Việt, tìm hành vi trong cơ sở tri thức, kiểm tra điều kiện áp dụng và trả chế tài kèm căn cứ cụ thể. Đầu vào có thể thiếu loại phương tiện, ngày xảy ra hoặc tình tiết làm thay đổi khung phạt. Các dữ kiện này được giữ ở trạng thái chưa biết để hỏi bổ sung.

Bản hiện tại có bộ dữ liệu 300 trường hợp, đồ thị tri thức, bộ luật IF–THEN, giao diện Streamlit và mã tích hợp OpenAI Responses API. Kiểm thử cục bộ đạt 56 bài, có 1 bài bỏ qua. Chế độ mẫu câu đạt 61/61 câu trong bộ đánh giá nội bộ. Các lượt OpenAI chưa có kết quả hoàn thành trong tệp thực nghiệm.

| Yêu cầu Project 4 | Bằng chứng hiện có | Trạng thái |
| --- | --- | --- |
| 300 lỗi và mức phạt | Excel và kết quả tải nguồn | Đã có trong phạm vi ghi trong bảng |
| Mô hình đồ thị tri thức | knowledge.py và GraphML | Đã cài đặt |
| LLM phân tích câu tự nhiên | llm.py và giao diện | Đã có mã và kiểm thử API giả lập |
| Hỏi đáp và trích dẫn | app.py và engine.py | Đã chạy cục bộ |
| So sánh các LLM | benchmark.py và 61 câu | 0/244 lượt model hoàn thành |
| Báo cáo và demo | Tài liệu này và kịch bản demo | Đã soạn theo kết quả hiện có |

Đề tài môn học ở trang 3–4 và đề cương CS217 ở phần thực hành, kiểm tra và đánh giá là hai tài liệu điều khiển yêu cầu. Rubric dành 30% cho mô hình tri thức, 30% cho mô hình bài toán và bộ suy diễn, 15% cho đặt vấn đề, 10% cho báo cáo và mã nguồn, 15% cho giới thiệu ứng dụng.

## 2 Miền tri thức và đối tượng sử dụng

Dữ liệu hiện hành tập trung vào 300 trường hợp tại Điều 6–19 Nghị định 168/2024/NĐ-CP và các sửa đổi liên quan đã đối chiếu ở Nghị định 238/2026/NĐ-CP. Chủ thể gồm người lái, người đi bộ và một số người tham gia giao thông khác. Mỗi dòng mô tả trường hợp đã chuẩn hóa ở cột điều kiện. Một điểm của nghị định có thể chứa nhiều hành vi và ngoại lệ.

Người dùng chính là người cần tra cứu một tình huống giao thông. Người quản trị tri thức cập nhật văn bản, bảng điều kiện, phiên bản và căn cứ. Nhóm phát triển dùng dữ liệu kiểm thử và vết suy diễn để kiểm tra việc đối sánh và lựa chọn quy tắc.

Đầu ra gồm kết luận có đủ căn cứ, yêu cầu bổ sung dữ kiện, loại quy tắc vì thuộc ngoại lệ, thông báo thiếu dữ liệu hoặc thiếu phiên bản theo ngày. Kết quả no_data diễn đạt giới hạn của bộ mẫu. Kết quả này không kết luận toàn bộ tình huống được pháp luật cho phép.

Một số nhánh chủ phương tiện trực tiếp điều khiển thuộc khoản 3 Điều 47 cần tra chế tài tại Điều 32. Bản hiện tại dẫn người dùng đến nhánh này. Corpus hiện có tập trung vào Điều 6–19, nên việc tính mức phạt cụ thể ở Điều 32 cần dữ liệu bổ sung.

## 3 Thu thập và kiểm tra dữ liệu pháp luật

Chương trình crawl_nguon.py tải các tệp từ cổng Chính phủ và Công báo. Với Nghị định 168, chương trình đọc hai phần PDF Công báo. Với Nghị định 238, chương trình đọc tệp DOCX đính kèm. Phần lịch sử sử dụng bản Công báo Nghị định 100 và bản ký Nghị định 123. Chương trình kiểm tra miền nguồn, định dạng tệp, cấu trúc điều khoản và các dẫn chiếu ghi trong bảng.

Cột điều kiện là phần biên tập để phục vụ suy diễn. Nguyên văn quy định nằm riêng ở cột U và W, còn URL nằm ở V và X. Tiền lưu bằng số nguyên đồng và ngày lưu dưới kiểu ngày. Việc gộp khoảng trắng do dàn trang giúp đối chiếu văn bản. Người đọc có thể mở nguồn để xem toàn bộ quy định.

| Thành phần dữ liệu | Phạm vi đã ghi nhận |
| --- | --- |
| Bảng hiện hành | 300 dòng có mã và căn cứ chính riêng |
| Sửa đổi NĐ238 | 23 dòng có dẫn chiếu sửa đổi |
| Đối chiếu NĐ100 và NĐ123 | Hai hành vi đèn tín hiệu, bốn phiên bản lịch sử |
| Lịch sử chở trẻ em | Hai trường hợp từ 01/01/2026 đến 14/08/2026 |
| Liên kết trong bảng | 322 siêu liên kết |
| Điều kiện ghép cần xác nhận | 238 quy tắc có mệnh đề confirm |

Lần tải lại nguồn lưu ở results/audit.json đối chiếu thành công 300 dòng và 6 phiên bản lịch sử. Đây là kiểm tra kỹ thuật giữa dữ liệu đã ghi và văn bản. Bộ câu hỏi và cách diễn giải vẫn cần được nhóm thẩm định, và chưa có người thẩm định pháp lý độc lập.

## 4 Biểu diễn và tổ chức tri thức

Đồ thị dùng NetworkX để lưu có hướng và xuất GraphML. Bản đã kiểm tra có 2374 nút, 3872 cạnh và 306 nút quy tắc theo phiên bản. Excel là nguồn dữ liệu có cấu trúc. GraphML là biểu diễn có thể mở độc lập. Bộ suy diễn dựng đồ thị từ cùng bảng khi khởi động.

| Loại nút | Thông tin chính |
| --- | --- |
| Cách diễn đạt | Cụm từ và dạng chuẩn hóa |
| Hành vi | Mã ổn định và tên hành vi |
| Quy tắc | Điều kiện, phạm vi và thời gian áp dụng |
| Điều kiện IF | Tên dữ kiện, giá trị cần kiểm tra, đơn vị |
| Chế tài | Khung tiền, cảnh cáo, điểm GPLX, bổ sung hoặc khắc phục |
| Điều khoản | Điểm, khoản, điều và văn bản |
| Văn bản | Tên văn bản và URL chính thức |
| Phương tiện và chủ thể | Loại xe và đối tượng áp dụng |

Cách diễn đạt nối đến hành vi bằng quan hệ ĐỐI_SÁNH. Hành vi có các trường hợp quy tắc. Quy tắc có cạnh YÊU_CẦU đến điều kiện và KẾT_LUẬN đến chế tài. Chế tài dẫn đến điều khoản bằng CĂN_CỨ, sau đó điều khoản dẫn đến văn bản. Đường đi này cho phép truy vết riêng căn cứ phạt tiền và căn cứ trừ điểm hoặc tước GPLX.

Ví dụ ô tô không chấp hành đèn tín hiệu tại phiên bản từ 01/01/2025 có nhánh phạt tiền 18–20 triệu đồng theo điểm b khoản 9 Điều 6 và nhánh trừ 4 điểm theo điểm b khoản 16 Điều 6 Nghị định 168. Khi hành vi gây tai nạn, bộ suy diễn chuyển sang quy tắc có căn cứ và chế tài khác. Câu hỏi phải xác định quan hệ gây tai nạn của chính hành vi.

Một hành vi có thể có nhiều quy tắc theo thời gian. Ngày được kiểm tra với biên bắt đầu và kết thúc của phiên bản. Thiếu phiên bản dẫn đến version_gap. Với 6 phiên bản lịch sử đã lưu, độ phủ lịch sử khác nhau giữa các hành vi.

## 5 Phân tích câu hỏi và bộ suy diễn

### 5.1 Dữ kiện và điều kiện

Dữ kiện boolean có ba trạng thái đúng, sai và chưa biết. Dữ kiện số dùng Decimal để giữ các ngưỡng như 0,25 và 0,251 hoặc 20 và 20,01. Một khoảng số ghi rõ hai biên đóng hoặc mở. Nhóm đơn vị thay thế được xét theo số đo thực tế đã cung cấp.

Các luật về đèn tín hiệu, tốc độ và nồng độ cồn có dữ kiện có kiểu để chọn nhánh. Phần còn lại gồm các mệnh đề xác nhận từ điều kiện chuẩn hóa trong Excel. Người dùng phải xác nhận các mệnh đề confirm trước khi luật tương ứng kết luận. Số 300 dòng thể hiện độ phủ tri thức đã lưu, còn mức độ hiểu tự động của từng trường hợp cần đo riêng.

### 5.2 Phân tích bằng LLM

OpenAI Responses API nhận câu hỏi, danh mục 300 hành vi và định nghĩa các trường dữ kiện. Model được yêu cầu trả JSON theo schema có cấu trúc. Mỗi hành vi và dữ kiện có đoạn quote lấy từ câu hỏi. Lớp kiểm tra xác nhận tên trường, mã hành vi, kiểu số, ngày và sự tồn tại của đoạn trích.

LLM cung cấp ứng viên và dữ kiện. Bộ suy diễn mở rộng các nhánh của cùng hành vi trước khi kiểm tra điều kiện. Khung tiền và căn cứ được lấy từ đồ thị. Ví dụ model chọn một mã ở nhóm tốc độ cao nhưng số đo cho thấy chỉ vượt 20 km/h, quy tắc về đúng ngưỡng vẫn quyết định kết luận.

Dữ kiện LLM mâu thuẫn với bộ phân tích mẫu câu được đưa ra xác nhận. Ngày nhận thông báo được phân biệt với ngày hành vi. Xe máy chưa rõ loại cần phân biệt mô tô và xe gắn máy. Tình huống không ai bị thương hoặc có va chạm chưa đủ để khẳng định chính hành vi gây hay không gây tai nạn. Đoạn trích và kiểu JSON hỗ trợ kiểm tra, còn tính đúng về nghĩa phải được đánh giá bằng model thật.

### 5.3 Trình tự suy diễn

```text
Nhận câu hỏi và dữ kiện người dùng đã xác nhận
Trích xuất dữ kiện theo mẫu câu
Nếu bật LLM thì kiểm tra và ghép phân tích đã lưu
Tìm hành vi trong đồ thị và mở rộng các nhánh liên quan
Lọc theo loại phương tiện
Chọn nhánh số đo hoặc quan hệ gây tai nạn
Chọn phiên bản theo ngày xảy ra
Kiểm tra chủ phương tiện và ngoại lệ
Kiểm tra điều kiện và mệnh đề cần xác nhận
Nếu thiếu dữ kiện thì hỏi bổ sung
Nếu thiếu quy tắc hoặc phiên bản thì báo trạng thái tương ứng
Nếu đủ điều kiện thì lấy chế tài và căn cứ qua đồ thị
Trả câu trả lời, URL và vết suy diễn
```

Đối sánh mẫu câu quét các cụm từ đã lưu. LLM nhận danh mục để xử lý cách diễn đạt tương đương. Chi phí mạng và lượng danh mục trong prompt cần được đo khi chạy thật. Bản hiện tại dùng đồ thị và luật kiểm tra điều kiện, với phân tích ngôn ngữ được LLM hỗ trợ.

## 6 Cài đặt và giao diện

| Tệp | Vai trò |
| --- | --- |
| knowledge.py | Đọc Excel, kiểm tra cấu trúc, dựng đồ thị |
| rules.py | Dữ kiện và các luật có kiểu |
| engine.py | Đối sánh và suy diễn theo dữ kiện, thời điểm |
| llm.py | Gọi API và kiểm tra kết quả trích xuất |
| app.py | Hỏi đáp, đồ thị, luật và hỏi bổ sung |
| crawl_nguon.py | Tải nguồn và đối chiếu |
| benchmark.py | Chạy và chấm năm cấu hình |
| audit_project.py | Kiểm tra dữ liệu, đáp án, nguồn và unittest |

Giao diện có ba tab hỏi đáp, đồ thị và bộ luật. Thanh bên chọn mẫu câu hoặc LLM kết hợp CSTT. Người dùng nhập key trong ô mật khẩu hoặc biến môi trường. Phân tích LLM được gọi khi bấm Tra cứu. Các lượt bổ sung dùng lại kết quả đã có trong phiên.

Ứng dụng hiển thị dữ kiện và đoạn câu hỏi liên quan. Khi API từ chối, quá thời gian hoặc trả sai cấu trúc, giao diện hiển thị lỗi để thử lại. Lỗi API không tạo câu trả lời mức phạt. Kiểm thử giao diện đã kiểm tra việc dùng lại phân tích và phục hồi sau lỗi.

## 7 Thiết kế thực nghiệm so sánh

### 7.1 Bộ câu hỏi đối chiếu

data/evaluation.json gồm 61 câu biên tập, trong đó 43 câu có đáp án chế tài. Đáp án được ghi riêng bằng hằng số, mã căn cứ và nguồn chính thức. Audit kiểm tra các đáp án chế tài với bảng nguồn. Chương trình thực nghiệm không đưa đáp án cho hệ thống trả lời.

| Nhóm câu hỏi | Số câu | Mẫu câu đạt toàn bộ tiêu chí |
| --- | --- | --- |
| Mốc hiệu lực và chuyển tiếp | 9 | 9 |
| Đèn tín hiệu | 4 | 4 |
| Ngưỡng tốc độ | 8 | 8 |
| Ngưỡng nồng độ cồn | 8 | 8 |
| Ngoại lệ | 4 | 4 |
| Hành vi khác | 6 | 6 |
| Thiếu dữ kiện | 10 | 10 |
| Phủ định và ngoài phạm vi | 5 | 5 |
| Thiếu phiên bản | 1 | 1 |
| Cách diễn đạt mới | 6 | 6 |

Có 55 câu regression và 6 câu challenge về cách diễn đạt mới. Đây là bộ đánh giá nội bộ do bên phát triển biên tập, có nhiều tình huống gần bộ kiểm thử trước đó. Kết quả không đại diện cho kiểm thử mù hoặc phân bố truy vấn thực tế. Cần giữ bản và mã kiểm tra khi mở rộng dữ liệu.

### 7.2 Các cấu hình

Năm cấu hình gồm mẫu câu và CSTT, hai model OpenAI trả lời độc lập, và cùng hai model kết hợp CSTT. Hai model mặc định là gpt-4.1-mini và gpt-5-mini. Có thể thay model bằng --models và dùng tệp kết quả mới.

LLM độc lập nhận câu hỏi cùng chỉ dẫn phạm vi, định dạng và danh sách URL nguồn để thống nhất cách ghi trích dẫn. Cấu hình này sử dụng tri thức của model. Cấu hình kết hợp nhận thêm danh mục hành vi để trích dữ kiện rồi sử dụng đồ thị và bộ luật. Tất cả được chấm trên cùng đáp án và không nhận bộ đáp án trong prompt.

### 7.3 Tiêu chí chấm và lưu vết

Tỷ lệ đạt toàn bộ yêu cầu tính trên tất cả câu. Một ca đạt khi đúng trạng thái, đúng chế tài, đúng tập trích dẫn, URL thuộc nguồn chính thức được chấp nhận và đủ trường cần hỏi. Chế tài gồm hình thức, hai biên tiền, điểm GPLX, thời hạn tước GPLX và đối tượng tịch thu.

Độ đúng chế tài tính trên 43 câu có đáp án chế tài. Độ đúng chính xác tập trích dẫn tính trên câu có căn cứ cần xuất. Precision và recall tính từ mã căn cứ chuẩn hóa. Nguồn đúng mã nhưng link sai vẫn bị đánh trượt ở tiêu chí toàn bộ. Câu cần hỏi hoặc từ chối mà trả mức phạt được ghi riêng.

Thời gian đo là thời gian thực hiện từng câu trong tiến trình, chưa bao gồm thao tác người dùng. Model thật có thêm thời gian mạng. Lỗi API được giữ trong kết quả và ảnh hưởng độ bao phủ. Trạng thái chưa chạy có metrics=null.

Kết quả lưu SHA-256 của câu hỏi, mã nguồn, Excel, phiên bản Python và tệp phụ thuộc. Kết quả được ghi sau từng câu bằng thay thế tệp tạm. Khi chạy tiếp, chương trình dùng lại lượt đã hoàn thành. Kết quả cũ với dữ liệu hoặc mã nguồn khác bị từ chối để tránh trộn phiên bản.

## 8 Kết quả và phân tích

### 8.1 Kiểm thử chức năng

Unittest phát hiện 57 bài, gồm 56 bài đạt, 0 bài thất bại, 0 bài lỗi và 1 bài bỏ qua. Bài bỏ qua yêu cầu OpenAI key và RUN_LLM_LIVE=1. Các bài LLM khác dùng API giả lập để kiểm tra hợp đồng dữ liệu, suy diễn và giao diện.

### 8.2 Kết quả theo cấu hình

| Cấu hình | Model | Hoàn thành | Đạt toàn bộ |
| --- | --- | --- | --- |
| Mẫu câu và CSTT | Cục bộ | 61/61 | 100,00% |
| LLM độc lập | gpt-4.1-mini | Chưa chạy | Chưa có kết quả |
| LLM độc lập | gpt-5-mini | Chưa chạy | Chưa có kết quả |
| LLM kết hợp CSTT | gpt-4.1-mini | Chưa chạy | Chưa có kết quả |
| LLM kết hợp CSTT | gpt-5-mini | Chưa chạy | Chưa có kết quả |

Mẫu câu đạt 61/61 câu, tương ứng 100,00%. Độ đúng chế tài là 100,00%. Độ đúng chính xác tập trích dẫn là 100,00%. Precision trích dẫn là 100,00%, recall là 100,00%. Số ca trả mức phạt ở câu cần hỏi hoặc từ chối là 0.

Chỉ số chế tài chấm trên các câu có đáp án chế tài; tập căn cứ và URL được đối chiếu riêng. Các tỷ lệ này thuộc bộ câu hỏi nội bộ và chưa chứng minh mức chính xác ngoài bộ này.

### 8.3 Phân tích lỗi và thay đổi

Toàn bộ 61 ca đã khớp đáp án sau khi sửa nhận diện ngôn ngữ. Các thay đổi xử lý từ đồng nghĩa về phương tiện và hành động lái, cách mô tả hiệu lệnh dừng, số tuổi và chiều cao bằng chữ, cùng câu đo chưa rõ đơn vị. Tệp results/fix_six_cases.json lưu đối chiếu trước và sau sửa.

Lượt trước đạt 55/61; lượt sau đạt 61/61. Đối chiếu cả 55 câu đã đạt cho thấy trạng thái, chế tài, mã trường hợp, tập căn cứ và URL, cùng dữ kiện cần hỏi đều được giữ đúng. Bộ câu hỏi và đáp án có cùng SHA-256 ở hai lượt.

- **EV044**. Câu đo không nêu đại lượng và chưa rõ đơn vị không khớp hành vi. Nhận diện ngữ cảnh đo chưa rõ đơn vị và hỏi bổ sung; chưa suy đoán hành vi hoặc mức phạt.
- **EV056**. Chưa nhận diện xế hộp, đèn bắt dừng và phủ định chẳng có tai nạn. Chuẩn hóa từ đồng nghĩa; nhận diện vượt hiệu lệnh dừng và phủ định tai nạn.
- **EV057**. Chưa nhận diện cầm lái chiếc xe hơi và đèn đã ra lệnh dừng. Chuẩn hóa hành động lái và mở rộng mẫu hiệu lệnh dừng; giữ kiểm tra phủ định.
- **EV058**. Chưa trích tốc độ từ kim đồng hồ chỉ và giới hạn từ biển cho phép. Trích hai tốc độ theo vai trò, tính chênh lệch bằng Decimal rồi chọn nhánh IF.
- **EV059**. Chưa nhận diện cầm lái xế hộp để xác định người lái ô tô. Chuẩn hóa hành động và loại xe; giữ phân tích khí thở, đơn vị và ngưỡng sẵn có.
- **EV061**. Chưa trích tuổi và chiều cao bằng chữ, phương tiện nhà mình và thiếu ghế an toàn. Chuyển số trong ngữ cảnh tuổi, chiều cao rõ ràng; nhận diện xe gia đình và thiết bị an toàn; xét phiên bản ngày 15/08/2026.

Bộ 61 câu đã tham gia quá trình sửa lỗi và được dùng làm kiểm thử hồi quy. Cần một bộ câu hỏi độc lập để đánh giá khả năng khái quát. Hiệu quả của LLM vẫn cần đo bằng model thật.

### 8.4 Trạng thái so sánh model

Nhóm chưa có API key ở lần lập báo cáo này nên các cấu hình OpenAI hiện chưa chạy. Chưa có cơ sở đưa thứ hạng model hoặc kết luận cấu hình kết hợp vượt model độc lập. Công cụ lưu kết quả từng câu để có thể kiểm tra lại.

## 9 Tính đúng và bảo trì

Kiểm tra dữ liệu gồm đủ 300 mã, căn cứ chính riêng, đủ nguyên văn và URL, bảng đúng phạm vi, không lỗi ô tính và GraphML khớp đồ thị lúc chạy. Lần tải lại nguồn đã hoàn thành. Bảng nguồn tập trung vào văn bản pháp luật phục vụ Project 4.

Khi cập nhật luật, cần lưu nguyên văn và nguồn, xác định điều kiện thay đổi, bổ sung phiên bản có thời gian rõ rồi dựng lại đồ thị. Tiếp theo chạy đối chiếu nguồn, unittest, bộ câu hỏi và cập nhật báo cáo. Đáp án kiểm thử cần rà soát khi văn bản thay đổi.

Phạm vi pháp luật chốt theo mốc dữ liệu. Lịch sử còn hạn chế và có 238 quy tắc chứa mệnh đề xác nhận. Nhiều hành vi độc lập cần tách câu. Tính đúng ngữ nghĩa của LLM và cách biên tập điều kiện cần thẩm định thêm bằng câu hỏi độc lập.

## 10 Tái lập và demo

Chạy trong thư mục Project4_GiaoThong bằng Python 3.12. requirements.txt dành cho ứng dụng. requirements-report.txt dành cho tạo báo cáo Word.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
python audit_project.py --crawl --tests
python benchmark.py --systems rules
```

Khi có key, cấu hình OPENAI_API_KEY trên máy rồi chạy các chế độ OpenAI trên tệp kết quả còn hợp lệ. Có thể dùng --limit để thử ít câu trong đường dẫn đầu ra riêng. Hai model mặc định có tổng 244 lượt API khi chạy đủ phần độc lập và kết hợp.

```powershell
python benchmark.py --systems rules direct hybrid
python -m pip install -r requirements-report.txt
python build_report.py
```

Nếu mã nguồn hoặc dữ liệu đổi, dùng --out cho lượt đo mới. Dùng --retry-errors khi cần chạy lại lượt lỗi API. Giữ tệp gốc để đối chiếu.

Demo gồm tra mức phạt và căn cứ, bổ sung dữ kiện, so sánh 14/08 và 15/08/2026, phân biệt ngày vi phạm và nhận thông báo, xem đồ thị, kiểm tra ngoại lệ và thiếu phiên bản. Khi chưa có key, giới thiệu phần LLM qua mã và kiểm thử hợp đồng, cùng trạng thái chưa có thực nghiệm thật.

## 11 Phần còn phụ thuộc đầu vào bên ngoài

Mã tích hợp, bộ câu hỏi, công cụ so sánh, kiểm tra nguồn, báo cáo và kịch bản demo đã được chuẩn bị. Phần còn chờ là key, chạy các cấu hình OpenAI, xem lỗi từng câu và cập nhật kết quả. Nhóm nên có người kiểm tra độc lập nhãn và căn cứ trước khi dùng làm kết luận chính thức.

## 12 Tài liệu và dữ liệu kiểm chứng

- Đề tài môn Các hệ cơ sở tri thức năm 2026, Project 4 trang 3–4. Tệp do học phần cung cấp.
- Đề cương CS217 năm 2025, phần thực hành và rubric. Tệp do học phần cung cấp.
- **168**. Nghị định 168/2024/NĐ-CP. [Văn bản chính thức](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm).
- **238**. Nghị định 238/2026/NĐ-CP. [Văn bản chính thức](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-238-2026-nd-cp-469913.htm).
- **100**. Nghị định 100/2019/NĐ-CP. [Văn bản chính thức](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-100-2019-nd-cp-30341/29262.htm).
- **123**. Nghị định 123/2021/NĐ-CP. [Văn bản chính thức](https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/01/nd-123_2021-12-28-1-.signed.pdf).
- **LTTATGT**. Luật Trật tự an toàn giao thông đường bộ. [Văn bản chính thức](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf).
- OpenAI Structured Outputs. [Tài liệu chính thức](https://developers.openai.com/api/docs/guides/structured-outputs).
- Model mặc định. [GPT 4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini) và [GPT 5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini).
- results/audit.json lưu kiểm tra nguồn và unittest. results/evaluation.json lưu từng câu. results/test_output.txt lưu nhật ký kiểm thử.

Mã SHA-256 bộ câu hỏi là a90718770bf60fee3d38f41892c506fa69e9912f8951b0a818969a4f2a34f0a5. Mã kết hợp phần cài đặt là 55352269043d916c4f767e6cc6b19e1e5192b17b413cf11f9bbdac712e090ac7. Hai mã xác định phiên bản của lượt đo.
