# Tệp đối chiếu của RC2

Bản gốc được xác định bằng [manifest bộ đề](../dataset/manifest.json) và [khóa thực nghiệm](../execution.lock.json). Thư mục này lưu nguyên byte của giao diện trước khi tích hợp V3 (`app.py.txt`) và các tệp JSON, JSONL cũ phục vụ kiểm tra độ trùng. Chúng không được nạp vào ứng dụng để trả lời.

Từ thư mục dự án, chạy `python -B -X utf8 benchmark_300/verify_rc2_source.py --audit` để kiểm tra. Lệnh ghép các tệp này với phần nguồn không đổi vào thư mục tạm theo đúng đường dẫn ban đầu. Tùy chọn `--strict-env` yêu cầu đủ các gói và đúng phiên bản của lần chạy RC2. Các lệnh gốc `validate_dataset.py` và `release_lock.py` kiểm tra bố cục RC2, nên không chạy trực tiếp trên cây thư mục V3.
