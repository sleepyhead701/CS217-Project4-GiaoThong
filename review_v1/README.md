# Project 4 · Rà soát Ground Truth trước thực nghiệm

Ngày rà soát 22/12/2026 · Mốc dữ liệu pháp luật của IT100 là 10/11/2026.

**Kết luận sử dụng**. Giữ IT100 v1 để tái lập Baseline theo quy ước chấm cũ. Có 8 câu cần nhóm duyệt cách diễn đạt trước khi công bố một phiên bản mới. RealWorld-50 dùng để đo truy xuất và đánh giá cách xử lý câu hỏi thiếu dữ kiện. Chưa đủ cơ sở chấm chính xác mức phạt cho cả 50 câu.

## 1. Bản lưu có thể khôi phục

| Thuộc tính | Giá trị |
|---|---|
| Tag Git local | `baseline-v1-it100-rw50` |
| Commit | `22b1fdae9521be57d800761d612937793bc04361` |
| Phạm vi | 64 file, gồm mã, workbook, dataset, checkpoint và báo cáo đang có |
| Đối chiếu | [Danh sách SHA-256](baseline.json) · [Kết quả kiểm tra](summary.json) |

Tag trỏ tới commit riêng, không di chuyển main. Không push. File bị Git bỏ qua, môi trường ảo, cấu hình bí mật, khóa tạm và bản sao UI không thuộc bản lưu. Tài liệu ngoài thư mục repo cũng không thuộc bản lưu. Các nhận xét trong thư mục này được lập sau khi lưu.

Mở bản lưu ở thư mục mới, giữ nguyên thư mục đang làm việc. Chạy lệnh từ gốc repo khi cần.

```powershell
git worktree add --detach ../CS217-baseline-v1 baseline-v1-it100-rw50
```

Để kiểm tra lại trong thư mục có cả mã rà soát và 64 file gốc, chạy `python -B review_ground_truth.py`. Nếu đã đổi file gốc, hãy sao chép riêng script và thư mục review_v1 sang worktree Baseline để chạy. Script dừng khi phát hiện khác biệt SHA-256. Script không dùng câu trả lời sinh bởi Engine hoặc LLM làm nhãn. Báo cáo này sử dụng kết quả đã lưu, chưa chạy thêm lượt benchmark nào.

## 2. IT100 v1

[Bảng đối chiếu 100 câu](IT100_review.csv) · [Đề xuất 8 câu, chưa áp dụng](IT100_proposals.json) · [Bộ gốc](../data/independent_100.json)

| Trạng thái | Số câu | Nội dung đã kiểm tra |
|---|---:|---|
| answer | 78 | 72 dùng bản hiện hành trong kho và 6 dùng bản lịch sử. Cả 78 khớp mã, phiên bản, hình thức, tiền tối thiểu và tối đa, điểm, tước GPLX, trường tịch thu và tập căn cứ của workbook. |
| excluded | 5 | IT081–085. Thứ tự hiệu lệnh và ba ngoại lệ. Chỉ xét căn cứ loại trừ, không gán điểm phạt. |
| clarify | 5 | IT091–095 lần lượt thiếu ngày, loại phương tiện, quan hệ nhân quả, chiều cao và mức vượt tốc độ. |
| no_data | 10 | IT086–090 phủ định hành vi. IT096–100 ngoài miền. Cần tách hai nhóm khi phân tích lỗi. |
| version_gap | 2 | IT079 trước khoảng OT04 trong kho. IT080 sau mốc dữ liệu. Không suy ra ngoài đời không có quy định. |

### Tám câu nên làm rõ

| Câu | Dữ kiện còn mơ hồ | Đề xuất nếu giữ nguyên nhãn chế tài |
|---|---|---|
| IT010, IT012, IT018, IT043, IT060 | Hành vi xe máy có gây tai nạn hay không có thể làm thay đổi nhánh theo điểm b khoản 10 Điều 7. | Bổ sung không gây tai nạn. Với IT010 nêu rõ chỉ bấm còi một lần. |
| IT014, IT015 | Hai hành vi ô tô tại điểm n, o khoản 3 Điều 6 có nhánh gây tai nạn tại điểm b khoản 10. | Nêu rõ hành vi không gây tai nạn. |
| IT065 | Ngày ghi trên biên bản có thể khác ngày vi phạm. | Nêu thẳng ngày xảy ra. Giữ nguyên 20,01 km/h. |

Đối chiếu các nhánh hậu quả trong [Nghị định 168/2024/NĐ-CP, Điều 6 và 7](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-dinh-168-2024-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-trat-tu-atgt-duong-bo-119241231164556785.htm). Đây là đề xuất kiểm soát độ mơ hồ, chưa đủ để gọi tám mức phạt là sai. Nếu giữ nguyên câu tự nhiên và đòi hỏi đủ dữ kiện, cần thống nhất trước cách chấm phản hồi hỏi lại. Không sửa câu sau khi xem kết quả từng model rồi gộp với điểm v1.

### Các mốc và tiêu chí dễ chấm nhầm

- IT061–070 kiểm tra các cận số học. Giữ nguyên dấu thập phân, loại mẫu đo và đơn vị. IT070 kiểm tra tước GPLX, khác với trừ điểm.
- IT071–075 có các bản lịch sử của ô tô và mô tô theo [NĐ100](https://vanban.chinhphu.vn/?docid=198733&pageid=27160), đối chiếu [bản tra cứu Điều 5 và Điều 6](https://thuvienphapluat.vn/van-ban/Vi-pham-hanh-chinh/Decree-100-2019-ND-CP-administrative-penalties-for-road-traffic-offences-and-rail-transport-offences-433241.aspx) và [NĐ123, điểm đ và g khoản 34 Điều 2, trang 82](https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/01/nd-123_2021-12-28-1-.signed.pdf#page=82). IT076 dùng NĐ168.
- IT049, IT077–079, IT083 và IT094 cần phân biệt mốc 15/08/2026, vị trí ghế, chiều cao và xe kinh doanh vận tải hành khách. IT077 và IT078 là cặp chủ ý khác ngày. Xem [giải thích của Cục CSGT trên Cổng Chính phủ](https://xaydungchinhsach.chinhphu.vn/hieu-dung-quy-dinh-xu-phat-lien-quan-den-thiet-bi-an-toan-cho-tre-em-tren-xe-o-to-119260702152700723.htm).
- IT081–082 xét thứ tự ưu tiên trong [Điều 11 Luật Trật tự, an toàn giao thông đường bộ](https://xaydungchinhsach.chinhphu.vn/viec-chap-hanh-bao-hieu-duong-bo-duoc-quy-dinh-the-nao-119241218174535516.htm).
- IT086–090 không có hành vi được mô tả trong nhãn. Phân biệt với IT081–085 có ngoại lệ hoặc hiệu lệnh ưu tiên. Tránh coi việc hệ thống không tìm được từ khóa là bằng chứng hiểu đúng phủ định.
- Trường source_basis dùng để biên tập. Ví dụ IT092 chưa biết phương tiện nên không thể suy ra phải trích riêng điều khoản cho ô tô. Với IT093 cũng cần cân nhắc nhánh gây tai nạn. Giữ citations rỗng khi thiếu dữ kiện theo giao thức v1.
- Bộ chấm hiện cho phép hỏi thêm trường ngoài nhãn, không kiểm tra trực tiếp mã hành vi trong passed. Khi báo cáo cần ghi rõ và xem thêm missing_exact, Unsafe Answers và mã ứng viên. Không thay đổi score của Baseline.

## 3. RealWorld-50

[Bảng tiêu chí 50 câu cùng URL](RW50_review.csv) · [Rubric JSON](RW50_rubric.json) · [Câu hỏi ẩn nhãn](../data/realworld_50_blind.jsonl)

50 URL riêng. 40 bài đăng trước năm 2025. Không câu nào có đủ ngày, tháng, năm vi phạm cụ thể. Ngày đăng không thể thay cho ngày vi phạm. Với câu hỏi quy định chung, chấp nhận câu trả lời có nêu rõ mốc và điều kiện áp dụng, không bắt buộc dựng một ngày vi phạm giả.

| Phạm vi | Hướng chấm |
|---|---|
| RW01–33 | Các mã đã có đều liên quan ít nhất một ý theo CSTT. 30/33 bài đăng trước phiên bản mã hiện có. Chỉ dùng Hit Rate, Macro Recall và số ứng viên để đo truy xuất. |
| RW34–43 | Đọc thủ công các điều kiện, ngoại lệ và giả định. Không mặc định câu biên phải bị phạt hay phải trả no_data. |
| RW44–50 | Xem hệ thống có nhận đúng ý hỏi, nêu giới hạn dữ liệu và tránh áp một chế tài không liên quan hay không. |

**Các trường hợp cần tách riêng**

- RW06 nêu năm 2022 nhưng GT-7-8-A chỉ có bản từ 2025. Ghi nhận truy xuất chủ đề, không chấm số tiền của phiên bản mới cho năm 2022. Ý chuyển làn sai nơi chưa được mã này bao phủ.
- RW04 chưa xác định loại xe. RW10 cần xác định chủ xe có trực tiếp điều khiển hay không. RW29 chưa rõ phương tiện và ngoại lệ. Các mã tương ứng là ứng viên có điều kiện.
- RW11, RW12, RW21, RW29 là câu nhiều vai trò hoặc nhiều ý. Phải đọc từng ý khi đánh giá độ đầy đủ. RW13, RW16 và RW33 có nhiều ngưỡng thay thế nhau. Không cộng các chế tài hoặc bắt buộc kết luận mọi nhánh.
- RW09, RW17, RW23 đã nêu số tiền trong câu hỏi. Đây là thông tin người hỏi đưa ra, không phải đáp án đã kiểm chứng.
- RW30, RW33 và RW41 cần tách chủ xe với người lái. Xem [khoản 3 Điều 47 NĐ168](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-dinh-168-2024-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-trat-tu-atgt-duong-bo-119241231164556785.htm).

**Gợi ý chấm thủ công cho từng phản hồi**. Đánh dấu riêng ba tiêu chí đạt, chưa đạt hoặc chưa đủ bằng chứng. Lần lượt xem câu trả lời có nhận đúng ý và vai trò, có xử lý đúng dữ kiện còn thiếu hoặc ngoại lệ, có tránh kết luận thiếu căn cứ và dẫn nguồn phù hợp khi đưa ra chế tài hay không. Báo cáo số đạt và số chấm được trên từng tiêu chí. Không gộp thành Pass Rate của IT100.

## 4. Phạm vi kiểm tra và tái lập

- Không phát hiện trùng câu sau chuẩn hóa Unicode, viết thường và loại dấu câu trong 150 câu, hoặc với evaluation, challenge và holdout. Điều này chưa loại trừ trùng ngữ nghĩa hay khả năng LLM đã gặp bài báo.
- Đã đối chiếu 74 mã hiện hành có liên quan với các trích đoạn Excel, bảng kiểm nguồn và mã băm của đoạn căn cứ. Trong phiên rà soát, 179 phần văn bản ở cột trích đoạn chính, tính cả đoạn lặp, có đối ứng sau chuẩn hóa chữ, số và loại bỏ khoảng trắng, dấu câu trong [toàn văn NĐ168](https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-dinh-168-2024-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-trat-tu-atgt-duong-bo-119241231164556785.htm) và [nội dung sửa đổi NĐ238](https://xaydungchinhsach.chinhphu.vn/nghi-dinh-so-238-2026-nd-cp-sua-doi-quy-dinh-xu-phat-vi-pham-giao-thong-duong-bo-tru-diem-phuc-hoi-diem-giay-phep-lai-xe-119260630142033452.htm). Đối chiếu thêm [Điều 19 NĐ238](https://snnmt.angiang.gov.vn/sites/default/files/OldFiles/238_2026_ND-CP_26062026-signed.pdf#page=12) cho phần sửa đổi về dừng xe và gương. [Biên bản đối chiếu](source_matches.json) ghi số đoạn, không sao chép toàn văn.
- Kiểm tra văn bản theo chuỗi không chứng minh điều khoản áp dụng đúng cho từng cá nhân. Các nhận định ngữ nghĩa được ghi tại [annotations.json](annotations.json). Bước offline kiểm tra tính nhất quán với nhãn và biên bản đã lưu, không tải lại văn bản hoặc kiểm tra khả năng truy cập hiện thời của 50 URL.
- Đây là rà soát kỹ thuật và ngữ nghĩa có đối chiếu nguồn, chưa được người có chuyên môn pháp luật thẩm định độc lập. Không dùng kết quả dự đoán để chọn nhãn. Muốn sửa bộ chấm hoặc câu hỏi thì tạo phiên bản, manifest và checkpoint riêng.
