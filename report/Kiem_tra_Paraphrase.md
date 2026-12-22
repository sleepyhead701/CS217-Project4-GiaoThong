# Kiểm tra độ nhạy của Rule-based với cách diễn đạt

12 câu do người rà soát soạn sau khi xem bộ regression, giữ nhãn của từng câu tham chiếu. Đây là phép thử có chủ đích, không phải test set độc lập. Chạy offline bằng Engine.answer và benchmark.score, không truyền dữ kiện bổ sung.

Câu gốc đạt 12/12. Câu diễn đạt lại đạt 8/12.


| Mã | Câu gốc | Câu diễn đạt lại | Trạng thái mới | Đạt |
|---|---|---|---|---|
| EV004 | Tôi lái ô tô vượt đèn đỏ ngày 01/01/2025, không gây tai nạn. | Ngày 01/01/2025, tôi lái xe hơi đi qua giao lộ khi đèn đang đỏ, không gây tai nạn. | answer | Có |
| EV007 | Tôi lái mô tô vượt đèn đỏ ngày 10/11/2026, không gây tai nạn. | Ngày 10/11/2026, tôi điều khiển mô tô vượt đèn đỏ nhưng không gây tai nạn. | answer | Có |
| EV009 | Tôi đi xe đạp vượt đèn đỏ ngày 10/11/2026. | Hôm 10/11/2026 tôi đạp xe qua ngã tư lúc đèn tín hiệu đã chuyển sang đỏ. | clarify | Không |
| EV012 | Tôi lái ô tô chạy 70 km/h ở đoạn giới hạn 60 km/h ngày 10/11/2026, không gây tai nạn. | Ngày 10/11/2026 tôi cầm lái ô tô, chạy 70 km/h ở nơi chỉ được phép chạy 60 km/h và không gây tai nạn. | no_data | Không |
| EV014 | Tôi lái ô tô chạy 80,01 km/h ở đoạn giới hạn 60 km/h ngày 10/11/2026, không gây tai nạn. | Ô tô tôi lái ngày 10/11/2026 có tốc độ 80,01 km/h trong khi mức tối đa là 60 km/h. Tôi không gây tai nạn. | no_data | Không |
| EV017 | Tôi lái mô tô quá tốc độ 20 km/h ngày 10/11/2026, không gây tai nạn. | Ngày 10/11/2026, mô tô tôi lái vượt tốc độ quy định 20 km/h và không gây tai nạn. | answer | Có |
| EV018 | Tôi lái ô tô trên đường, đo nồng độ cồn 0,25 mg/L khí thở ngày 10/11/2026. | Ngày 10/11/2026 tôi lái ô tô trên đường, kết quả đo nồng độ cồn trong khí thở là 0,25 mg/L. | answer | Có |
| EV019 | Tôi lái ô tô trên đường, đo nồng độ cồn 0,251 mg/L khí thở ngày 10/11/2026. | Hôm 10/11/2026, khi đang lái xe hơi trên đường, tôi được đo nồng độ cồn 0,251 mg/L khí thở. | answer | Có |
| EV027 | Ngày 14/08/2026, ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau và không dùng thiết bị an toàn. | Hôm 14/08/2026 tôi dùng ô tô gia đình chở con 8 tuổi, cao 120 cm, ở ghế sau mà không sử dụng thiết bị an toàn cho bé. | answer | Có |
| EV028 | Ngày 15/08/2026, ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau và không dùng thiết bị an toàn. | Ô tô gia đình chở bé 8 tuổi cao 120 cm ngồi sau, không dùng thiết bị an toàn vào ngày 15/08/2026. | answer | Có |
| EV033 | Tôi lái ô tô không thắt dây an toàn khi đang chạy trên đường ngày 10/11/2026. | Ngày 10/11/2026, khi lái ô tô đang chạy trên đường tôi đã không cài dây an toàn. | clarify | Không |
| EV034 | Tôi lái mô tô không đội mũ bảo hiểm ngày 10/11/2026. | Ngày 10/11/2026 tôi điều khiển mô tô mà không đội mũ bảo hiểm. | answer | Có |
