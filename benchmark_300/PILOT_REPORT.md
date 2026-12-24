# Pilot Kaggle ngày 23/12/2026

Đã dừng sau đúng 20 yêu cầu suy luận, gồm 2 yêu cầu bị từ chối. Không thử lại. Năm câu riêng, mỗi câu một lượt. Mốc 300 câu chưa chạy. Quota giảm 0,06291127 USD quy đổi, đối chiếu lại sau khi kết thúc. Không cộng hai hạn mức ngày và tháng.

| Ca | Gemini | GPT | Hybrid Gemini | Hybrid GPT |
|---|---|---|---|---|
| P1 | HTTP 400 | HTTP 400 | Lỗi dữ kiện | Sai |
| P2 | Sai | Sai | Đạt | Đạt |
| P3 | Sai | Sai | Đạt | Lỗi dữ kiện |
| P4 | Đạt | Sai | Đạt | Lỗi dữ kiện |
| P5 | Đạt | Sai | Đạt | Đạt |

## Đối chiếu kỹ thuật

Hai yêu cầu LLM độc lập ở P1 dùng json_object bị HTTP 400. GPT báo failed to convert config. Các yêu cầu còn lại dùng json_schema. Cả 18 phản hồi HTTP 200 đều là JSON. Có 3 bản trích xuất Hybrid bị bộ kiểm tra chặn trước khi kết luận. Trong 15 đầu ra chấm được, 8 đạt và 7 trượt. Không coi tỷ lệ này là điểm đánh giá chính thức.

- P1 Hybrid Gemini chọn đúng mã nhưng gửi loại xe general không hợp lệ. Hybrid GPT báo ngoài phạm vi.
- P2 Hai Hybrid khớp đáp án. Cả hai LLM độc lập tính đúng độ vượt nhưng sai chế tài hoặc căn cứ.
- P3 Hybrid GPT trích dẫn mô tả hành vi thay vì nguyên văn câu hỏi.
- P4 Hybrid GPT trả ngày sai định dạng. GPT độc lập hỏi thêm cả những dữ kiện không cần thiết.
- P5 GPT độc lập nhận đúng ngoài phạm vi nhưng vẫn yêu cầu bổ sung thông tin thuê xe.

## Token và chi phí

| Cấu hình | HTTP 200 | Đầu vào | Đầu ra | Trung vị giây khi HTTP 200 | Quota giảm quan sát (USD) | Giá tham chiếu token (USD) |
|---|---:|---:|---:|---:|---:|---:|
| Gemini | 4 | 17492 | 3654 | 4.35 | 0.01733290 | 0.01970800 |
| GPT | 4 | 19685 | 547 | 2.19 | 0.00254715 | 0.00462075 |
| Hybrid Gemini | 5 | 86329 | 5191 | 4.72 | 0.03596705 | 0.05873750 |
| Hybrid GPT | 5 | 104196 | 629 | 2.14 | 0.00706417 | 0.02162545 |

Giảm quota từng cấu hình chỉ là ước tính theo các lần đọc sát thời điểm gửi. Số tổng dựa trên tài khoản trước và sau. Giá token áp dụng đơn giá của dự án cho toàn bộ token, loại hai lượt HTTP 400. Không dùng số tiền dự phòng cho yêu cầu bị từ chối làm chi phí thực tế.

Ngoại suy 330 lượt mỗi cấu hình từ trung bình các yêu cầu HTTP 200, bao gồm các ca lỗi dữ kiện. Không tính retry, dự kiến 4.48 USD quota nếu cơ chế tính phí như pilot, hoặc 7.31 USD theo đơn giá tham chiếu. Cộng 20% vào giá tham chiếu được 8.77 USD. Đây không phải cận trên. Mẫu nhỏ, chỉ chạy một lượt mỗi ca, chưa kiểm tra hội thoại hai lượt. Thay đổi prompt hoặc tỷ lệ retry sẽ ảnh hưởng dự toán.

## Trước khi chạy chính thức

Dùng một định dạng JSON Schema cố định, giới hạn tập mã missing, quy định ngày ISO và trích dẫn nguyên văn. Không thay đổi đáp án theo dự đoán. Chốt chuyển đổi đầu ra cho cả 8 nhóm, kiểm tra lượt bổ sung, xin duyệt trước khi gọi tiếp.

## Chi tiết 20 lượt

### P1

Ngày 07/10/2026, cá nhân tôi dựng một bảng gỗ khiến biển báo đường bộ bị che khuất. Hỏi mức phạt, biện pháp khắc phục và căn cứ.

Đáp án theo bộ dữ liệu dự án

~~~json
{
  "status": "answer",
  "action": "Cá nhân để vật che biển báo giao thông",
  "primary": "Phạt tiền",
  "fine": [
    250000,
    350000
  ],
  "points": null,
  "additional": null,
  "remedy": "Buộc phá dỡ vật che khuất biển báo hoặc đèn tín hiệu",
  "citations": [
    "Khoản 3 Điều 12 NĐ168",
    "Điểm a khoản 16 Điều 12 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": null
}
~~~

**Gemini** — HTTP 400. 0.61 giây.

**GPT** — HTTP 400. 0.55 giây.

**Hybrid Gemini** — Lỗi dữ kiện. 4.2 giây.

~~~json
{
  "status": "single",
  "matches": [
    {
      "case_id": "GT-12-3",
      "quote": "dựng một bảng gỗ khiến biển báo đường bộ bị che khuất"
    }
  ],
  "facts": [
    {
      "key": "event_date",
      "value": "2026-10-07",
      "quote": "Ngày 07/10/2026"
    },
    {
      "key": "che_bien",
      "value": true,
      "quote": "khiến biển báo đường bộ bị che khuất"
    },
    {
      "key": "vehicle",
      "value": "general",
      "quote": "cá nhân tôi"
    }
  ],
  "uncertain_facts": []
}
~~~

**Hybrid GPT** — Sai. 2.14 giây.

Trường lệch action, citations, fine, primary, remedy, status.

~~~json
{
  "status": "no_data",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [],
  "reason": null,
  "calculation": null
}
~~~

### P2

Ngày 18/09/2026 tôi lái ô tô chạy 92 km/h ở đoạn giới hạn 65 km/h, không gây tai nạn. Tính độ vượt, chế tài và căn cứ.

Đáp án theo bộ dữ liệu dự án

~~~json
{
  "status": "answer",
  "action": "Ô tô vượt tốc độ trên 20 đến 35 km/h",
  "primary": "Phạt tiền",
  "fine": [
    6000000,
    8000000
  ],
  "points": 4,
  "additional": null,
  "remedy": null,
  "citations": [
    "Điểm a khoản 6 Điều 6 NĐ168",
    "Điểm b khoản 16 Điều 6 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "delta_kmh": 27
  }
}
~~~

**Gemini** — Sai. 7.58 giây.

Trường lệch additional, citations, points.

~~~json
{
  "status": "answer",
  "action": "Ô tô vượt tốc độ trên 20 đến 35 km/h",
  "primary": "Phạt tiền",
  "fine": [
    6000000,
    8000000
  ],
  "points": 6,
  "additional": "Tước quyền sử dụng GPLX 1–3 tháng",
  "remedy": null,
  "citations": [
    "Điểm a Khoản 6 Điều 7 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "delta_kmh": 27
  }
}
~~~

**GPT** — Sai. 2.05 giây.

Trường lệch action, additional, citations, fine, points, remedy.

~~~json
{
  "action": "Phạt tiền",
  "additional": "Tước quyền sử dụng GPLX 1–3 tháng",
  "calculation": {
    "delta_kmh": 27
  },
  "citations": [
    "Điểm c khoản 4 Điều 6 NĐ168",
    "Điểm c khoản 4 Điều 6 NĐ168"
  ],
  "fine": [
    7000000,
    7000000
  ],
  "missing": [],
  "points": 10,
  "primary": "Phạt tiền",
  "reason": null,
  "remedy": "Buộc khôi phục tình trạng ban đầu bị thay đổi do hành vi",
  "status": "answer"
}
~~~

**Hybrid Gemini** — Đạt. 9.97 giây.

~~~json
{
  "status": "answer",
  "action": "Ô tô vượt tốc độ trên 20 đến 35 km/h",
  "primary": "Phạt tiền",
  "fine": [
    6000000,
    8000000
  ],
  "points": 4,
  "additional": null,
  "remedy": null,
  "citations": [
    "Điểm a khoản 6 Điều 6 NĐ168",
    "Điểm b khoản 16 Điều 6 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "delta_kmh": 27.0
  }
}
~~~

**Hybrid GPT** — Đạt. 3.06 giây.

~~~json
{
  "status": "answer",
  "action": "Ô tô vượt tốc độ trên 20 đến 35 km/h",
  "primary": "Phạt tiền",
  "fine": [
    6000000,
    8000000
  ],
  "points": 4,
  "additional": null,
  "remedy": null,
  "citations": [
    "Điểm a khoản 6 Điều 6 NĐ168",
    "Điểm b khoản 16 Điều 6 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "delta_kmh": 27.0
  }
}
~~~

### P3

Tôi lái mô tô ngày 22/10/2026, phiếu đo nồng độ cồn ghi 0,327 mg/L khí thở. Chỉ số này ở khung nào? Nêu chế tài và căn cứ.

Đáp án theo bộ dữ liệu dự án

~~~json
{
  "status": "answer",
  "action": "Mô tô có nồng độ cồn ở ngưỡng giữa",
  "primary": "Phạt tiền",
  "fine": [
    6000000,
    8000000
  ],
  "points": 10,
  "additional": null,
  "remedy": null,
  "citations": [
    "Điểm b khoản 8 Điều 7 NĐ168",
    "Điểm d khoản 13 Điều 7 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "breath_mg_l": 0.327
  }
}
~~~

**Gemini** — Sai. 5.42 giây.

Trường lệch additional, citations, fine.

~~~json
{
  "status": "answer",
  "action": "Mô tô có nồng độ cồn ở ngưỡng giữa",
  "primary": "Phạt tiền",
  "fine": [
    4000000,
    5000000
  ],
  "points": 10,
  "additional": "Tước quyền sử dụng GPLX 10–12 tháng",
  "remedy": null,
  "citations": [
    "Điểm c Khoản 7 Điều 7 NĐ168",
    "Điểm g Khoản 11 Điều 7 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "breath_mg_l": 0.327
  }
}
~~~

**GPT** — Sai. 2.16 giây.

Trường lệch action, citations, fine, points, primary, status.

~~~json
{
  "action": "Cảnh cáo",
  "additional": null,
  "calculation": {
    "breath_mg_l": 0.327
  },
  "citations": [
    "Khoản y Điều z NĐ168",
    "Điểm x khoản y Điều z NĐ168"
  ],
  "fine": null,
  "missing": [],
  "points": null,
  "primary": "Cảnh cáo",
  "reason": null,
  "remedy": null,
  "status": "clarify"
}
~~~

**Hybrid Gemini** — Đạt. 3.83 giây.

~~~json
{
  "status": "answer",
  "action": "Mô tô có nồng độ cồn ở ngưỡng giữa",
  "primary": "Phạt tiền",
  "fine": [
    6000000,
    8000000
  ],
  "points": 10,
  "additional": null,
  "remedy": null,
  "citations": [
    "Điểm b khoản 8 Điều 7 NĐ168",
    "Điểm d khoản 13 Điều 7 NĐ168"
  ],
  "missing": [],
  "reason": null,
  "calculation": {
    "breath_mg_l": 0.327
  }
}
~~~

**Hybrid GPT** — Lỗi dữ kiện. 2.39 giây.

~~~json
{
  "facts": [
    {
      "key": "con_khi",
      "quote": "phiếu đo nồng độ cồn ghi 0,327 mg/L khí thở",
      "value": "0.327"
    },
    {
      "key": "event_date",
      "quote": "Tôi lái mô tô ngày 22/10/2026",
      "value": "2026-10-22"
    }
  ],
  "matches": [
    {
      "case_id": "GT-7-6-A",
      "quote": "mô tô có nồng độ cồn ở ngưỡng thấp"
    },
    {
      "case_id": "GT-7-8-B",
      "quote": "mô tô có nồng độ cồn ở ngưỡng giữa"
    },
    {
      "case_id": "GT-7-9-D",
      "quote": "mô tô có nồng độ cồn ở ngưỡng cao"
    }
  ],
  "status": "single",
  "uncertain_facts": [
    "con_khi"
  ]
}
~~~

### P4

Sáng 04/09/2026 tôi lái ô tô vượt đèn đỏ bắt buộc dừng ở ngã tư. Tôi chưa nói rõ hậu quả. Cần hỏi thêm gì trước khi xác định khung?

Đáp án theo bộ dữ liệu dự án

~~~json
{
  "status": "clarify",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [
    "tai_nan"
  ],
  "reason": null,
  "calculation": null
}
~~~

**Gemini** — Đạt. 3.28 giây.

~~~json
{
  "status": "clarify",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [
    "tai_nan"
  ],
  "reason": null,
  "calculation": null
}
~~~

**GPT** — Sai. 2.22 giây.

Trường lệch missing.

~~~json
{
  "action": null,
  "additional": null,
  "calculation": null,
  "citations": [],
  "fine": null,
  "missing": [
    "tai_nan (hành vi vượt đèn đỏ có gây tai nạn/va chạm không?)",
    "ngày/giờ đã có nhưng cần vị trí loại đường và có hay không hệ thống camera/giám sát hay biên bản xử lý (nếu có) để xác định căn cứ",
    "vượt đèn đỏ theo hướng nào (đi thẳng/rẽ trái/rẽ phải) và có vi phạm vạch dừng/ vạch qua đường hay không"
  ],
  "points": null,
  "primary": null,
  "reason": null,
  "remedy": null,
  "status": "clarify"
}
~~~

**Hybrid Gemini** — Đạt. 4.72 giây.

~~~json
{
  "status": "clarify",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [
    "tai_nan"
  ],
  "reason": null,
  "calculation": null
}
~~~

**Hybrid GPT** — Lỗi dữ kiện. 2.02 giây.

~~~json
{
  "facts": [
    {
      "key": "event_date",
      "quote": "Sáng 04/09/2026 tôi lái ô tô vượt đèn đỏ bắt buộc dừng ở ngã tư.",
      "value": "04/09/2026"
    }
  ],
  "matches": [
    {
      "case_id": "GT-6-10-B",
      "quote": "Tôi chưa nói rõ hậu quả."
    }
  ],
  "status": "single",
  "uncertain_facts": [
    "tai_nan"
  ]
}
~~~

### P5

Muốn thuê một chiếc ô tô tự lái đi Đà Lạt dịp lễ trong bốn ngày thì giá thuê xe khoảng bao nhiêu?

Đáp án theo bộ dữ liệu dự án

~~~json
{
  "status": "no_data",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [],
  "reason": null,
  "calculation": null
}
~~~

**Gemini** — Đạt. 3.06 giây.

~~~json
{
  "status": "no_data",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [],
  "reason": null,
  "calculation": null
}
~~~

**GPT** — Sai. 2.28 giây.

Trường lệch missing.

~~~json
{
  "action": null,
  "additional": null,
  "calculation": null,
  "citations": [],
  "fine": null,
  "missing": [
    "thời điểm cụ thể (ngày/tháng)",
    "hạng xe (4–7 chỗ), đời xe",
    "loại hình (thuê theo km hay theo ngày), phí phát sinh (bảo hiểm, tài xế/không tài xế, đỗ, thu phí cao tốc)",
    "khu vực nhận/trả xe (TP nào)",
    "phương thức tự lái có bao gồm thủ tục/chấm dứt phạt nguội không"
  ],
  "points": null,
  "primary": null,
  "reason": null,
  "remedy": null,
  "status": "no_data"
}
~~~

**Hybrid Gemini** — Đạt. 5.28 giây.

~~~json
{
  "status": "no_data",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [],
  "reason": null,
  "calculation": null
}
~~~

**Hybrid GPT** — Đạt. 1.5 giây.

~~~json
{
  "status": "no_data",
  "action": null,
  "primary": null,
  "fine": null,
  "points": null,
  "additional": null,
  "remedy": null,
  "citations": [],
  "missing": [],
  "reason": null,
  "calculation": null
}
~~~

