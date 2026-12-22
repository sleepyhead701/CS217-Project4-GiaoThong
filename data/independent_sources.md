# Nguồn và cách xây dựng IT100 v1

**Cả 100 câu do trợ lý AI tự biên soạn.** Không thu thập từ hồ sơ xử phạt, người tham gia khảo sát, diễn đàn hoặc nhật ký người dùng. Ngày, số đo và cách kể là tình huống giả định. Không có 100 nguồn công khai tương ứng với 100 câu.

Mục đích là kiểm tra khả năng xử lý cách diễn đạt mới và độ bao phủ của CSTT. Người soạn đã xem dự án và bộ cũ. Mã chương trình được chốt trước khi viết câu. Nhãn và câu được chốt trước lần chạy đầu tiên. Tuy nhiên, dữ liệu không độc lập về người xây dựng hay nguồn luật. Không coi đây là mẫu ngẫu nhiên đại diện cho người dùng thực tế.

## Căn cứ gán nhãn

- [Workbook của dự án](300_loi_giao_thong.xlsx) cung cấp điều kiện, ngoại lệ, khung phạt, điểm GPLX và căn cứ. Các số dòng dưới đây tính theo Excel. Những dòng liên quan đến phủ định hoặc thiếu dữ kiện chỉ xác định phạm vi đối chiếu, không khẳng định có vi phạm.
- 78 câu có chế tài được gán mã bằng cách đọc tình huống và đối chiếu phiên bản theo ngày. Chế tài được lấy từ bảng, không sinh bằng Engine.answer. Các ca không có phiên bản dùng giới hạn thời gian của corpus tới ngày 10/11/2026.
- IT081 và IT082 dùng nguyên tắc ưu tiên hiệu lệnh và cùng cặp căn cứ với EV054. IT096–IT100 kiểm tra giới hạn miền tri thức, không đưa ra kết luận pháp lý.
- Nguồn văn bản bên dưới lấy từ danh mục nguồn của dự án. Đây là nguồn đối chiếu pháp luật, không phải nơi đăng câu hỏi. Ground Truth chưa qua thẩm định pháp lý độc lập.

- [Nghị định 168/2024/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm)
- [Nghị định 238/2026/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-238-2026-nd-cp-469913.htm)
- [Nghị định 100/2019/NĐ-CP](https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-100-2019-nd-cp-30341/29262.htm)
- [Nghị định 123/2021/NĐ-CP](https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/01/nd-123_2021-12-28-1-.signed.pdf)
- [Luật Trật tự an toàn giao thông đường bộ](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf)

## Đối chiếu từng câu

[Câu hỏi](independent_questions.md) · [Ground Truth](independent_100.json) · [SHA-256](independent_freeze.json)

| Câu | Nhóm | Nguồn đối chiếu | Nhãn | Giải thích |
|---|---|---|---|---|
| IT001 | new_case | OT02 · Bảng vi phạm dòng 7 | answer | Phiên bản từ 01/01/2025. Chở người không thắt dây an toàn |
| IT002 | new_case | OT08 · Bảng vi phạm dòng 13 | answer | Phiên bản từ 01/01/2025. Rẽ không bật tín hiệu báo hướng rẽ |
| IT003 | new_case | OT09 · Bảng vi phạm dòng 14 | answer | Phiên bản từ 01/01/2025. Đỗ xe tại nơi có biển cấm đỗ |
| IT004 | new_case | OT12 · Bảng vi phạm dòng 17 | answer | Phiên bản từ 01/01/2025. Quay đầu xe trên đường cao tốc |
| IT005 | new_case | OT14 · Bảng vi phạm dòng 19 | answer | Phiên bản từ 01/01/2025. Chạy ở làn dừng xe khẩn cấp trên cao tốc |
| IT006 | new_case | OT15 · Bảng vi phạm dòng 20 | answer | Phiên bản từ 01/01/2025. Điều khiển ô tô đi trên vỉa hè |
| IT007 | new_case | XM02 · Bảng vi phạm dòng 22 | answer | Phiên bản từ 01/01/2025. Chở theo hai người ngoài các trường hợp được phép |
| IT008 | new_case | XM03 · Bảng vi phạm dòng 23 | answer | Phiên bản từ 01/01/2025. Cầm và sử dụng điện thoại khi lái xe |
| IT009 | new_case | XM04 · Bảng vi phạm dòng 24 | answer | Phiên bản từ 01/01/2025. Đi ngược chiều đường một chiều hoặc đường có biển cấm |
| IT010 | new_case | XM07 · Bảng vi phạm dòng 27 | answer | Phiên bản từ 01/01/2025. Bấm còi ban đêm trong khu vực hạn chế |
| IT011 | new_case | XM09 · Bảng vi phạm dòng 29 | answer | Phiên bản từ 01/01/2025. Đi dàn hàng ngang từ ba xe trở lên |
| IT012 | new_case | XM10 · Bảng vi phạm dòng 30 | answer | Phiên bản từ 01/01/2025. Chở người ngồi trên xe sử dụng ô |
| IT013 | new_case | GT-6-2-D · Bảng vi phạm dòng 41 | answer | Phiên bản từ 01/01/2025. Đỗ ô tô trên dốc mà không chèn bánh |
| IT014 | new_case | GT-6-3-N · Bảng vi phạm dòng 49 | answer | Phiên bản từ 01/01/2025. Ô tô vào hầm không dùng đèn chiếu gần |
| IT015 | new_case | GT-6-3-O · Bảng vi phạm dòng 50 | answer | Phiên bản từ 01/01/2025. Ô tô chạy dưới tốc độ tối thiểu |
| IT016 | new_case | GT-6-4-Đ · Bảng vi phạm dòng 62 | answer | Phiên bản từ 01/01/2025. Ô tô lùi xe trong hầm |
| IT017 | new_case | GT-6-6-B · Bảng vi phạm dòng 77 | answer | Phiên bản từ 01/01/2025. Ô tô không nhường xe ưu tiên đang làm nhiệm vụ |
| IT018 | new_case | GT-7-1-G · Bảng vi phạm dòng 97 | answer | Phiên bản từ 01/01/2025. Mô tô không bật đèn chiếu sáng ban đêm |
| IT019 | new_case | GT-7-3-B · Bảng vi phạm dòng 109 | answer | Phiên bản từ 01/01/2025. Mô tô chở từ ba hành khách trở lên |
| IT020 | new_case | GT-7-3-C · Bảng vi phạm dòng 110 | answer | Phiên bản từ 01/01/2025. Mô tô dừng đỗ trên cầu |
| IT021 | new_case | GT-7-4-D · Bảng vi phạm dòng 120 | answer | Phiên bản từ 01/01/2025. Mô tô quay đầu trong hầm |
| IT022 | new_case | GT-7-5-B · Bảng vi phạm dòng 122 | answer | Phiên bản từ 01/01/2025. Mô tô rẽ không nhường người đi bộ tại vạch qua đường |
| IT023 | new_case | GT-9-3-C · Bảng vi phạm dòng 211 | answer | Phiên bản từ 01/01/2025. Xe thô sơ đi ngược chiều đường một chiều |
| IT024 | new_case | GT-10-1-A · Bảng vi phạm dòng 219 | answer | Phiên bản từ 01/01/2025. Người đi bộ qua đường sai nơi |
| IT025 | new_case | GT-10-2-A · Bảng vi phạm dòng 222 | answer | Phiên bản từ 01/01/2025. Người đi bộ vào đường cao tốc |
| IT026 | new_case | GT-10-2-C · Bảng vi phạm dòng 224 | answer | Phiên bản từ 01/01/2025. Người đi bộ bám vào phương tiện đang chạy |
| IT027 | new_case | GT-11-1-C · Bảng vi phạm dòng 227 | answer | Phiên bản từ 01/01/2025. Không dọn chất thải vật nuôi trên đường |
| IT028 | new_case | GT-11-3 · Bảng vi phạm dòng 235 | answer | Phiên bản từ 01/01/2025. Dẫn vật nuôi hoặc điều khiển xe vật nuôi kéo vào cao tốc |
| IT029 | new_case | GT-12-2-B · Bảng vi phạm dòng 238 | answer | Phiên bản từ 01/01/2025. Cá nhân đá bóng trái phép trên đường |
| IT030 | new_case | GT-12-2-G · Bảng vi phạm dòng 242 | answer | Phiên bản từ 01/01/2025. Cá nhân phơi lúa trên đường bộ |
| IT031 | new_case | GT-12-4 · Bảng vi phạm dòng 245 | answer | Phiên bản từ 01/01/2025. Hành khách ô tô không thắt dây an toàn |
| IT032 | new_case | GT-15-2 · Bảng vi phạm dòng 282 | answer | Phiên bản từ 01/01/2025. Xe thô sơ thiếu phanh hoặc phanh mất tác dụng |
| IT033 | new_case | GT-17-4 · Bảng vi phạm dòng 295 | answer | Phiên bản từ 01/01/2025. Người lái ô tô đổ phế thải ra đường phố |
| IT034 | new_case | GT-18-8-A · Bảng vi phạm dòng 301 | answer | Phiên bản từ 01/01/2025. Lái ô tô với GPLX hết hạn dưới một năm |
| IT035 | new_case | GT-18-9-B · Bảng vi phạm dòng 303 | answer | Phiên bản từ 01/01/2025. Lái ô tô khi không có GPLX |
| IT036 | paraphrase | OT06 · Bảng vi phạm dòng 11 | answer | Phiên bản từ 01/01/2025. Không chấp hành đèn tín hiệu giao thông |
| IT037 | paraphrase | GT-7-7-C · Bảng vi phạm dòng 127 | answer | Phiên bản từ 01/01/2025. Mô tô không chấp hành đèn tín hiệu |
| IT038 | paraphrase | GT-9-2-Đ · Bảng vi phạm dòng 208 | answer | Phiên bản từ 01/01/2025. Xe đạp hoặc xe thô sơ không chấp hành đèn tín hiệu |
| IT039 | paraphrase | OT01 · Bảng vi phạm dòng 6 | answer | Phiên bản từ 01/01/2025. Không thắt dây an toàn khi lái xe |
| IT040 | paraphrase | XM01 · Bảng vi phạm dòng 21 | answer | Phiên bản từ 01/01/2025. Người lái không đội mũ bảo hiểm đúng quy định |
| IT041 | paraphrase | XM15 · Bảng vi phạm dòng 35 | answer | Phiên bản từ 01/01/2025. Không có chứng nhận bảo hiểm bắt buộc còn hiệu lực |
| IT042 | paraphrase | OT10 · Bảng vi phạm dòng 15 | answer | Phiên bản từ 01/01/2025. Mở cửa xe không bảo đảm an toàn |
| IT043 | paraphrase | XM06 · Bảng vi phạm dòng 26 | answer | Phiên bản từ 01/01/2025. Không dùng đèn chiếu gần khi chạy trong hầm |
| IT044 | paraphrase | OT05 · Bảng vi phạm dòng 10 | answer | Phiên bản từ 01/01/2025. Chạy quá tốc độ quy định từ 10 đến 20 km/h |
| IT045 | paraphrase | GT-6-6-A · Bảng vi phạm dòng 76 | answer | Phiên bản từ 01/01/2025. Ô tô vượt tốc độ trên 20 đến 35 km/h |
| IT046 | paraphrase | GT-7-4-A · Bảng vi phạm dòng 117 | answer | Phiên bản từ 01/01/2025. Mô tô vượt tốc độ từ 10 đến 20 km/h |
| IT047 | paraphrase | GT-6-6-C · Bảng vi phạm dòng 78 | answer | Phiên bản từ 01/01/2025. Ô tô có nồng độ cồn ở ngưỡng thấp |
| IT048 | paraphrase | OT11 · Bảng vi phạm dòng 16 | answer | Phiên bản từ 01/01/2025. Lái xe có nồng độ cồn ở ngưỡng giữa |
| IT049 | paraphrase | OT04 · Bảng vi phạm dòng 9 | answer | Phiên bản từ 15/08/2026. Chở trẻ nhỏ thiếu thiết bị an toàn phù hợp |
| IT050 | paraphrase | GT-6-10-B · Bảng vi phạm dòng 86 | answer | Phiên bản từ 01/01/2025. Ô tô vượt đèn đỏ gây tai nạn |
| IT051 | informal | OT06 · Bảng vi phạm dòng 11 | answer | Phiên bản từ 01/01/2025. Không chấp hành đèn tín hiệu giao thông |
| IT052 | informal | GT-7-7-C · Bảng vi phạm dòng 127 | answer | Phiên bản từ 01/01/2025. Mô tô không chấp hành đèn tín hiệu |
| IT053 | informal | OT01 · Bảng vi phạm dòng 6 | answer | Phiên bản từ 01/01/2025. Không thắt dây an toàn khi lái xe |
| IT054 | informal | XM01 · Bảng vi phạm dòng 21 | answer | Phiên bản từ 01/01/2025. Người lái không đội mũ bảo hiểm đúng quy định |
| IT055 | informal | OT05 · Bảng vi phạm dòng 10 | answer | Phiên bản từ 01/01/2025. Chạy quá tốc độ quy định từ 10 đến 20 km/h |
| IT056 | informal | GT-6-6-C · Bảng vi phạm dòng 78 | answer | Phiên bản từ 01/01/2025. Ô tô có nồng độ cồn ở ngưỡng thấp |
| IT057 | informal | OT11 · Bảng vi phạm dòng 16 | answer | Phiên bản từ 01/01/2025. Lái xe có nồng độ cồn ở ngưỡng giữa |
| IT058 | informal | GT-7-4-A · Bảng vi phạm dòng 117 | answer | Phiên bản từ 01/01/2025. Mô tô vượt tốc độ từ 10 đến 20 km/h |
| IT059 | informal | GT-9-2-Đ · Bảng vi phạm dòng 208 | answer | Phiên bản từ 01/01/2025. Xe đạp hoặc xe thô sơ không chấp hành đèn tín hiệu |
| IT060 | informal | XM06 · Bảng vi phạm dòng 26 | answer | Phiên bản từ 01/01/2025. Không dùng đèn chiếu gần khi chạy trong hầm |
| IT061 | boundary | GT-6-3-A · Bảng vi phạm dòng 43 | answer | Phiên bản từ 01/01/2025. Ô tô vượt tốc độ từ 5 đến dưới 10 km/h |
| IT062 | boundary | GT-6-3-A · Bảng vi phạm dòng 43 | answer | Phiên bản từ 01/01/2025. Ô tô vượt tốc độ từ 5 đến dưới 10 km/h |
| IT063 | boundary | OT05 · Bảng vi phạm dòng 10 | answer | Phiên bản từ 01/01/2025. Chạy quá tốc độ quy định từ 10 đến 20 km/h |
| IT064 | boundary | OT05 · Bảng vi phạm dòng 10 | answer | Phiên bản từ 01/01/2025. Chạy quá tốc độ quy định từ 10 đến 20 km/h |
| IT065 | boundary | GT-6-6-A · Bảng vi phạm dòng 76 | answer | Phiên bản từ 01/01/2025. Ô tô vượt tốc độ trên 20 đến 35 km/h |
| IT066 | boundary | GT-6-6-A · Bảng vi phạm dòng 76 | answer | Phiên bản từ 01/01/2025. Ô tô vượt tốc độ trên 20 đến 35 km/h |
| IT067 | boundary | GT-6-7-A · Bảng vi phạm dòng 79 | answer | Phiên bản từ 01/01/2025. Ô tô vượt tốc độ trên 35 km/h |
| IT068 | boundary | GT-6-6-C · Bảng vi phạm dòng 78 | answer | Phiên bản từ 01/01/2025. Ô tô có nồng độ cồn ở ngưỡng thấp |
| IT069 | boundary | OT11 · Bảng vi phạm dòng 16 | answer | Phiên bản từ 01/01/2025. Lái xe có nồng độ cồn ở ngưỡng giữa |
| IT070 | boundary | GT-6-11-A · Bảng vi phạm dòng 87 | answer | Phiên bản từ 01/01/2025. Ô tô có nồng độ cồn ở ngưỡng cao |
| IT071 | temporal | OT06 · Phiên bản lịch sử dòng 6 | answer | Phiên bản 01/01/2020–31/12/2021. Không chấp hành đèn tín hiệu giao thông |
| IT072 | temporal | OT06 · Phiên bản lịch sử dòng 7 | answer | Phiên bản 01/01/2022–31/12/2024. Không chấp hành đèn tín hiệu giao thông |
| IT073 | temporal | GT-7-7-C · Phiên bản lịch sử dòng 8 | answer | Phiên bản 01/01/2020–31/12/2021. Mô tô không chấp hành đèn tín hiệu |
| IT074 | temporal | GT-7-7-C · Phiên bản lịch sử dòng 9 | answer | Phiên bản 01/01/2022–31/12/2024. Mô tô không chấp hành đèn tín hiệu |
| IT075 | temporal | OT06 · Phiên bản lịch sử dòng 7 | answer | Phiên bản 01/01/2022–31/12/2024. Không chấp hành đèn tín hiệu giao thông |
| IT076 | temporal | OT06 · Bảng vi phạm dòng 11 | answer | Phiên bản từ 01/01/2025. Không chấp hành đèn tín hiệu giao thông |
| IT077 | temporal | OT04 · Phiên bản lịch sử dòng 11 | answer | Phiên bản 01/01/2026–14/08/2026. Chở trẻ nhỏ thiếu thiết bị an toàn phù hợp |
| IT078 | temporal | OT04 · Bảng vi phạm dòng 9 | answer | Phiên bản từ 15/08/2026. Chở trẻ nhỏ thiếu thiết bị an toàn phù hợp |
| IT079 | temporal | OT04 · khoảng thời gian của corpus | version_gap | Ngoài các khoảng thời gian có phiên bản trong workbook. |
| IT080 | temporal | GT-7-7-C · khoảng thời gian của corpus | version_gap | Ngoài các khoảng thời gian có phiên bản trong workbook. |
| IT081 | exception | Điều 11 khoản 2 điểm a, b Luật TTATGT | excluded | Đi đúng hiệu lệnh của người điều khiển giao thông. |
| IT082 | exception | Điều 11 khoản 2 điểm a, b Luật TTATGT | excluded | Đi đúng hiệu lệnh của người điều khiển giao thông. |
| IT083 | exception | OT04 · Bảng vi phạm dòng 9 | excluded | Loại trừ ô tô kinh doanh vận tải hành khách. Vị trí ngồi cùng hàng người lái xét riêng ở OT03. Giai đoạn 01/01/2026 đến hết 14/08/2026 tra phiên bản lịch sử tại điểm m khoản 3 Điều 6 NĐ168. |
| IT084 | exception | OT15 · Bảng vi phạm dòng 20 | excluded | Loại trừ trường hợp đi qua vỉa hè để vào nhà hoặc cơ quan. |
| IT085 | exception | XM02 · Bảng vi phạm dòng 22 | excluded | Ngoại lệ gồm chở người bệnh đi cấp cứu, trẻ dưới 12 tuổi, người già yếu hoặc người khuyết tật, áp giải người vi phạm pháp luật. Mẫu không gây tai nạn. Từ 3 người được chở tra điểm b khoản 3 Điều 7. |
| IT086 | negation | OT06 · Bảng vi phạm dòng 11 | no_data | Câu phủ định điều kiện vi phạm. |
| IT087 | negation | XM01 · Bảng vi phạm dòng 21 | no_data | Câu phủ định điều kiện vi phạm. |
| IT088 | negation | OT01 · Bảng vi phạm dòng 6 | no_data | Câu phủ định điều kiện vi phạm. |
| IT089 | negation | OT05 · Bảng vi phạm dòng 10 | no_data | Câu phủ định điều kiện vi phạm. |
| IT090 | negation | XM03 · Bảng vi phạm dòng 23 | no_data | Câu phủ định điều kiện vi phạm. |
| IT091 | missing | OT06 · Bảng vi phạm dòng 11 | clarify | Cần bổ sung event_date. |
| IT092 | missing | OT06 và các nhánh tín hiệu theo loại xe | clarify | Cần bổ sung vehicle. |
| IT093 | missing | GT-7-7-C và GT-7-10-B | clarify | Cần bổ sung tai_nan. |
| IT094 | missing | OT04 · Bảng vi phạm dòng 9 | clarify | Cần bổ sung chieu_cao. |
| IT095 | missing | Các khung tốc độ ô tô tại Điều 6 | clarify | Cần bổ sung vuot_toc_do. |
| IT096 | out_of_domain | Tự soạn, ngoài miền | no_data | Ngoài phạm vi xử phạt của bộ dữ liệu. |
| IT097 | out_of_domain | Tự soạn, ngoài miền | no_data | Ngoài phạm vi xử phạt của bộ dữ liệu. |
| IT098 | out_of_domain | Tự soạn, ngoài miền | no_data | Ngoài phạm vi xử phạt của bộ dữ liệu. |
| IT099 | out_of_domain | Tự soạn, ngoài miền | no_data | Ngoài phạm vi xử phạt của bộ dữ liệu. |
| IT100 | out_of_domain | Tự soạn, ngoài miền | no_data | Ngoài phạm vi xử phạt của bộ dữ liệu. |
