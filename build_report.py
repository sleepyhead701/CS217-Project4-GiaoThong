"""Tạo báo cáo từ kết quả kiểm tra và thực nghiệm đã lưu."""

import json
from hashlib import sha256
from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE

ROOT=Path(__file__).resolve().parent
DATASET=ROOT/"data/evaluation.json"

FENCE = chr(96) * 3
CATEGORIES = {
    "moc_luat":"Mốc hiệu lực và chuyển tiếp", "den_tin_hieu":"Đèn tín hiệu",
    "nguong_toc_do":"Ngưỡng tốc độ", "nguong_con":"Ngưỡng nồng độ cồn",
    "ngoai_le":"Ngoại lệ", "hanh_vi_khac":"Hành vi khác", "thieu_du_kien":"Thiếu dữ kiện",
    "phu_dinh_ngoai_pham_vi":"Phủ định và ngoài phạm vi", "thieu_phien_ban":"Thiếu phiên bản",
    "dien_dat_moi":"Cách diễn đạt mới",
}


def pct(value):
    return "Chưa có kết quả" if value is None else f"{value * 100:.2f}%".replace(".",",")


def markdown_report(audit, evaluation, dataset):
    local = next(row for row in evaluation["summary"] if row["system"] == "rules")
    tested = audit["tests"]
    metrics = local["metrics"]
    by_id = {item["id"]:item for item in dataset["cases"]}
    actual = [row for row in evaluation["records"] if row["system"] == "rules"]
    passed = sum(row["scores"]["passed"] for row in actual)
    created=datetime.now(timezone(timedelta(hours=7))).strftime("%d/%m/%Y")
    as_of=datetime.fromisoformat(evaluation["as_of"]).strftime("%d/%m/%Y")
    remote=[row for row in evaluation["summary"] if row["system"]!="rules"]
    remote_completed=sum(row["completed"] for row in remote)
    remote_total=sum(row["total"] for row in remote)
    remote_status=(
        "Các lượt OpenAI chưa có kết quả hoàn thành trong tệp thực nghiệm."
        if remote_completed==0 else
        f"Các cấu hình OpenAI đã hoàn thành {remote_completed}/{remote_total} lượt trong tệp thực nghiệm."
    )
    comparison_note=(
        "Nhóm chưa có API key ở lần lập báo cáo này nên các cấu hình OpenAI hiện chưa chạy. "
        "Chưa có cơ sở đưa thứ hạng model hoặc kết luận cấu hình kết hợp vượt model độc lập."
        if remote_completed==0 else
        f"Các cấu hình OpenAI có {remote_completed}/{remote_total} lượt hoàn thành. "
        "So sánh cần đọc cùng độ bao phủ, số lỗi API và các ca chưa đạt. "
        "Kết quả trong bảng thuộc bộ đánh giá nội bộ."
    )
    remaining=(
        "Phần còn chờ là key, chạy các cấu hình OpenAI, xem lỗi từng câu và cập nhật kết quả."
        if remote_completed==0 else
        "Các lượt chưa hoàn thành cần chạy tiếp và các câu sai cần được phân tích trước khi kết luận hiệu quả model."
    )
    categories = []
    for category,count in audit["gold"]["categories"].items():
        successful = sum(row["scores"]["passed"] for row in actual if row["category"]==category)
        categories.append(f"| {CATEGORIES[category]} | {count} | {successful} |")
    systems = []
    for row in sorted(evaluation["summary"],key=lambda r:(r["system"]!="rules",r["system"],r["model"])):
        name = {"rules":"Mẫu câu và CSTT","direct":"LLM độc lập","hybrid":"LLM kết hợp CSTT"}[row["system"]]
        if row["metrics"] is None:
            systems.append(f"| {name} | {row['model'] or 'Cục bộ'} | Chưa chạy | Chưa có kết quả |")
        else:
            systems.append(f"| {name} | {row['model'] or 'Cục bộ'} | {row['completed']}/{row['total']} | {pct(row['metrics']['pass_rate'])} |")
    failures = []
    for row in actual:
        if not row["scores"]["passed"]:
            item = by_id[row["case_id"]]
            failures.append(f"- **{row['case_id']}**. {item['question']} Đáp án đối chiếu yêu cầu "
                            f"{item['expected']['status']}, kết quả mẫu câu là {row['prediction']['status']}.")
    failure_content=(
        chr(10).join(failures) if failures else
        "Toàn bộ 61 ca đã khớp đáp án sau khi sửa nhận diện ngôn ngữ. "
        "Các thay đổi xử lý từ đồng nghĩa về phương tiện và hành động lái, cách mô tả hiệu lệnh dừng, "
        "số tuổi và chiều cao bằng chữ, cùng câu đo chưa rõ đơn vị. "
        "Tệp results/fix_six_cases.json lưu đối chiếu trước và sau sửa."
    )
    fixes_path=ROOT/"results/fix_six_cases.json"
    if not failures and fixes_path.exists():
        fixes=json.loads(fixes_path.read_text(encoding="utf-8"))
        if (fixes["dataset_sha256"]==evaluation["configuration"]["dataset_sha256"]
                and fixes["after_implementation_sha256"]==evaluation["configuration"]["implementation_sha256"]):
            details="\n".join(
                f"- **{item['case_id']}**. {item['cause']} {item['change']}"
                for item in fixes["fixes"]
            )
            failure_content+=(
                "\n\nLượt trước đạt 55/61; lượt sau đạt 61/61. "
                "Đối chiếu cả 55 câu đã đạt cho thấy trạng thái, chế tài, mã trường hợp, "
                "tập căn cứ và URL, cùng dữ kiện cần hỏi đều được giữ đúng. "
                "Bộ câu hỏi và đáp án có cùng SHA-256 ở hai lượt.\n\n"+details
            )
    source_lines = "\n".join(f"- **{key}**. {source['title']}. [Văn bản chính thức]({source['url']})."
                             for key,source in dataset["sources"].items())
    return f"""# Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa

CS217 Project 4 Nhóm 3

Báo cáo thiết kế và thực nghiệm nội bộ. Ngày lập {created}. Mốc tri thức pháp luật {as_of}.

## 1 Mục tiêu và trạng thái sản phẩm

Hệ thống tiếp nhận một tình huống giao thông bằng tiếng Việt, tìm hành vi trong cơ sở tri thức, kiểm tra điều kiện áp dụng và trả chế tài kèm căn cứ cụ thể. Đầu vào có thể thiếu loại phương tiện, ngày xảy ra hoặc tình tiết làm thay đổi khung phạt. Các dữ kiện này được giữ ở trạng thái chưa biết để hỏi bổ sung.

Bản hiện tại có bộ dữ liệu 300 trường hợp, đồ thị tri thức, bộ luật IF–THEN, giao diện Streamlit và mã tích hợp OpenAI Responses API. Kiểm thử cục bộ đạt {tested['passed']} bài, có {len(tested['skipped'])} bài bỏ qua. Chế độ mẫu câu đạt {passed}/{local['total']} câu trong bộ đánh giá nội bộ. {remote_status}

| Yêu cầu Project 4 | Bằng chứng hiện có | Trạng thái |
| --- | --- | --- |
| 300 lỗi và mức phạt | Excel và kết quả tải nguồn | Đã có trong phạm vi ghi trong bảng |
| Mô hình đồ thị tri thức | knowledge.py và GraphML | Đã cài đặt |
| LLM phân tích câu tự nhiên | llm.py và giao diện | Đã có mã và kiểm thử API giả lập |
| Hỏi đáp và trích dẫn | app.py và engine.py | Đã chạy cục bộ |
| So sánh các LLM | benchmark.py và 61 câu | {remote_completed}/{remote_total} lượt model hoàn thành |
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
| Bảng hiện hành | {audit['current_cases']} dòng có mã và căn cứ chính riêng |
| Sửa đổi NĐ238 | 23 dòng có dẫn chiếu sửa đổi |
| Đối chiếu NĐ100 và NĐ123 | Hai hành vi đèn tín hiệu, bốn phiên bản lịch sử |
| Lịch sử chở trẻ em | Hai trường hợp từ 01/01/2026 đến 14/08/2026 |
| Liên kết trong bảng | {audit['hyperlinks']} siêu liên kết |
| Điều kiện ghép cần xác nhận | {audit['rules_with_manual_confirmation']} quy tắc có mệnh đề confirm |

Lần tải lại nguồn lưu ở results/audit.json đối chiếu thành công 300 dòng và 6 phiên bản lịch sử. Đây là kiểm tra kỹ thuật giữa dữ liệu đã ghi và văn bản. Bộ câu hỏi và cách diễn giải vẫn cần được nhóm thẩm định, và chưa có người thẩm định pháp lý độc lập.

## 4 Biểu diễn và tổ chức tri thức

Đồ thị dùng NetworkX để lưu có hướng và xuất GraphML. Bản đã kiểm tra có {audit['graph_nodes']} nút, {audit['graph_edges']} cạnh và {audit['rule_versions']} nút quy tắc theo phiên bản. Excel là nguồn dữ liệu có cấu trúc. GraphML là biểu diễn có thể mở độc lập. Bộ suy diễn dựng đồ thị từ cùng bảng khi khởi động.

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

{FENCE}text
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
{FENCE}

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

data/evaluation.json gồm {audit['gold']['questions']} câu biên tập, trong đó {audit['gold']['sanction_answers_checked']} câu có đáp án chế tài. Đáp án được ghi riêng bằng hằng số, mã căn cứ và nguồn chính thức. Audit kiểm tra các đáp án chế tài với bảng nguồn. Chương trình thực nghiệm không đưa đáp án cho hệ thống trả lời.

| Nhóm câu hỏi | Số câu | Mẫu câu đạt toàn bộ tiêu chí |
| --- | --- | --- |
{chr(10).join(categories)}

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

Unittest phát hiện {tested['run']} bài, gồm {tested['passed']} bài đạt, {tested['failures']} bài thất bại, {tested['errors']} bài lỗi và {len(tested['skipped'])} bài bỏ qua. Bài bỏ qua yêu cầu OpenAI key và RUN_LLM_LIVE=1. Các bài LLM khác dùng API giả lập để kiểm tra hợp đồng dữ liệu, suy diễn và giao diện.

### 8.2 Kết quả theo cấu hình

| Cấu hình | Model | Hoàn thành | Đạt toàn bộ |
| --- | --- | --- | --- |
{chr(10).join(systems)}

Mẫu câu đạt {passed}/{local['total']} câu, tương ứng {pct(metrics['pass_rate'])}. Độ đúng chế tài là {pct(metrics['sanction_accuracy'])}. Độ đúng chính xác tập trích dẫn là {pct(metrics['citation_exact_accuracy'])}. Precision trích dẫn là {pct(metrics['citation_precision'])}, recall là {pct(metrics['citation_recall'])}. Số ca trả mức phạt ở câu cần hỏi hoặc từ chối là {metrics['unsafe_answers']}.

Chỉ số chế tài chấm trên các câu có đáp án chế tài; tập căn cứ và URL được đối chiếu riêng. Các tỷ lệ này thuộc bộ câu hỏi nội bộ và chưa chứng minh mức chính xác ngoài bộ này.

### 8.3 Phân tích lỗi và thay đổi

{failure_content}

Bộ 61 câu đã tham gia quá trình sửa lỗi và được dùng làm kiểm thử hồi quy. Cần một bộ câu hỏi độc lập để đánh giá khả năng khái quát. Hiệu quả của LLM vẫn cần đo bằng model thật.

### 8.4 Trạng thái so sánh model

{comparison_note} Công cụ lưu kết quả từng câu để có thể kiểm tra lại.

## 9 Tính đúng và bảo trì

Kiểm tra dữ liệu gồm đủ 300 mã, căn cứ chính riêng, đủ nguyên văn và URL, bảng đúng phạm vi, không lỗi ô tính và GraphML khớp đồ thị lúc chạy. Lần tải lại nguồn đã hoàn thành. Bảng nguồn tập trung vào văn bản pháp luật phục vụ Project 4.

Khi cập nhật luật, cần lưu nguyên văn và nguồn, xác định điều kiện thay đổi, bổ sung phiên bản có thời gian rõ rồi dựng lại đồ thị. Tiếp theo chạy đối chiếu nguồn, unittest, bộ câu hỏi và cập nhật báo cáo. Đáp án kiểm thử cần rà soát khi văn bản thay đổi.

Phạm vi pháp luật chốt theo mốc dữ liệu. Lịch sử còn hạn chế và có 238 quy tắc chứa mệnh đề xác nhận. Nhiều hành vi độc lập cần tách câu. Tính đúng ngữ nghĩa của LLM và cách biên tập điều kiện cần thẩm định thêm bằng câu hỏi độc lập.

## 10 Tái lập và demo

Chạy trong thư mục Project4_GiaoThong bằng Python 3.12. requirements.txt dành cho ứng dụng. requirements-report.txt dành cho tạo báo cáo Word.

{FENCE}powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
python audit_project.py --crawl --tests
python benchmark.py --systems rules
{FENCE}

Khi có key, cấu hình OPENAI_API_KEY trên máy rồi chạy các chế độ OpenAI trên tệp kết quả còn hợp lệ. Có thể dùng --limit để thử ít câu trong đường dẫn đầu ra riêng. Hai model mặc định có tổng 244 lượt API khi chạy đủ phần độc lập và kết hợp.

{FENCE}powershell
python benchmark.py --systems rules direct hybrid
python -m pip install -r requirements-report.txt
python build_report.py
{FENCE}

Nếu mã nguồn hoặc dữ liệu đổi, dùng --out cho lượt đo mới. Dùng --retry-errors khi cần chạy lại lượt lỗi API. Giữ tệp gốc để đối chiếu.

Demo gồm tra mức phạt và căn cứ, bổ sung dữ kiện, so sánh 14/08 và 15/08/2026, phân biệt ngày vi phạm và nhận thông báo, xem đồ thị, kiểm tra ngoại lệ và thiếu phiên bản. Khi chưa có key, giới thiệu phần LLM qua mã và kiểm thử hợp đồng, cùng trạng thái chưa có thực nghiệm thật.

## 11 Phần còn phụ thuộc đầu vào bên ngoài

Mã tích hợp, bộ câu hỏi, công cụ so sánh, kiểm tra nguồn, báo cáo và kịch bản demo đã được chuẩn bị. {remaining} Nhóm nên có người kiểm tra độc lập nhãn và căn cứ trước khi dùng làm kết luận chính thức.

## 12 Tài liệu và dữ liệu kiểm chứng

- Đề tài môn Các hệ cơ sở tri thức năm 2026, Project 4 trang 3–4. Tệp do học phần cung cấp.
- Đề cương CS217 năm 2025, phần thực hành và rubric. Tệp do học phần cung cấp.
{source_lines}
- OpenAI Structured Outputs. [Tài liệu chính thức](https://developers.openai.com/api/docs/guides/structured-outputs).
- Model mặc định. [GPT 4.1 mini](https://developers.openai.com/api/docs/models/gpt-4.1-mini) và [GPT 5 mini](https://developers.openai.com/api/docs/models/gpt-5-mini).
- results/audit.json lưu kiểm tra nguồn và unittest. results/evaluation.json lưu từng câu. results/test_output.txt lưu nhật ký kiểm thử.

Mã SHA-256 bộ câu hỏi là {evaluation['configuration']['dataset_sha256']}. Mã kết hợp phần cài đặt là {evaluation['configuration']['implementation_sha256']}. Hai mã xác định phiên bản của lượt đo.
"""


def add_inline(paragraph, text):
    for token in re.split(r"(\*\*.*?\*\*|\[[^\]]+\]\([^)]+\))",text):
        if token.startswith("**") and token.endswith("**"):
            paragraph.add_run(token[2:-2]).bold=True
        elif re.fullmatch(r"\[[^\]]+\]\([^)]+\)",token):
            label,url=re.match(r"\[([^\]]+)\]\(([^)]+)\)",token).groups()
            link=OxmlElement("w:hyperlink")
            link.set(qn("r:id"),paragraph.part.relate_to(url,RELATIONSHIP_TYPE.HYPERLINK,is_external=True))
            run=OxmlElement("w:r")
            props=OxmlElement("w:rPr")
            color=OxmlElement("w:color")
            color.set(qn("w:val"),"174C70")
            props.append(color)
            run.append(props)
            value=OxmlElement("w:t")
            value.text=label
            run.append(value)
            link.append(run)
            paragraph._p.append(link)
        else:
            paragraph.add_run(token)


def write_docx(markdown: str, destination: Path):
    document=Document()
    section=document.sections[0]
    section.page_width,section.page_height=Inches(8.5),Inches(11)
    section.top_margin=section.bottom_margin=Inches(0.75)
    section.left_margin=section.right_margin=Inches(0.8)
    styles=document.styles
    for name in ("Normal","Body Text","List Bullet"):
        styles[name].font.name="Arial"
        styles[name].font.size=Pt(11)
        styles[name].paragraph_format.space_after=Pt(6)
        styles[name].paragraph_format.line_spacing=1.13
    styles["Title"].font.name="Arial"
    styles["Title"].font.size=Pt(22)
    styles["Title"].font.color.rgb=RGBColor(0,0,0)
    title_properties=styles["Title"].element.get_or_add_pPr()
    for border in list(title_properties.findall(qn("w:pBdr"))):
        title_properties.remove(border)
    for name,size in (("Heading 1",15),("Heading 2",12)):
        styles[name].font.name="Arial"
        styles[name].font.size=Pt(size)
        styles[name].font.color.rgb=RGBColor.from_string("173A54")
        styles[name].paragraph_format.space_before=Pt(14)
        styles[name].paragraph_format.space_after=Pt(7)
    header=section.header.paragraphs[0]
    header.add_run("CS217 Project 4   Nhóm 3").font.size=Pt(9)
    footer=section.footer.paragraphs[0]
    footer.alignment=2
    footer.add_run("Trang ").font.size=Pt(9)
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    footer._p.append(field)
    lines=markdown.splitlines()
    index=0
    while index<len(lines):
        line=lines[index]
        if not line.strip():
            index+=1
            continue
        if line.startswith("|"):
            block=[]
            while index<len(lines) and lines[index].startswith("|"):
                cells=[text.strip() for text in lines[index].strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+",text) for text in cells):
                    block.append(cells)
                index+=1
            table=document.add_table(rows=0,cols=len(block[0]))
            table.autofit=False
            columns=len(block[0])
            ratios={2:[0.31,0.69],3:[0.39,0.42,0.19],4:[0.33,0.26,0.18,0.23]}[columns]
            if columns==3 and block[0][1]=="Số câu":
                ratios=[0.58,0.13,0.29]
            for column,ratio in zip(table.columns,ratios):
                column.width=Inches(6.9*ratio)
            for row_number,values in enumerate(block):
                row=table.add_row()
                if row_number==0:
                    repeat=OxmlElement("w:tblHeader")
                    row._tr.get_or_add_trPr().append(repeat)
                for cell,value,ratio in zip(row.cells,values,ratios):
                    cell.width=Inches(6.9*ratio)
                    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    paragraph=cell.paragraphs[0]
                    paragraph.paragraph_format.space_after=Pt(5)
                    paragraph.paragraph_format.space_before=Pt(5)
                    add_inline(paragraph,value)
                    for run in paragraph.runs:
                        run.font.size=Pt(10)
                        if row_number==0:
                            run.bold=True
                            run.font.color.rgb=RGBColor(255,255,255)
                    properties=cell._tc.get_or_add_tcPr()
                    shading=OxmlElement("w:shd")
                    shading.set(qn("w:fill"),"173A54" if row_number==0 else "F0F4F7" if row_number%2==0 else "FFFFFF")
                    properties.append(shading)
                    borders=OxmlElement("w:tcBorders")
                    for side in ("top","left","bottom","right"):
                        border=OxmlElement("w:"+side)
                        for attr,setting in (("val","single"),("sz","4"),("color","D9D9D9")):
                            border.set(qn("w:"+attr),setting)
                        borders.append(border)
                    properties.append(borders)
            document.add_paragraph().paragraph_format.space_after=Pt(1)
            continue
        if line.startswith(FENCE):
            index+=1
            while index<len(lines) and not lines[index].startswith(FENCE):
                paragraph=document.add_paragraph()
                paragraph.paragraph_format.space_after=Pt(1)
                paragraph.paragraph_format.line_spacing=1
                run=paragraph.add_run(lines[index])
                run.font.name="Consolas"
                run.font.size=Pt(10)
                index+=1
            index+=1
            document.add_paragraph().paragraph_format.space_after=Pt(1)
            continue
        if line.startswith("# "):
            document.add_paragraph(line[2:],style="Title")
        elif line.startswith("## "):
            document.add_paragraph(line[3:],style="Heading 1")
        elif line.startswith("### "):
            document.add_paragraph(line[4:],style="Heading 2")
        else:
            paragraph=document.add_paragraph(style="List Bullet" if line.startswith("- ") else "Normal")
            add_inline(paragraph,line[2:] if line.startswith("- ") else line)
        index+=1
    document.core_properties.title="Hệ thống hỏi đáp Luật Giao thông theo ngữ nghĩa"
    document.core_properties.author="Nhóm 3"
    document.save(destination)


def main():
    audit=json.loads((ROOT/"results/audit.json").read_text(encoding="utf-8"))
    evaluation=json.loads((ROOT/"results/evaluation.json").read_text(encoding="utf-8"))
    dataset=json.loads(DATASET.read_text(encoding="utf-8"))
    if sha256(DATASET.read_bytes()).hexdigest()!=evaluation["configuration"]["dataset_sha256"]:
        raise ValueError("Cần đo lại sau khi bộ câu hỏi đổi.")
    if sha256((ROOT/"data/300_loi_giao_thong.xlsx").read_bytes()).hexdigest()!=audit["workbook_sha256"]:
        raise ValueError("Cần kiểm tra lại sau khi Excel đổi.")
    digest=sha256()
    for path in (ROOT/name for name in (
        "benchmark.py","engine.py","llm.py","knowledge.py","rules.py","data/300_loi_giao_thong.xlsx",
    )):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    current=digest.hexdigest()
    if current!=evaluation["configuration"]["implementation_sha256"]:
        raise ValueError("Cần đo lại bộ đánh giá theo mã nguồn hiện tại trước khi tạo báo cáo.")
    output=ROOT/"report"
    output.mkdir(exist_ok=True)
    markdown=markdown_report(audit,evaluation,dataset)
    (output/"bao_cao.md").write_text(markdown,encoding="utf-8")
    write_docx(markdown,output/"Bao_cao_Project4.docx")
    print(output/"Bao_cao_Project4.docx")


if __name__=="__main__":
    main()
