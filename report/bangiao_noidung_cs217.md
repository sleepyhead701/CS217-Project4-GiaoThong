# HỆ THỐNG HỎI ĐÁP LUẬT GIAO THÔNG THEO NGỮ NGHĨA

> **Bản bàn giao cho nhóm làm slide** · Project 4 · CS217 · Nhóm 3
>
> **CS217-Official-v2** dùng bộ suy diễn của bản demo `2294b72`, mốc tri thức **10/11/2026** và kết quả Hybrid ngày **23/12/2026**. Dùng đợt chính ở mục 6.2 để so sánh. Các chế tài minh họa lấy từ CSTT của nhóm và chưa qua thẩm định pháp lý độc lập.
>
> Câu hỏi xuyên suốt là “Tôi vượt đèn đỏ thì bị phạt bao nhiêu?”. Sau khi minh họa truy xuất và suy diễn, dùng tình huống chạy 60 km/h trên cao tốc để kiểm tra cách hệ thống xử lý thiếu ngữ cảnh.

## Thông tin trang bìa

**Giảng viên hướng dẫn**  TS. Nguyễn Đình Hiển

| Họ và tên | MSSV |
|---|---|
| Đào Minh Quân | 24521424 |
| Đinh Thiên Phúc | 24521374 |
| Nguyễn Phương Quyên | 23521327 |
| Bùi Trọng Tấn | 24521573 |

# 1. GIỚI THIỆU ĐỀ TÀI

## 1.1. Bối cảnh và vấn đề

### Thực trạng

* Số lượng phương tiện tham gia giao thông lớn, các hành vi vi phạm giao thông đường bộ ngày càng đa dạng và phức tạp.
* Nhu cầu tra cứu thông tin về mức phạt và các quy định xử phạt giao thông diễn ra thường xuyên.
* Các văn bản pháp luật có cấu trúc phân cấp, bao gồm nhiều điều, khoản, điểm và các quy định dẫn chiếu.
* Các quy định pháp luật có thể được sửa đổi, bổ sung theo thời gian.
* Người dùng thường đặt câu hỏi bằng ngôn ngữ tự nhiên, sử dụng từ ngữ đời thường và cung cấp thiếu thông tin cần thiết.
* Cùng một hành vi vi phạm có thể tương ứng với nhiều trường hợp xử phạt khác nhau tùy thuộc vào phương tiện, thời điểm, hậu quả và điều kiện áp dụng.

Ví dụ:

> Tôi vượt đèn đỏ thì bị phạt bao nhiêu tiền?

Để xác định trường hợp xử phạt phù hợp, cần làm rõ:

* Người dùng điều khiển loại phương tiện nào?
* Hành vi xảy ra vào thời điểm nào?
* Hành vi có gây tai nạn giao thông hay không?

### Giải pháp đề xuất

Xây dựng hệ cơ sở tri thức (Knowledge-Based System – KBS) kết hợp đồ thị tri thức, luật dẫn và mô hình ngôn ngữ lớn nhằm hỗ trợ tra cứu, suy diễn và giải thích kết quả xử phạt giao thông dựa trên tình huống cụ thể của người dùng.

## 1.2. Hiện trạng

Một số phương pháp tra cứu pháp luật hiện nay vẫn tồn tại những hạn chế.

|Phương pháp|Hạn chế|
|---|---|
|Website tra cứu văn bản pháp luật|Người dùng phải tự đọc và tổng hợp thông tin từ nhiều điều khoản|
|Ứng dụng tra cứu giao thông|Khả năng xử lý tình huống phụ thuộc vào dữ liệu và chức năng được xây dựng sẵn|
|Tìm kiếm dựa trên từ khóa|Khó phân biệt các hành vi có cách diễn đạt tương tự nhưng khác điều kiện áp dụng|
|Tìm kiếm dựa trên vector|Cần bổ sung cơ chế kiểm tra điều kiện áp dụng và các trường hợp ngoại lệ|
|Mô hình ngôn ngữ lớn (LLM)|Có nguy cơ sinh thông tin thiếu căn cứ, trích dẫn sai hoặc tự giả định dữ kiện còn thiếu|

## 1.3. Mục tiêu chung

Xây dựng hệ cơ sở tri thức cho phép người dùng truy vấn các hành vi vi phạm giao thông đường bộ bằng tiếng Việt tự nhiên, hỗ trợ phân tích tình huống, xác định trường hợp xử phạt phù hợp và cung cấp thông tin về:

* Hành vi vi phạm.
* Mức phạt tiền.
* Hình thức xử phạt bổ sung.
* Số điểm giấy phép lái xe bị trừ nếu có.
* Biện pháp khắc phục hậu quả nếu có.
* Căn cứ pháp lý tương ứng.
* Quá trình suy diễn dẫn đến kết quả.

## 1.4. Mục tiêu cụ thể

### Về nội dung

* Thu thập và chuẩn hóa tri thức từ các văn bản pháp luật giao thông.
* Xây dựng cơ sở tri thức gồm 300 trường hợp xử phạt giao thông.
* Đề xuất mô hình biểu diễn tri thức kết hợp đồ thị tri thức và luật dẫn.
* Xây dựng cơ chế đối sánh câu hỏi với các hành vi trong cơ sở tri thức.
* Xây dựng bộ suy diễn dựa trên dữ kiện và điều kiện áp dụng.
* Tích hợp mô hình ngôn ngữ lớn (LLM) nhằm hỗ trợ phân tích câu hỏi tiếng Việt.
* Xử lý các tình huống thiếu dữ kiện, ngoại lệ và phiên bản quy định theo thời gian.
* Hỗ trợ truy xuất căn cứ pháp lý và giải thích kết quả suy diễn.

### Về sản phẩm

* Xây dựng giao diện đơn giản, thân thiện, hỗ trợ hỏi đáp bằng tiếng Việt tự nhiên.
* Trực quan hóa đồ thị tri thức và quá trình suy diễn.
* Hỗ trợ tra cứu các quy tắc và điều kiện áp dụng.
* Kiểm thử và so sánh hiệu quả của hệ thống với các mô hình ngôn ngữ lớn độc lập.

## 1.5. Kế hoạch thực hiện

Nhóm chia quá trình thực hiện đồ án thành 5 giai đoạn.

|Giai đoạn|Nội dung thực hiện|
|---|---|
|Giai đoạn 1|Thu thập tri thức và các bài toán mẫu, phân tích miền tri thức, xác định nguồn và chuẩn hóa dữ liệu|
|Giai đoạn 2|Thiết kế cơ sở tri thức, lựa chọn mô hình biểu diễn, xây dựng đồ thị tri thức và hệ luật dẫn|
|Giai đoạn 3|Thiết kế bộ suy diễn, xây dựng các thuật giải phân tích câu hỏi, đối sánh và lựa chọn kết quả|
|Giai đoạn 4|Thiết kế giao diện và tích hợp các thành phần hệ thống|
|Giai đoạn 5|Cài đặt, kiểm thử và đánh giá|

---

# 2. THU THẬP TRI THỨC

Thu thập tri thức là quá trình xác định, thu nhận, phân loại và tổ chức tri thức của miền bài toán thành dạng có cấu trúc nhằm phục vụ việc lưu trữ, truy xuất và suy diễn.

## 2.1. Miền tri thức

Lĩnh vực xử phạt vi phạm hành chính về giao thông đường bộ tại Việt Nam.

## 2.2. Phạm vi tri thức

Tri thức liên quan đến việc xác định hành vi vi phạm và chế tài xử phạt đối với người tham gia giao thông, bao gồm:

* Chủ thể và loại phương tiện.
* Hành vi vi phạm.
* Điều kiện áp dụng.
* Điều kiện loại trừ.
* Hậu quả của hành vi vi phạm.
* Mức phạt tiền và hình thức xử phạt bổ sung.
* Điểm giấy phép lái xe.
* Biện pháp khắc phục hậu quả.
* Căn cứ pháp lý và thời gian áp dụng.

Nhóm xây dựng **300 trường hợp xử phạt** trong phạm vi Điều 6–19 của Nghị định 168/2024/NĐ-CP theo workbook. Trong đó 291 trường hợp có khung phạt tiền, 7 trường hợp có hình thức chính là tịch thu phương tiện và 2 trường hợp là cảnh cáo. Tách chế tài phi tiền tệ khi thống kê.

## 2.3. Nguồn tri thức

### Tri thức từ văn bản pháp luật

Nhóm tiến hành thu thập và đối chiếu các văn bản pháp luật từ Cổng Thông tin điện tử Chính phủ và Công báo.

|Nguồn tri thức|Nội dung khai thác|
|---|---|
|Nghị định 100/2019/NĐ-CP|Một số quy định xử phạt trong giai đoạn trước|
|Nghị định 123/2021/NĐ-CP|Các nội dung sửa đổi, bổ sung liên quan đến Nghị định 100|
|Nghị định 168/2024/NĐ-CP|Nguồn tri thức chính để xây dựng các trường hợp xử phạt|
|Nghị định 238/2026/NĐ-CP|Các nội dung sửa đổi, bổ sung liên quan đến Nghị định 168|
|Luật Trật tự, an toàn giao thông đường bộ|Một số điều kiện và trường hợp ngoại lệ|

Mốc đối chiếu dữ liệu của hệ thống là **10/11/2026**.

### Tri thức từ dữ liệu có cấu trúc

Nhóm xây dựng bảng dữ liệu gồm 300 trường hợp xử phạt. Mỗi trường hợp được gán mã định danh riêng và lưu trữ các thông tin:

* Nội dung hành vi.
* Phương tiện và chủ thể.
* Điều kiện áp dụng.
* Các chế tài tương ứng.
* Nguyên văn quy định.
* Đường dẫn đến văn bản nguồn.

### Tri thức phục vụ xử lý ngôn ngữ

* Các từ khóa đặc trưng của hành vi.
* Các cách diễn đạt tương ứng.
* Mẫu câu tiếng Việt.
* Nhóm hành vi liên quan.
* Các trường dữ kiện cần trích xuất.

## 2.4. Đặc điểm và cấu trúc tri thức

### Cấu trúc văn bản pháp luật giao thông

Văn bản pháp luật thường được tổ chức theo cấu trúc phân cấp:

**Phần → Chương → Mục → Điều → Khoản → Điểm**

Mỗi quy định xử phạt có thể bao gồm:

* Đối tượng áp dụng.
* Hành vi vi phạm.
* Điều kiện áp dụng.
* Chế tài xử phạt.
* Các quy định dẫn chiếu.

Một trường hợp xử phạt có thể liên quan đến nhiều điều khoản khác nhau.

### Đặc điểm của tri thức

* **Tính chuyên môn:** Sử dụng các khái niệm và thuật ngữ pháp lý.
* **Tính cấu trúc:** Được tổ chức theo hệ thống văn bản, điều, khoản và điểm.
* **Tính quan hệ:** Các đối tượng, hành vi, chế tài và căn cứ có mối liên hệ với nhau.
* **Tính điều kiện:** Kết quả xử phạt phụ thuộc vào các dữ kiện cụ thể.
* **Tính thời gian:** Quy định có thể thay đổi theo từng thời điểm.
* **Tính ngoại lệ:** Một số tình huống đặc biệt có thể làm thay đổi hoặc loại trừ quy tắc đang xét.

## 2.5. Phân loại tri thức

Dựa trên đặc điểm của miền bài toán, nhóm phân loại tri thức thành các thành phần sau.

|Thành phần|Nội dung|Ví dụ|
|---|---|---|
|Khái niệm|Các đối tượng trong miền tri thức|Ô tô, xe máy, người điều khiển|
|Quan hệ|Mối liên kết giữa các đối tượng|Hành vi có chế tài, chế tài có căn cứ|
|Sự kiện|Thông tin cụ thể của tình huống|Người dùng điều khiển ô tô|
|Điều kiện|Yêu cầu cần thỏa mãn để áp dụng quy tắc|Không gây tai nạn|
|Luật dẫn|Quy tắc suy ra kết luận từ các điều kiện|IF ô tô vi phạm đèn AND không gây tai nạn THEN xét OT06 sau khi kiểm tra phiên bản và ngoại lệ|
|Tri thức thời gian|Thông tin về thời điểm và phiên bản áp dụng|Ngày xảy ra hành vi|
|Tri thức ngoại lệ|Các trường hợp cần loại trừ hoặc xử lý riêng|Có hiệu lệnh của người điều khiển giao thông|

## 2.6. Thu thập bài toán mẫu

### Xây dựng tập bài toán mẫu

Nhóm biên soạn các câu kiểm thử về hành vi có trong CSTT, câu thiếu dữ kiện và câu ngoài phạm vi. Riêng RealWorld-50 gồm 50 tình huống diễn đạt lại từ 50 URL, trong đó 31 nguồn cùng nhà xuất bản. Mục 6.1 trình bày vai trò của từng tập. **300** là số trường hợp xử phạt trong CSTT. Số câu hỏi có nguồn thực tế được báo cáo riêng.

|Dạng bài toán|Ví dụ|
|---|---|
|Truy vấn đầy đủ thông tin|Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn thì bị phạt bao nhiêu?|
|Truy vấn thiếu thông tin|Tôi vượt đèn đỏ thì bị phạt bao nhiêu?|
|Truy vấn thay đổi hậu quả|Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và gây tai nạn.|
|Truy vấn có ngoại lệ|Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 vì CSGT cho tôi đi, không gây tai nạn.|
|Truy vấn định lượng|Tôi chạy ô tô 80 km/h trên đoạn đường giới hạn 60 km/h ngày 10/11/2026, không gây tai nạn.|
|Truy vấn theo thời gian|Tôi lái ô tô vượt đèn đỏ ngày 10/11/2024 và không gây tai nạn.|

### Mô tả bài toán

**Đầu vào (Input)**

Câu truy vấn của người dùng dưới dạng ngôn ngữ tự nhiên và các thông tin được bổ sung trong quá trình hỏi đáp.

Ví dụ:

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn. Tôi bị phạt bao nhiêu?

**Đầu ra (Output)**

Trường hợp có đầy đủ dữ kiện:

* Hành vi vi phạm.
* Hình thức xử phạt chính và khung tiền nếu có.
* Hình thức xử phạt bổ sung nếu có.
* Số điểm giấy phép lái xe bị trừ nếu có.
* Căn cứ pháp lý và đường dẫn nguồn.
* Thông tin giải thích kết quả suy diễn.

Trường hợp chưa đủ dữ kiện:

* Xác định những thông tin còn thiếu.
* Yêu cầu người dùng bổ sung hoặc xác nhận thông tin.

Trường hợp không có căn cứ phù hợp:

* Thông báo không có dữ liệu.
* Thông báo thiếu phiên bản áp dụng.
* Giải thích nguyên nhân loại trừ quy tắc nếu có.

---

# 3. THIẾT KẾ CƠ SỞ TRI THỨC

Sau khi thu thập và chuẩn hóa tri thức, nhóm tiến hành xây dựng mô hình biểu diễn nhằm tổ chức các đối tượng, thể hiện mối quan hệ giữa chúng và hỗ trợ quá trình suy diễn.

## 3.1. Mô hình biểu diễn tri thức

Nhóm lựa chọn phương pháp biểu diễn tri thức kết hợp **đồ thị tri thức (Knowledge Graph)** và **luật dẫn (Production Rules)**.

### Lý do lựa chọn

* Tri thức pháp luật có cấu trúc phân cấp và nhiều mối quan hệ giữa các đối tượng.
* Một hành vi có thể tương ứng với nhiều trường hợp xử phạt.
* Một trường hợp có thể dẫn đến nhiều chế tài với các căn cứ khác nhau.
* Việc xác định kết quả phụ thuộc vào những điều kiện logic cụ thể.
* Hệ thống cần có khả năng truy xuất và giải thích căn cứ của kết quả.

### Mô hình tổng quát

Cơ sở tri thức được mô hình hóa dưới dạng:

$$
K=(G,R)
$$

Trong đó:

* (K) là cơ sở tri thức.
* (G) là đồ thị tri thức.
* (R) là tập các luật dẫn.

### a. Biểu diễn bằng đồ thị tri thức

Đồ thị tri thức được biểu diễn dưới dạng đồ thị có hướng:

$$
G=(V,E)
$$

Trong đó:

* (V) là tập các đỉnh biểu diễn đối tượng tri thức.
* (E) là tập các cạnh có nhãn biểu diễn mối quan hệ giữa các đối tượng.

Mỗi quan hệ có thể được mô tả dưới dạng bộ ba:

$$
(v_i,r,v_j)
$$

Với:

* (v_i) là đỉnh nguồn.
* (r) là loại quan hệ.
* (v_j) là đỉnh đích.

Ví dụ:

```text
(Vượt đèn đỏ, ĐỐI_SÁNH, OT06)

(OT06, CÓ_TRƯỜNG_HỢP, Phiên bản OT06)

(Phiên bản OT06, KẾT_LUẬN, Phạt tiền)

(Phạt tiền, CĂN_CỨ, Điểm b Khoản 9 Điều 6)
```

### b. Biểu diễn bằng luật dẫn

Các quy tắc được mô hình hóa dưới dạng luật IF–THEN.

Một luật dẫn với các điều kiện kết hợp bằng phép hội có dạng sau.

$$
R_i:A_1\land A_2\land \cdots \land A_n\rightarrow B
$$

Trong đó:

* (R_i) là quy tắc thứ (i).
* (A_1,A_2,...,A_n) là các điều kiện cần kiểm tra.
* (B) là kết luận hoặc tập chế tài tương ứng.

### c. Tập dữ kiện của tình huống

Thông tin được trích xuất từ câu hỏi và xác nhận bởi người dùng được biểu diễn dưới dạng tập dữ kiện:

$$
F=\{f_1,f_2,\ldots,f_n\}
$$

Ví dụ:

```text
F = {
    vehicle: oto,
    event_date: 10/11/2026,
    vi_pham_den: True,
    tai_nan: False
}
```

Bộ suy diễn sử dụng tập dữ kiện (F) và cơ sở tri thức (K) để lựa chọn quy tắc và xác định kết quả.

## 3.2. Cấu trúc dữ liệu tri thức

### a. Các loại đỉnh trong đồ thị

Hệ thống xây dựng đồ thị tri thức gồm 13 loại đỉnh.

|Loại đỉnh|Ý nghĩa|Số lượng|
|---|---|---:|
|Cách diễn đạt|Các cụm từ mô tả hành vi|652|
|Điều kiện IF|Các điều kiện cần kiểm tra|531|
|Điều khoản|Căn cứ pháp lý cụ thể|358|
|Quy tắc|Các phiên bản quy tắc|306|
|Xử phạt chính|Hình thức xử phạt chính|306|
|Hành vi|Các mã trường hợp vi phạm|300|
|Điểm GPLX|Thông tin trừ điểm|72|
|Xử phạt bổ sung|Các hình thức xử phạt bổ sung|28|
|Nhóm|Nhóm hành vi|24|
|Khắc phục hậu quả|Biện pháp khắc phục hậu quả|22|
|Phương tiện|Loại phương tiện áp dụng|14|
|Chủ thể|Đối tượng áp dụng|5|
|Văn bản|Văn bản pháp luật trong đồ thị|4|
|**Tổng cộng**||**2.622**|

### b. Các loại quan hệ trong đồ thị

|Quan hệ|Ý nghĩa|
|---|---|
|`ĐỐI_SÁNH`|Liên kết cách diễn đạt với hành vi|
|`THUỘC_NHÓM`|Phân loại hành vi theo nhóm|
|`CÓ_TRƯỜNG_HỢP`|Liên kết hành vi với phiên bản quy tắc|
|`ÁP_DỤNG_CHO`|Xác định phương tiện áp dụng|
|`CHỦ_THỂ`|Xác định đối tượng áp dụng|
|`YÊU_CẦU`|Xác định điều kiện cần kiểm tra|
|`KẾT_LUẬN`|Xác định chế tài tương ứng|
|`CĂN_CỨ`|Liên kết chế tài với điều khoản|
|`THUỘC_VĂN_BẢN`|Liên kết điều khoản với văn bản pháp luật|

### c. Quy mô cơ sở tri thức

|Mã trường hợp|Phiên bản quy tắc|Đỉnh|Cạnh|
|---:|---:|---:|---:|
|**300**|**306**|**2.622**|**4.286**|

Trong 306 phiên bản có 300 phiên bản tại mốc dữ liệu và 6 phiên bản lịch sử thuộc OT06, GT-7-7-C, OT03, OT04. Đồ thị có 13 loại đỉnh, 9 loại quan hệ. Một điều kiện có thể xuất hiện ở nhiều phiên bản. Số nút chế tài tính cả phiên bản lịch sử.

**Gợi ý hình** Dùng đồ thị OT06, tô hai đường từ quy tắc sang tiền phạt và trừ điểm GPLX. Từ từng nút chế tài, đi theo cạnh `CĂN_CỨ` đến đúng điều khoản rồi tới văn bản. Phân biệt trừ điểm, xử phạt bổ sung và khắc phục hậu quả.

## 3.3. Ví dụ một bản ghi tri thức

Xét trường hợp **OT06 – Không chấp hành đèn tín hiệu giao thông đối với ô tô**.

### a. Cấu trúc bản ghi

|Thuộc tính|Giá trị|
|---|---|
|Mã trường hợp|OT06|
|Chủ thể|Người điều khiển|
|Phương tiện|Ô tô|
|Hành vi|Không chấp hành hiệu lệnh đèn tín hiệu giao thông|
|Điều kiện|Không gây tai nạn|
|Mức phạt tiền|18–20 triệu đồng|
|Điểm GPLX bị trừ|4 điểm|
|Căn cứ phạt tiền|Điểm b Khoản 9 Điều 6|
|Căn cứ trừ điểm|Điểm b Khoản 16 Điều 6|
|Văn bản|Nghị định 168/2024/NĐ-CP|

### b. Biểu diễn bằng đồ thị tri thức

Từ cách diễn đạt “vượt đèn đỏ”, hệ thống truy xuất mã hành vi OT06 và xác định phiên bản quy tắc phù hợp.

Quy tắc được liên kết với:

* Chủ thể là người điều khiển.
* Phương tiện là ô tô.
* Điều kiện vi phạm hiệu lệnh đèn.
* Điều kiện không gây tai nạn.
* Chế tài phạt tiền và trừ điểm GPLX.

Mỗi chế tài được liên kết với căn cứ pháp lý riêng, cho phép hệ thống truy xuất và giải thích từng thành phần của kết quả.

### c. Biểu diễn bằng luật dẫn

Sau khi xác định phương tiện, phiên bản áp dụng và kiểm tra ngoại lệ, luật OT06 được biểu diễn như sau:

```text
IF
    vi_pham_den = True
    AND tai_nan = False

THEN
    Truy xuất chế tài của OT06
    Truy xuất căn cứ tương ứng
```

Đối với dữ kiện logic, hệ thống phân biệt ba trạng thái.

|Thông tin người dùng|Giá trị `tai_nan`|Cách xử lý|
|---|---|---|
|Không gây tai nạn|`False`|Thỏa mãn điều kiện OT06|
|Có gây tai nạn|`True`|Loại OT06, xét quy tắc khác|
|Chưa đề cập hậu quả|`None`|Yêu cầu bổ sung|

Việc phân biệt dữ kiện chưa xác định với dữ kiện đã được xác nhận là sai giúp hệ thống hạn chế việc tự giả định thông tin người dùng chưa cung cấp.

## 3.4. Quy trình thiết kế cơ sở tri thức

### Giai đoạn 1. Thu thập và chuẩn hóa tri thức

* Thu thập văn bản pháp luật từ các nguồn chính thống.
* Trích xuất cấu trúc điều, khoản và điểm.
* Xác định chủ thể, phương tiện và hành vi.
* Chuẩn hóa các chế tài.
* Lưu trữ nguyên văn quy định và đường dẫn nguồn.

### Giai đoạn 2. Phân tích và xây dựng quy tắc

* Gán mã định danh cho từng trường hợp.
* Xác định các dữ kiện cần kiểm tra.
* Phân tích điều kiện áp dụng và ngoại lệ.
* Chuẩn hóa các khoảng giá trị và đơn vị.
* Xác định thời gian áp dụng của quy tắc.

Các dữ kiện được tổ chức theo kiểu dữ liệu.

|Kiểu dữ liệu|Ví dụ|
|---|---|
|Boolean|Có gây tai nạn hay không|
|Numeric|Tốc độ, nồng độ cồn|
|Date|Ngày xảy ra hành vi|
|Categorical|Ô tô, mô tô, xe gắn máy|
|Confirmation|Mệnh đề cần người dùng xác nhận|

### Giai đoạn 3. Xây dựng đồ thị tri thức

* Khởi tạo các đỉnh từ dữ liệu đã chuẩn hóa.
* Xây dựng các đỉnh hành vi và phiên bản quy tắc.
* Liên kết quy tắc với điều kiện, phương tiện và chủ thể.
* Liên kết quy tắc với các chế tài.
* Liên kết từng chế tài với căn cứ pháp lý.
* Xây dựng quan hệ đối sánh giữa cách diễn đạt và hành vi.

### Giai đoạn 4. Tổ chức lưu trữ và kiểm tra

* Lưu trữ dữ liệu nguồn bằng Excel.
* Xây dựng đồ thị có hướng bằng NetworkX.
* Biên dịch các điều kiện thành tập luật.
* Xuất đồ thị dưới định dạng GraphML.
* Kiểm tra tính đầy đủ và nhất quán của các bản ghi, quan hệ và nguồn trích dẫn.

### Kiểm tra tính nhất quán theo TH3

* **Tối ưu Hệ luật dẫn** bằng Bao đóng, kiểm tra luật dư thừa và bảo toàn khả năng suy diễn khi rút gọn tiền đề. Phép chiếu Horn có 527 luật trước và sau bước tối ưu.
* **Phát hiện mâu thuẫn** và thử loại bỏ trên bản sao. **Phát hiện vòng lặp** trên cấu trúc suy diễn. Các bước này không tự động sửa văn bản nguồn.
* Kiểm tra 16.144 cặp có thể so sánh và 25 nhóm khoảng. Chưa phát hiện lỗi cấu trúc, khoảng hoặc thời gian trong phạm vi kiểm tra. Có 12 cặp dùng chung cách diễn đạt và một cặp có thể cùng thỏa điều kiện.
* **Conflict Resolution** với GT-6-13 và GT-6-14. Khi vừa có tai nạn vừa tái phạm, trả `no_data` cho cách phối hợp vì thiếu căn cứ để tự cộng chế tài.

Từ Baseline đến phiên bản chính thức, số luật chứa ít nhất một điều kiện `confirm` giảm từ **234 xuống 121/300 (40,33%)**. Đo tần suất hỏi lại trên câu hỏi thực tế bằng chỉ số riêng.
---

# 4. THIẾT KẾ BỘ SUY DIỄN

Bộ suy diễn (Inference Engine) là thành phần tiếp nhận dữ kiện của tình huống, truy xuất tri thức, kiểm tra điều kiện và lựa chọn quy tắc phù hợp để đưa ra kết quả.

## 4.1. Các chiến lược suy diễn

### a. Phân tích câu hỏi tiếng Việt

Hệ thống hỗ trợ hai chế độ phân tích câu hỏi.

**Mẫu câu kết hợp cơ sở tri thức**

* Nhận diện các cụm từ đặc trưng của hành vi.
* Trích xuất phương tiện, thời điểm, số đo và đơn vị.
* Nhận diện một số cấu trúc phủ định và điều kiện ngoại lệ.

**LLM kết hợp cơ sở tri thức**

* Sử dụng mô hình ngôn ngữ lớn để phân tích câu hỏi.
* Đề xuất các mã hành vi có khả năng phù hợp.
* Trích xuất dữ kiện theo cấu trúc JSON.
* Cung cấp đoạn trích làm bằng chứng cho dữ kiện.
* Kiểm tra và hợp nhất kết quả với bộ phân tích theo miền.

### b. Đối sánh và truy xuất tri thức

Hệ thống thực hiện đối sánh truy vấn dựa trên:

* Các cách diễn đạt đã được chuẩn hóa.
* Quan hệ giữa cách diễn đạt và hành vi trong đồ thị tri thức.
* Cơ chế mở rộng các nhóm quy tắc liên quan.
* Các dữ kiện được trích xuất từ câu hỏi.
* Kết quả phân tích ngôn ngữ tự nhiên từ LLM khi được kích hoạt.

**Hybrid Retrieval** kết hợp Keyword Matching với Embedding Search theo thứ tự. Khi chưa có ứng viên phù hợp phương tiện, hệ thống sử dụng Latent Semantic Analysis (LSA) trên TF-IDF và TruncatedSVD tối đa 128 chiều, sau đó xếp hạng bằng Cosine Similarity.

Bộ tìm kiếm lọc ở ngưỡng 0,48 với ít nhất hai token chung. Engine xét ngưỡng 0,57, giữ tối đa bốn ứng viên cách điểm đầu không quá 0,07 trước bước mở rộng. Độ tương đồng giúp đề xuất ứng viên. Quyết định áp dụng còn phụ thuộc vào tiền đề, ngữ cảnh và phiên bản luật.

Khi thuyết trình, phân biệt Hybrid Retrieval với **Hybrid LLM + Knowledge Base**. Hybrid LLM mô tả cách phân công giữa mô hình phân tích câu hỏi và bộ suy diễn.

### c. Suy diễn hướng dữ liệu (Data-driven Reasoning)

Hệ thống bắt đầu từ tập dữ kiện đã biết:

$$
F=\{f_1,f_2,\ldots,f_n\}
$$

Từ tập dữ kiện này, bộ suy diễn xác định các quy tắc ứng viên và thực hiện kiểm tra điều kiện.

Khi một quy tắc thỏa mãn các điều kiện cần thiết, hệ thống truy xuất chế tài và căn cứ tương ứng thông qua đồ thị tri thức.

### d. Xử lý dữ kiện chưa biết

Khi dữ kiện hiện có chưa đủ để lựa chọn quy tắc, hệ thống xác định những thông tin cần bổ sung.

Ví dụ:

> Tôi vượt đèn đỏ thì bị phạt bao nhiêu?

Khi đánh giá trực tiếp bằng Engine, câu này thiếu loại phương tiện, ngày xảy ra và hậu quả. UI dùng ngày tham khảo khi người dùng bỏ trống ngày. Vì vậy, người trình diễn có thể chỉ thấy hai trường cần bổ sung.

Sau khi người dùng cung cấp thông tin, bộ suy diễn cập nhật tập dữ kiện và thực hiện lại quá trình lựa chọn quy tắc.

### e. Kiểm tra phiên bản và ngoại lệ

Hệ thống kiểm tra thời điểm xảy ra hành vi để lựa chọn phiên bản quy tắc phù hợp.

$$
t_{start}\leq t_{event}\leq t_{end}
$$

Trong đó:

* (t_{start}) là thời điểm bắt đầu của phiên bản.
* (t_{event}) là thời điểm xảy ra hành vi.
* (t_{end}) là giới hạn thời gian của phiên bản trong cơ sở tri thức.

Engine kiểm tra ngoại lệ trước khi kết luận. Thiếu phiên bản phù hợp dẫn tới `version_gap`. Với ngày sau 10/11/2026, UI cho phép người dùng chủ động xem bản tham khảo tại mốc dữ liệu, không tự áp bản đó cho ngày được hỏi.

## 4.2. Thuật toán 1 – Phân tích câu hỏi và truy xuất tri thức

### Đầu vào

* Câu truy vấn (Q).
* Cơ sở tri thức (K).
* Thông tin đã được người dùng xác nhận.

### Đầu ra

* Tập dữ kiện (F).
* Tập mã hành vi ứng viên (C).

### Bước 1. Phân tích và chuẩn hóa câu hỏi

Xét câu hỏi:

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và không gây tai nạn.

Hệ thống nhận diện các thành phần:

|Thành phần|Nội dung trích xuất|
|---|---|
|Phương tiện|Ô tô|
|Hành vi|Vượt đèn đỏ|
|Ngày xảy ra|10/11/2026|
|Hậu quả|Không gây tai nạn|

Dữ kiện sau khi chuẩn hóa được minh họa dưới dạng:

```json
{
  "vehicle": "oto",
  "event_date": "2026-11-10",
  "vi_pham_den": true,
  "tai_nan": false
}
```

### Bước 2. Đối sánh cách diễn đạt

Hệ thống nhận diện những cụm từ có trong danh mục cách diễn đạt.

Ví dụ:

* Đèn đỏ.
* Vượt đèn đỏ.

Text Normalization chuẩn hóa câu trước khi đối sánh. Negation Handling, Uncertainty Detection và Role Disambiguation giúp phân biệt hành vi khẳng định, phủ định, chưa rõ và vai trò người vi phạm. Ví dụ, “chưa rõ có gây tai nạn” cần được phân biệt với “không gây tai nạn”.

### Bước 3. Truy xuất và mở rộng tập ứng viên

Thông qua quan hệ `ĐỐI_SÁNH`, hệ thống xác định các mã hành vi có khả năng phù hợp.

Tập ứng viên được mở rộng theo những nhóm quy tắc đã được định nghĩa, bao gồm:

* Nhóm đèn tín hiệu.
* Nhóm tốc độ.
* Nhóm nồng độ cồn.
* Nhóm từ chối kiểm tra nồng độ cồn.

### Bước 4. Kiểm tra và hợp nhất dữ kiện

Khi sử dụng chế độ kết hợp LLM, hệ thống kiểm tra:

* Tính hợp lệ của mã hành vi.
* Tên trường và kiểu dữ liệu.
* Sự tồn tại của đoạn trích trong câu hỏi.
* Mâu thuẫn giữa các kết quả phân tích.

Nếu tồn tại xung đột cần làm rõ, hệ thống yêu cầu người dùng xác nhận.

Kết quả cuối cùng là tập dữ kiện và tập ứng viên phục vụ quá trình suy diễn.

## 4.3. Thuật toán 2 – Suy diễn và tổng hợp câu trả lời

### Đầu vào

* Tập dữ kiện (F).
* Tập ứng viên (C).
* Tập luật (R).
* Đồ thị tri thức (G).

### Đầu ra

Trạng thái xử lý, chế tài, căn cứ pháp lý và thông tin giải thích kết quả nếu có.

### Bước 1. Lọc tập ứng viên

Loại bỏ những trường hợp không phù hợp với loại phương tiện và dữ kiện đã xác định.

### Bước 2. Lựa chọn nhánh quy tắc

Kiểm tra các dữ kiện đặc trưng của từng nhóm hành vi.

|Nhóm hành vi|Dữ kiện cần kiểm tra|
|---|---|
|Vi phạm đèn tín hiệu|Phương tiện, hậu quả, hiệu lệnh|
|Vi phạm tốc độ|Tốc độ thực tế, giới hạn tốc độ, mức vượt|
|Nồng độ cồn|Giá trị đo, đơn vị và loại phương tiện|

Đối với bài toán tốc độ, khi xác định được cả hai giá trị, mức chênh lệch được tính bằng:

$$
\Delta v=v_{actual}-v_{limit}
$$

Trong đó:

* (v_{actual}) là tốc độ thực tế.
* (v_{limit}) là tốc độ tối đa cho phép.
* Δv là mức chênh lệch tốc độ.

Bản demo mới còn phân biệt `speed_min` và `speed_max`. Nếu mới biết vận tốc 60 km/h, hệ thống hỏi loại xe và giới hạn áp dụng. Khi có giới hạn tối thiểu, cần kiểm tra riêng trường hợp chạy dưới mức tối thiểu. Nếu hai giới hạn mâu thuẫn, yêu cầu xác nhận lại. Các lượt bổ sung thuộc cùng câu hỏi và dùng lại dữ kiện đã biết.
### Bước 3. Kiểm tra phiên bản áp dụng

* Xác định thời điểm xảy ra hành vi.
* Tìm phiên bản quy tắc phù hợp.
* Kiểm tra phạm vi thời gian của dữ liệu.

### Bước 4. Kiểm tra điều kiện và ngoại lệ

Kết quả đánh giá mỗi điều kiện có thể thuộc ba trường hợp:

|Kết quả|Ý nghĩa|
|---|---|
|Đạt|Dữ kiện thỏa mãn điều kiện|
|Không đạt|Dữ kiện không phù hợp với điều kiện|
|Chưa xác định|Thiếu dữ kiện để đánh giá|

Hệ thống yêu cầu bổ sung khi thiếu thông tin cần thiết hoặc loại trừ quy tắc khi phát hiện ngoại lệ tương ứng.

### Bước 5. Truy xuất chế tài và căn cứ

* Truy xuất các chế tài thông qua quan hệ `KẾT_LUẬN`.
* Truy xuất điều khoản thông qua quan hệ `CĂN_CỨ`.
* Xác định văn bản và đường dẫn nguồn.
* Tổng hợp kết quả và thông tin suy diễn.

### Bước 6. Trả kết quả

Hệ thống sử dụng năm trạng thái phản hồi. Khi không có căn cứ phù hợp, thông báo “Không biết / Không có dữ liệu”.

|Trạng thái|Ý nghĩa|
|---|---|
|`answer`|Đủ căn cứ để trả lời|
|`clarify`|Cần bổ sung hoặc xác nhận thông tin|
|`excluded`|Quy tắc đang xét bị loại trừ|
|`no_data`|Chưa tìm thấy tri thức phù hợp|
|`version_gap`|Chưa có phiên bản quy tắc phù hợp|

## 4.4. Ví dụ minh họa quá trình suy diễn

### Câu hỏi

> Tôi vượt đèn đỏ thì bị phạt bao nhiêu?

### Bước 1. Nhận diện hành vi

Hệ thống nhận diện hành vi liên quan đến đèn tín hiệu giao thông.

Các thông tin còn thiếu:

* Loại phương tiện.
* Ngày xảy ra hành vi.
* Hậu quả.

### Bước 2. Truy xuất tập ứng viên

Hệ thống đối sánh câu hỏi và mở rộng các trường hợp liên quan đến đèn tín hiệu.

Kết quả thu được **8 ứng viên**.

### Bước 3. Bổ sung phương tiện và thời điểm

Trên UI, giữ ngày tham khảo 10/11/2026 hoặc dùng **Đổi ngày** để chọn ngày xảy ra. Chọn phương tiện **Ô tô**. Trong ví dụ này, ngày dùng để xét luật là 10/11/2026.

Sau khi lọc, hệ thống còn 2 ứng viên.

|Mã trường hợp|Nội dung|
|---|---|
|OT06|Ô tô vi phạm hiệu lệnh đèn, không gây tai nạn|
|GT-6-10-B|Ô tô vi phạm hiệu lệnh đèn, gây tai nạn|

### Bước 4. Kiểm tra hậu quả

Người dùng xác nhận không gây tai nạn.

```text
vi_pham_den = True
tai_nan = False
```

Quy tắc OT06 thỏa mãn điều kiện.

### Bước 5. Truy xuất kết quả

|Thông tin|Kết quả của hệ thống|
|---|---|
|Mã trường hợp|OT06|
|Mức phạt tiền|18–20 triệu đồng|
|Điểm GPLX bị trừ|4 điểm|
|Căn cứ phạt tiền|Điểm b Khoản 9 Điều 6|
|Căn cứ trừ điểm|Điểm b Khoản 16 Điều 6|

### Tổng hợp quá trình suy diễn

**8 ứng viên → 2 ứng viên → 1 quy tắc phù hợp**

Nếu thay đổi dữ kiện thành có gây tai nạn, hệ thống lựa chọn quy tắc GT-6-10-B.

---

# 5. THIẾT KẾ GIAO DIỆN VÀ CÀI ĐẶT

## 5.1. Thiết kế giao diện

Giao diện được xây dựng nhằm hỗ trợ người dùng tra cứu thông tin, bổ sung dữ kiện và kiểm tra quá trình suy diễn của hệ thống.

Hệ thống gồm ba chức năng chính.

### a. Hỏi đáp

* Nhập câu hỏi bằng tiếng Việt tự nhiên.
* Lựa chọn chế độ phân tích.
* Lựa chọn tình huống mẫu.
* Bổ sung dữ kiện còn thiếu.
* Xem kết quả và căn cứ áp dụng.
* Xem vết suy diễn khi có.

### b. Đồ thị tri thức

* Trực quan hóa các đối tượng và mối quan hệ.
* Hiển thị quy tắc, điều kiện và chế tài.
* Hỗ trợ truy xuất đường đi từ hành vi đến căn cứ pháp lý.

### c. Bộ luật IF–THEN

* Tra cứu các trường hợp xử phạt.
* Xem điều kiện áp dụng.
* Xem các chế tài và căn cứ tương ứng.

## 5.2. Môi trường cài đặt và công nghệ sử dụng

|Thành phần|Công nghệ|
|---|---|
|Ngôn ngữ lập trình|Python|
|Giao diện người dùng|Streamlit|
|Xây dựng và xử lý đồ thị|NetworkX|
|Trực quan hóa đồ thị|SVG tương tác cho phiên bản được chọn và Graphviz cho đồ thị chi tiết|
|Xử lý dữ liệu Excel|openpyxl|
|Lưu trữ dữ liệu|Excel, GraphML, JSON|
|Phân tích ngôn ngữ|Mẫu câu, biểu thức chính quy, LLM|
|Semantic Matching|scikit-learn, TF-IDF, TruncatedSVD, Cosine Similarity|
|Tích hợp mô hình ngôn ngữ|Gemini API, OpenAI API, Kaggle Model Proxy|

## 5.3. Kiến trúc tổng thể

Hệ thống được tổ chức thành bốn thành phần chính.

|Thành phần|Chức năng|
|---|---|
|Giao diện người dùng|Tiếp nhận câu hỏi, bổ sung thông tin và hiển thị kết quả|
|Bộ phân tích câu hỏi|Nhận diện hành vi, trích xuất và kiểm tra dữ kiện|
|Cơ sở tri thức|Lưu trữ các đối tượng, quan hệ, điều kiện và luật dẫn|
|Bộ suy diễn|Lựa chọn quy tắc, kiểm tra điều kiện, truy xuất chế tài và giải thích kết quả|

Hai chế độ trên UI dùng chung CSTT và bộ suy diễn. LLM-only chỉ xuất hiện trong Benchmark để đối chứng.

**Sơ đồ kiến trúc cần vẽ**

1. Excel → chuẩn hóa điều kiện → biên dịch quy tắc → Knowledge Graph và chỉ mục LSA.
2. Câu hỏi → bộ phân tích theo miền hoặc Hybrid LLM → ứng viên và dữ kiện có kiểu → Inference Engine → chế tài, căn cứ và Inference Trace.
3. Nếu thiếu dữ kiện, trả yêu cầu bổ sung về UI rồi cập nhật tập dữ kiện của câu hỏi đang xét. Nếu ngoài miền, dừng với lý do rõ ràng.

**Hình giao diện** Chụp ba thẻ Hỏi đáp, Đồ thị tri thức và Luật IF–THEN trên cùng ví dụ OT06. Mở “Vì sao hệ thống đưa ra kết quả này?” để trình bày Inference Trace. Ẩn API key và dữ liệu cá nhân.

## 5.4. Mô tả luồng hoạt động

### Bước 1. Tiếp nhận truy vấn

Người dùng nhập câu hỏi thông qua giao diện và lựa chọn chế độ phân tích.

### Bước 2. Phân tích câu hỏi

Hệ thống sử dụng bộ phân tích theo miền hoặc kết hợp LLM để nhận diện hành vi và trích xuất dữ kiện.

### Bước 3. Truy xuất tri thức

Hệ thống đối sánh câu hỏi với đồ thị tri thức và xác định tập quy tắc ứng viên.

### Bước 4. Suy diễn

Bộ suy diễn thực hiện:

* Lọc các ứng viên.
* Kiểm tra điều kiện.
* Kiểm tra phiên bản.
* Kiểm tra ngoại lệ.
* Yêu cầu bổ sung dữ kiện khi cần thiết.

### Bước 5. Phản hồi

Hệ thống tổng hợp chế tài, căn cứ pháp lý và thông tin giải thích để hiển thị cho người dùng.

---

# 6. KIỂM THỬ VÀ ĐÁNH GIÁ

## 6.1. Thiết kế thực nghiệm

**Câu hỏi nghiên cứu.** Khi cùng xử lý một truy vấn, việc dùng LLM để phân tích câu hỏi và CSTT để kiểm tra tiền đề, chọn chế tài, truy xuất căn cứ có giúp tăng số câu đạt Strict Pass không?

| Tập | Số câu | Vai trò |
|---|---:|---|
| Regression-61 | 61 | Hồi quy trong quá trình phát triển. Rule-based đạt 61/61. |
| IT100 v1.1 | 100 | Câu tổng hợp đã dùng để phân tích lỗi và hiệu chỉnh. |
| Holdout-30 | 30 | Giữ kín đến khi khóa v1. Ở v2, đây là đánh giá lại trên tập đã biết. |
| RealWorld-50 | 50 | Diễn đạt lại từ 50 URL. Chấm theo rubric riêng. |

Bốn tập gồm **241 câu**. Chỉ ba tập cuối tham gia đợt chạy Hybrid v2, với 180 câu cho mỗi model. Không cộng điểm các tập thành một tỷ lệ chung.

* **Rule-based + Knowledge Base** dùng bộ phân tích theo miền và Inference Engine. Nhóm chạy lại offline trên v2.
* **LLM-only** trả lời trực tiếp theo câu hỏi, chỉ dẫn và danh mục nguồn. Nhóm chấm lại các dự đoán đã lưu từ v1.
* **Hybrid LLM + Knowledge Base** dùng LLM để đề xuất hành vi, dữ kiện và bằng chứng. Inference Engine kiểm tra điều kiện và truy xuất kết quả từ CSTT. Nhóm chạy lại cả hai model qua Kaggle Model Proxy ngày 23/12/2026.

Hai model là `google/gemini-3-flash-preview` và `openai/gpt-5.4-nano-2026-03-17`.

| Tập | Hợp lệ đợt chính | Sau bổ sung | Lần gửi | Trong đó thử lại |
|---|---:|---:|---:|---:|
| IT100 v1.1 | 194/200 | 200/200 | 257 | 57 |
| Holdout-30 | 59/60 | 60/60 | 74 | 14 |
| RealWorld-50 | 100/100 | 100/100 | 129 | 29 |
| **Tổng Hybrid** | **353/360** | **360/360** | **460** | **100** |

Đợt chính giới hạn bốn lần thử cho mỗi tổ hợp tập, ID và model. Đợt bổ sung chỉ khôi phục 7 phản hồi Hybrid GPT lỗi kỹ thuật. Nhóm giữ phản hồi hợp lệ đầu tiên, không chọn theo điểm. **360/360** là số dự đoán hợp lệ về kỹ thuật.

## 6.2. Kết quả chính thức của ba phương pháp

**Bảng dùng trên slide chính.** Strict Pass yêu cầu đúng trạng thái và các trường bắt buộc của từng câu. Với câu cần kết luận, kiểm tra đồng thời chế tài, tập căn cứ và URL. Với câu cần hỏi lại, kiểm tra các dữ kiện cần hỏi. Lỗi kỹ thuật tính là trượt, giữ nguyên mẫu số.

| Cấu hình | IT100 v1.1 đợt chính | Holdout-30 đợt chính | Trong đó, câu cần kết luận trên Holdout |
|---|---:|---:|---:|
| Rule-based + Knowledge Base | 36/100 | 7/30 | 1/22 |
| LLM-only Gemini | 11/100 | 7/30 | 0/22 |
| LLM-only GPT | 4/100 | 3/30 | 0/22 |
| **Hybrid Gemini** | **78/100** | **20/30** | **13/22** |
| Hybrid GPT | 36/100 | 8/30 | 2/22 |

**Cách trình bày.** Hybrid Gemini đạt 20/30 (66,67%) trên Holdout-30, gồm 13 câu kết luận đúng, 3 câu hỏi lại đúng và 4 câu từ chối đúng. Xét riêng câu cần kết luận, tỷ lệ đạt là 13/22 (59,09%). Không gọi 66,67% là độ chính xác về mức phạt.

**Sau bổ sung**, Hybrid GPT đạt 39/100 trên IT100 và vẫn đạt 8/30 trên Holdout. Các cấu hình khác giữ nguyên điểm. Tách dòng này khỏi bảng đợt chính.

## 6.3. Error Analysis và Ablation Study

* **Over-clarification.** Trong 9 câu đủ dữ kiện mà Hybrid Gemini vẫn hỏi lại trên Holdout-30, 6 câu liên quan đến `confirm` (H003, H011, H015, H017, H025, H028), 2 câu còn nhiều ứng viên (H008, H012) và 1 câu xung đột về ngày (H019). Câu trượt thứ mười là H022, cần hỏi lại nhưng thiếu trường ngày xảy ra.
* **LLM-only.** Gemini đúng chế tài ở 7/22 câu nhưng không khớp đủ tập căn cứ ở câu nào. GPT hỏi lại cả 22 câu cần kết luận. Cả hai đạt 0/22 theo Strict Pass.
* **So sánh cùng giao thức đợt chính.** Từ v1 sang v2, Rule-based đạt 35 → 36 trên IT100 và 7 → 7 trên Holdout. Hybrid Gemini đạt 81 → 78 và 20 → 20. Hybrid GPT đạt 41 → 36 và 12 → 8. Hai cấu hình Hybrid cùng đạt IT066 ở v2 nhưng hỏi lại IT044 và IT055 dù đã có giới hạn tốc độ. Cả hai vẫn hỏi lại IT036. Đầu ra LLM cũng có thể thay đổi giữa hai lần chạy.
* **Ablation Study của v1.** Rule-based trên IT100 đạt 33/100 khi tắt Embedding Search và 35/100 khi bật. Chênh lệch 2 điểm phần trăm chỉ áp dụng cho thí nghiệm v1. Chưa có phép tắt riêng thành phần này trên v2.

## 6.4. RealWorld-50 và giới hạn đánh giá

Bộ câu hỏi gồm 33 Retrieval, 10 Boundary và 7 Other. Intent đo khả năng nhận diện ý định và vai trò. Handling xét cách xử lý dữ kiện, ngoại lệ và các ý độc lập. Grounding kiểm tra căn cứ khi có kết luận. Mỗi tiêu chí chỉ tính những mẫu có thể chấm.

| Hybrid v2 | Intent | Handling | Grounding | `clarify` | `no_data` |
|---|---:|---:|---:|---:|---:|
| Gemini | 42/48 | 15/50 | N/A | 42 | 8 |
| GPT | 20/42 | 8/50 | N/A | 19 | 31 |

Cả hai cấu hình đều đạt Handling 0/10 ở nhóm Boundary. Không có câu nào đưa ra kết luận để chấm Grounding, nên ghi N/A. Trong 100 phiếu, nhóm giữ 66 phiếu v1 trùng ID, model và `review_hash`, dùng AI rà soát 34 phiếu còn lại theo rubric. Chưa có thẩm định độc lập của chuyên gia. Không diễn giải rubric thành độ chính xác pháp lý.

**Gợi ý trình chiếu.** Dùng bảng 6.2 hoặc biểu đồ cột nhóm từ hai cột đợt chính, quy về phần trăm và ghi mẫu số. Tách bảng RealWorld-50 sang trang riêng. Các hình trong `results/official_v1/evaluation/` chỉ dùng khi ghi rõ thí nghiệm v1.

---

# 7. TỔNG KẾT

## 7.1. Về lý thuyết

* Nghiên cứu và áp dụng quy trình xây dựng hệ cơ sở tri thức.
* Phân tích và phân loại tri thức trong lĩnh vực giao thông đường bộ.
* Xây dựng mô hình biểu diễn tri thức kết hợp đồ thị tri thức và luật dẫn.
* Xây dựng bộ suy diễn hướng dữ liệu trên tập quy tắc ứng viên.
* Tích hợp mô hình ngôn ngữ lớn vào quá trình phân tích câu hỏi.

## 7.2. Về dữ liệu

* Thu thập và chuẩn hóa 300 trường hợp xử phạt giao thông.
* Xây dựng 306 phiên bản quy tắc.
* Xây dựng Knowledge Graph gồm 2.622 đỉnh và 4.286 cạnh. Có 121/300 luật chứa điều kiện `confirm`.
* Tổ chức Regression-61, IT100 v1.1, Holdout-30 và RealWorld-50 cho các mục đích đánh giá khác nhau.

## 7.3. Về sản phẩm

Xây dựng hệ thống hỏi đáp luật giao thông bằng tiếng Việt với các chức năng:

* Phân tích câu hỏi và xác định hành vi.
* Hỏi bổ sung dữ kiện.
* Kiểm tra điều kiện và ngoại lệ.
* Truy xuất chế tài và căn cứ pháp lý.
* Trực quan hóa đồ thị tri thức.
* Giải thích kết quả suy diễn.

## 7.4. Về thực nghiệm

Hybrid Gemini đạt Strict Pass cao nhất trong năm cấu hình trên cả IT100 v1.1 và Holdout-30. Trong đợt chính, Hybrid Gemini đạt 78/100 trên IT100 v1.1. Trên Holdout-30, phương pháp này đạt 20/30 so với 7/30 của Rule-based và 7/30 của LLM-only Gemini. Trong 22 câu cần kết luận, Hybrid Gemini đạt 13 câu. Hỏi lại quá mức vẫn là nguồn lỗi chính.

Ở RealWorld-50, Hybrid Gemini đạt Handling 15/50. Khi gặp câu hỏi thực tế, nhận diện được hành vi mới là bước đầu. Hệ thống còn phải xử lý đúng vai trò, thông tin thiếu và giới hạn của CSTT.

## 7.5. Hạn chế và hướng phát triển

### Hạn chế

* Phạm vi dữ liệu và số lượng phiên bản lịch sử còn giới hạn.
* Một số điều kiện pháp lý phức tạp cần người dùng xác nhận.
* Khả năng xử lý các cách diễn đạt mới và tình huống thiếu ngữ cảnh chưa đồng đều.
* Holdout-30 có quy mô nhỏ, RealWorld-50 tập trung nguồn và chưa có thẩm định độc lập. Bản demo mới xử lý tốc độ nhiều lượt nhưng chưa nhận diện ổn định mọi cách nêu giới hạn.

### Hướng phát triển

* Mở rộng phạm vi và tăng cường khả năng cập nhật cơ sở tri thức.
* Nâng cao mức độ tự động hóa quá trình kiểm tra điều kiện.
* Cải thiện khả năng phân tích ngữ nghĩa và xử lý hội thoại nhiều lượt.
* Vì đã mở nhãn Holdout-30 ở v1, cần chuẩn bị tập Holdout mới để đánh giá độc lập.

---

# 8. DEMO HỆ THỐNG

## 8.1. Demo 1 – Xử lý câu hỏi thiếu thông tin

### Câu hỏi

> Tôi vượt đèn đỏ thì bị phạt bao nhiêu?

### Nội dung minh họa

* Nhận diện hành vi.
* Phát hiện thông tin còn thiếu.
* Yêu cầu người dùng bổ sung dữ kiện.
* Lựa chọn quy tắc phù hợp.
* Hiển thị chế tài, căn cứ và vết suy diễn.

### Thông tin bổ sung

* Phương tiện ô tô.
* Dùng ngày tham khảo 10/11/2026 được hiển thị sẵn hoặc chọn **Đổi ngày** nếu có ngày cụ thể.
* Không gây tai nạn.

### Kết quả

Hệ thống xác định trường hợp OT06 và hiển thị các chế tài tương ứng.

Mở đồ thị tri thức để minh họa mối quan hệ giữa hành vi, quy tắc, chế tài và căn cứ pháp lý.

## 8.2. Demo 2 – Thay đổi ngữ cảnh của cùng một hành vi

### Câu hỏi

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 và gây tai nạn.

### Kết quả so sánh

|Thông tin|Không gây tai nạn|Gây tai nạn|
|---|---|---|
|Phương tiện|Ô tô|Ô tô|
|Hành vi|Vượt đèn đỏ|Vượt đèn đỏ|
|Mã quy tắc|OT06|GT-6-10-B|
|Mức phạt|18–20 triệu đồng|20–22 triệu đồng|
|Điểm GPLX bị trừ|4 điểm|10 điểm|
|Căn cứ tiền phạt|Điểm b Khoản 9|Điểm b Khoản 10|
|Căn cứ trừ điểm|Điểm b Khoản 16|Điểm d Khoản 16|

Hai cột trên đều dùng Điều 6 Nghị định 168/2024/NĐ-CP theo dữ liệu nhóm. Đổi đúng một dữ kiện về hậu quả, sau đó mở Inference Trace để so sánh quy tắc và căn cứ.

## 8.3. Demo 3 – Xử lý trường hợp ngoại lệ

### Câu hỏi

> Tôi lái ô tô vượt đèn đỏ ngày 10/11/2026 vì CSGT cho tôi đi, không gây tai nạn.

### Kết quả

* Hệ thống nhận diện thông tin liên quan đến hiệu lệnh của người điều khiển giao thông.
* Kiểm tra điều kiện ngoại lệ.
* Trả về trạng thái `excluded` đối với quy tắc đèn tín hiệu đang xét.
* Hiển thị nguyên nhân loại trừ và căn cứ liên quan.

## 8.4. Demo 4 – Tốc độ trên cao tốc và hội thoại nhiều lượt

> Tôi chạy xe trên cao tốc tốc độ 60 km/h thì có bị phạt không?

1. Chạy **Mẫu câu + cơ sở tri thức** trên bản demo mới. Hệ thống giữ vận tốc 60 km/h và hỏi loại xe cùng giới hạn tốc độ. Riêng con số 60 chưa đủ để kết luận.
2. Chọn ô tô. Giả định người dùng cung cấp tốc độ tối đa 50 km/h trong một tình huống kiểm thử. Để trống tốc độ tối thiểu và bấm **Xem kết quả**. Đây là giả định thử thuật toán, không suy ra giới hạn của một tuyến đường cụ thể.
3. Xác nhận không gây tai nạn. Mở Inference Trace và chỉ ra phép tính 60 − 50 = 10 km/h, quy tắc OT05. Dùng **Thông tin đã bổ sung** nếu cần đổi dữ kiện.
4. Giải thích giới hạn của demo. Hệ thống chưa tự xác minh tuyến đường, biển báo hoặc quyền lưu thông của mọi loại xe. Không tự đặt giới hạn nếu người dùng chưa cung cấp.

**Kiểm tra biên tốc độ dự phòng**
### Trường hợp 1

> Tôi chạy ô tô 80 km/h trên đoạn đường giới hạn 60 km/h ngày 10/11/2026, không gây tai nạn.

### Trường hợp 2

> Tôi chạy ô tô 81 km/h trên đoạn đường giới hạn 60 km/h ngày 10/11/2026, không gây tai nạn.

### Kết quả

|Tiêu chí|Trường hợp 1|Trường hợp 2|
|---|---:|---:|
|Tốc độ thực tế|80 km/h|81 km/h|
|Tốc độ giới hạn|60 km/h|60 km/h|
|Mức vượt|20 km/h|21 km/h|
|Mã quy tắc|OT05|GT-6-6-A|

Minh họa khả năng xử lý dữ kiện định lượng và kiểm tra các giá trị tại biên của điều kiện áp dụng.

---

# Mục lục tổng hợp để duyệt

|Phần|Nội dung|Số mục nhỏ|
|---|---|---:|
|1|Giới thiệu đề tài|5|
|2|Thu thập tri thức|6|
|3|Thiết kế cơ sở tri thức|4|
|4|Thiết kế bộ suy diễn|4|
|5|Thiết kế giao diện và cài đặt|4|
|6|Kiểm thử và đánh giá|4|
|7|Tổng kết|5|
|8|Demo hệ thống|4|
||**Tổng cộng**|**36**|

---

**Hướng dẫn bàn giao** Có thể gộp các mục nhỏ khi thiết kế slide. Ưu tiên một ví dụ xuyên suốt OT06, hình Knowledge Graph, sơ đồ bộ suy diễn, bảng Holdout-30 và phần demo hỏi lại. Dành bảng chi tiết Regression-61, rubric và ca kiểm tra biên cho phụ lục nếu thiếu thời gian.

**Nguồn đối chiếu trong dự án**

* Tri thức và kiểm tra TH3 lấy từ `data/300_loi_giao_thong.xlsx` và `results/validation/consistency.json`.
* Phiên bản và giao thức nằm trong `release/official_v2.json` và `BENCHMARK_V2.md`.
* Trong `results/official_v2/`, dùng `REPORT.md`, `strict_metrics.csv` (lọc `primary` cho bảng chính), `usage.csv` và `rw50_summary.json`.
* Chạy `python -B official_v2.py` để kiểm tra phiên bản và `python -B score_v2.py` để chấm lại offline từ checkpoint. Chỉ tham chiếu `results/official_v1/` cho phần so sánh lịch sử và Ablation Study.
