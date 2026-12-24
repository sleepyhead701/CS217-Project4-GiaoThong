# Kiến trúc và luồng xử lý

## Từ câu hỏi đến quy tắc

1. [Giao diện](../app.py) giữ câu hỏi, thông tin đã xác nhận và ngày tham khảo riêng cho từng phiên. Khi đổi câu hỏi hoặc cấu hình, người dùng bấm Tra cứu để nhận kết quả mới.
2. [Bộ suy diễn V3](../traffic_engine_v3.py) kế thừa [bộ suy diễn nền](../engine.py). [Các mẫu bằng chứng](../traffic_evidence_v3.py) hỗ trợ kiểm tra hành vi, phủ định và tình huống chưa chắc chắn. Với Hybrid, [bộ phân tích LLM](../llm.py) trích xuất dữ kiện, mã ứng viên và đoạn trích nguồn. V3 kiểm tra lại dữ kiện trước khi chọn kết quả.
3. Hệ thống ưu tiên cụm từ đầy đủ. Nếu chưa có ứng viên khớp phương tiện, [LSA](../semantic_search.py) tìm mô tả tương đồng trong cơ sở tri thức. Hệ thống mở rộng nhóm quy tắc liên quan rồi lọc theo dữ kiện.
4. Các [luật dẫn](../rules.py) được kiểm tra theo chủ thể, điều kiện, ngoại lệ và hiệu lực. Nếu thông tin có thể làm đổi kết luận, hệ thống có thể yêu cầu bổ sung.
5. [Lớp hiển thị](../traffic_view.py) liên kết kết quả với phiên bản quy tắc, căn cứ và các bước suy diễn.

## Vì sao LSA chỉ chọn ứng viên?

TF-IDF sử dụng từ đơn và cặp từ. Truncated SVD tạo biểu diễn tối đa 128 chiều. Bước tìm kiếm sơ bộ yêu cầu ít nhất hai từ chung sau khi lọc và cosine từ 0,48. Bộ suy diễn lấy tối đa 12 kết quả để lọc phương tiện, giữ tối đa 4 ứng viên có điểm từ 0,57 và cách điểm cao nhất không quá 0,07 trước khi mở rộng nhóm.

Ví dụ VN127 hỏi về mô tô ba bánh lùi mà không phát tín hiệu. LSA tìm GT-7-1-C với cosine khoảng 0,971 trong lần kiểm tra. Điểm này đo độ gần giữa hai vector. Hệ thống vẫn phải kiểm tra điều kiện của quy tắc.

## Dữ liệu và kiểm tra

[knowledge.py](../knowledge.py) đọc [bảng Excel](../data/300_loi_giao_thong.xlsx) và dựng đồ thị có hướng. Bản [GraphML](../data/do_thi.graphml) phục vụ xem ngoài ứng dụng. Đồ thị có 13 loại đỉnh và 9 loại quan hệ. Trong 2.622 đỉnh có 652 cách diễn đạt, 531 điều kiện IF và 306 phiên bản quy tắc.

[Kiểm tra tính nhất quán](../results/validation/consistency.json) xét 16.144 cặp có thể so sánh và 25 nhóm khoảng. Có một cặp điều kiện có thể cùng thỏa, GT-6-13 và GT-6-14. Phạm vi kiểm tra này không bảo đảm hệ thống bao phủ mọi trường hợp thực tế.

## Tách ứng dụng và đánh giá

Demo dùng `EvidenceEngine(benchmark_defaults=False)`. Bộ chấm V3 có quy ước riêng cho một số tình huống thông thường khi không nêu tai nạn. Ứng dụng không tự bật quy ước này. Xem [phương pháp đánh giá](EVALUATION.md).
