"""Tải văn bản chính thức và đối chiếu các trường pháp lý trong Excel."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from hashlib import sha256
from html import unescape
from io import BytesIO
from pathlib import Path
import csv
import gzip
import json
import re
import shutil
import subprocess
from urllib.parse import parse_qs, urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree
from zipfile import ZipFile

from openpyxl import load_workbook

from knowledge import OWNER_RULES, WORKBOOK, read_workbook


ND168 = (
    "https://xaydungchinhsach.chinhphu.vn/"
    "toan-van-nghi-dinh-168-2024-nd-cp-quy-dinh-xu-phat-vi-pham-hanh-chinh-ve-trat-tu-atgt-duong-bo-119241231164556785.htm"
)
ND238 = "https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-238-2026-nd-cp-469913.htm"
ND168_CONGBAO = "https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm"
ND100 = "https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-100-2019-nd-cp-30341/29262.htm"
ND123 = "https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/01/nd-123_2021-12-28-1-.signed.pdf"
HOSTS = {
    "xaydungchinhsach.chinhphu.vn", "congbao.chinhphu.vn",
    "g7.cdnchinhphu.vn", "datafiles.chinhphu.vn",
}
REFERENCE = re.compile(r"(?:(?:Điểm ([a-zđ]) khoản)|Khoản) (\d+[a-z]?) Điều (\d+) (NĐ\d+)")
MONEY = re.compile(r"([0-9.]+) đồng")
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def download(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept-Encoding": "identity"})
    require(urlparse(url).hostname in HOSTS, f"Nguồn ngoài danh sách Chính phủ {url}")
    with urlopen(request, timeout=40) as response:
        require(urlparse(response.geturl()).hostname in HOSTS, "Tệp nguồn chuyển hướng ra ngoài cổng Chính phủ.")
        content = response.read()
    return gzip.decompress(content) if content.startswith(b"\x1f\x8b") else content


def attachment(page, prefix, extension):
    html = download(page).decode("utf-8")
    for link in re.findall(r'href="([^"]+)"', html):
        link = unescape(link)
        file_name = parse_qs(urlparse(link).query).get("file_name", [""])[0]
        if file_name.startswith(prefix) and file_name.lower().endswith(extension):
            return download(link)
    raise ValueError(f"Không tìm thấy tệp {extension} trong Công báo {page}")


def compact(text):
    return " ".join(text.split())


def html_paragraphs(content):
    html = content.decode("utf-8")
    for body in re.findall(r"<(?:p|h[1-6])\b[^>]*>(.*?)</(?:p|h[1-6])>", html, re.S | re.I):
        yield compact(unescape(re.sub(r"<[^>]*>", "", body)))


def docx_paragraphs(content):
    with ZipFile(BytesIO(content)) as package:
        root = ElementTree.fromstring(package.read("word/document.xml"))
    for paragraph in root.iter(WORD_NS + "p"):
        yield compact("".join(run.text or "" for run in paragraph.iter(WORD_NS + "t")))


def pdf_text(content, converter):
    require(content.startswith(b"%PDF-"), "Tệp tải về không có định dạng PDF.")
    result = subprocess.run(
        [converter, "-layout", "-enc", "UTF-8", "-", "-"],
        input=content, capture_output=True, check=True, timeout=60,
    )
    return result.stdout.decode("utf-8")


def gazette_paragraphs(text):
    section_title = False
    for line in text.splitlines():
        paragraph = compact(line)
        if "CÔNG BÁO/Số" in paragraph or re.fullmatch(r"\d+", paragraph):
            continue
        if re.match(r"^(?:Mục|Chương) (?:[0-9]+|[IVX]+)\b", paragraph):
            section_title = True
            continue
        if section_title:
            if not re.match(r"Điều \d+\.", paragraph):
                continue
            section_title = False
        yield paragraph


def index_provisions(paragraphs, articles, *, continued=False):
    provisions = {}
    article = None
    clause = None
    key = None
    for paragraph in paragraphs:
        paragraph = compact(paragraph)
        if not paragraph:
            continue
        heading = re.match(r"Điều (\d+)\.\s+(.+)", paragraph)
        number = re.match(r"(\d+[a-z]?)\.\s+(.+)", paragraph)
        point = re.match(r"([a-zđ])\)\s+(.+)", paragraph)
        if heading:
            article, clause = int(heading[1]), None
            key = (article, "", "")
        elif number and article in articles:
            clause = number[1]
            key = (article, clause, "")
        elif point and clause and article in articles:
            key = (article, clause, point[1])
        else:
            if continued and article in articles and key and not re.match(r"^\d+$|^CÔNG BÁO", paragraph):
                provisions[key] += " " + paragraph
            continue
        if article in articles:
            require(key not in provisions, f"Căn cứ lặp trong văn bản tải về {key}")
            provisions[key] = paragraph
    return provisions


def reference_key(reference, expected_doc):
    match = REFERENCE.fullmatch(reference)
    require(match and match[4] == expected_doc, f"Căn cứ không đúng dạng {reference}")
    return int(match[3]), match[2], match[1] or ""


def sanction(heading):
    if "Phạt tiền" in heading:
        values = [int(number.replace(".", "")) for number in MONEY.findall(heading)]
        require(len(values) in (2, 4), "Không nhận diện được khung tiền tại khoản gốc.")
        return "Phạt tiền", *values[:2]
    if "Phạt cảnh cáo" in heading:
        return "Cảnh cáo", None, None
    if "Tịch thu phương tiện" in heading:
        return "Tịch thu phương tiện", None, None
    raise ValueError("Không nhận diện được hình thức xử phạt tại khoản gốc.")


def references_in_effect(text, article):
    cited = set()
    prefix = text.split("Điều này", 1)[0]
    for match in re.finditer(r"((?:điểm [a-zđ]\s*,?\s*)*)khoản (\d+[a-z]?)", prefix, re.I):
        points = re.findall(r"điểm ([a-zđ])", match[1], re.I)
        cited.update((article, match[2], point) for point in (points or [""]))
    return cited


def verify_effect(provisions, reference, target, expected, document="NĐ168"):
    key = reference_key(reference, document)
    text = provisions[key]
    related = references_in_effect(text, target[0])
    require(key[0] == target[0] and (target in related or (target[0], target[1], "") in related),
            f"Căn cứ {reference} không dẫn chiếu đến {target}.")
    if isinstance(expected, int):
        actual = re.search(r"(\d+) điểm", text)
        require(actual and int(actual[1]) == expected, f"Sai số điểm ở {reference}.")
    elif expected.startswith("Tước"):
        months = re.search(r"từ (\d+) tháng đến (\d+) tháng", text, re.I)
        require(months and f"{int(months[1])}–{int(months[2])} tháng" in expected,
                f"Sai thời hạn tước GPLX ở {reference}.")
    elif expected.startswith("Tịch thu"):
        label = expected.split(" lắp", 1)[0].lower()
        require(label in text.lower(), f"Sai loại tịch thu ở {reference}.")
    else:
        require("buộc" in text.lower(), f"Không tìm thấy biện pháp khắc phục ở {reference}.")


def verify_amendment(case, edits, target):
    refs = re.findall(r"(?:(?i:khoản) (\d+) )?Điều (\d+)", case.amendment)
    require(refs and case.amendment.endswith("NĐ238"), f"Sai cấu trúc căn cứ sửa đổi {case.id}.")
    article, clause, point = target
    for paragraph, section in refs:
        text = edits[int(section), paragraph, ""]
        part = f"điểm {point} khoản {clause}" if point else f"khoản {clause}"
        if (section, paragraph) == ("19", "5"):
            require(case.remedy_reference == "Điểm a khoản 6 Điều 14 NĐ168" and "điểm a khoản 6 Điều 14" in text,
                    f"Sai căn cứ sửa biện pháp khắc phục {case.id}.")
        else:
            require(part in text or part in edits[int(section), "", ""], f"Không tìm thấy mục bị sửa đổi {case.id}.")


def verify_current(cases, provisions, edits, *, base_url=ND168):
    require("15 tháng 8 năm 2026" in edits[20, "1", ""], "Không xác định được mốc hiệu lực NĐ238.")
    require("01 tháng 01 năm 2025" in provisions[53, "1", ""], "Không xác định được mốc hiệu lực NĐ168.")
    remedy_key = (14, "6", "a")
    addition = edits[19, "5", ""]
    require("khoản 1; điểm d," in addition and "điểm a khoản 6 Điều 14" in addition,
            "Không đọc được nội dung bổ sung biện pháp khắc phục ở NĐ238.")
    provisions[remedy_key] = provisions[remedy_key].replace("tại điểm đ khoản 2", "tại khoản 1; điểm d, điểm đ khoản 2")
    require("khoản 1; điểm d, điểm đ khoản 2" in provisions[remedy_key], "Không áp được nội dung sửa đổi.")
    report = []
    for case in cases.values():
        try:
            key = reference_key(case.reference, "NĐ168")
            if key == (6, "1a", ""):
                require("1a. Phạt cảnh cáo" in edits[2, "1", ""], "Không tìm thấy khoản 1a được bổ sung.")
                anchor = heading = edits[2, "1", ""]
                original_url = ND238
            else:
                anchor = provisions[key]
                heading = provisions[key[0], key[1], ""]
                original_url = base_url
            require(sanction(heading) == (case.primary, case.minimum, case.maximum), "Khung phạt không khớp.")
            secondary = (case.secondary_reference or "").splitlines()
            if case.points:
                verify_effect(provisions, secondary[0], key, case.points)
            if case.additional:
                verify_effect(provisions, secondary[-1], key, case.additional)
            if case.remedy:
                verify_effect(provisions, case.remedy_reference, key, case.remedy)
            if case.amendment:
                verify_amendment(case, edits, key)
            require(case.starts == (date(2026, 8, 15) if case.amendment else date(2025, 1, 1)),
                    "Mốc phiên bản trong Excel không khớp.")
        except (KeyError, ValueError) as error:
            raise ValueError(f"{case.id} · dòng Excel {case.row} · {error}") from error
        report.append([
            case.id, case.row, case.reference, case.primary, case.minimum, case.maximum,
            case.points, case.secondary_reference, case.remedy_reference, case.amendment,
            case.starts.isoformat(), original_url, ND238 if case.amendment else None,
            sha256(anchor.encode("utf-8")).hexdigest(),
        ])
    return report


def verify_history(history, nd100_text, nd123_text, nd168):
    original = index_provisions(nd100_text.splitlines(), {5, 6}, continued=True)
    changed = compact(nd123_text)
    block = re.search(r"34\. Thay một số từ, cụm từ tại một số điều, khoản, điểm sau đây:(.*?)(?:35\.)", changed)
    require(block, "Không tìm thấy khoản 34 Điều 2 NĐ123.")
    for version in history:
        if version.reference.endswith(" NĐ168"):
            key = reference_key(version.reference, "NĐ168")
            require(key == (6, "3", "m") and version.id in {"OT03", "OT04"}
                    and "thiết bị an toàn phù hợp" in nd168[key]
                    and "01 tháng 01 năm 2026" in nd168[53, "2", ""]
                    and version.starts == date(2026, 1, 1) and version.ends == date(2026, 8, 14),
                    f"Không khớp phiên bản lịch sử về trẻ em {version.id}.")
            _, low, high = sanction(nd168[6, "3", ""])
            require((low, high) == (version.minimum, version.maximum) and not version.additional,
                    f"Sai khung phạt lịch sử {version.id}.")
            continue
        key = reference_key(version.reference, "NĐ100")
        anchor = original[key]
        require("đèn tín hiệu giao thông" in anchor, f"Căn cứ lịch sử sai hành vi {version.id}.")
        _, low, high = sanction(original[key[0], key[1], ""])
        if version.amendment:
            match = re.fullmatch(r"Điểm ([a-zđ]) khoản 34 Điều 2 NĐ123", version.amendment)
            require(match, f"Căn cứ sửa đổi lịch sử không hợp lệ {version.id}.")
            segment = re.search(rf"(?:^|\s){match[1]}\) (.*?)(?=\s[a-zđ]\) |$)", block[1])
            require(segment and f"khoản {key[1]} Điều {key[0]}" in segment[1],
                    f"NĐ123 không dẫn đến khoản cũ cho {version.id}.")
            values = [int(number.replace(".", "")) for number in MONEY.findall(segment[1])]
            require(len(values) == 4 and values[:2] == [low, high], f"Không khớp mức phạt gốc {version.id}.")
            low, high = values[2:]
        require((low, high) == (version.minimum, version.maximum), f"Sai khung phạt lịch sử {version.id}.")
        verify_effect(original, version.secondary_reference, key, version.additional, "NĐ100")


def excerpts(cases, provisions, edits):
    rows = {}
    for case in cases.values():
        key = reference_key(case.reference, "NĐ168")
        if key == (6, "1a", ""):
            primary, url = edits[2, "1", ""], ND238
            amendment_parts = []
        else:
            heading = provisions[key[0], key[1], ""]
            primary = heading + "\n\n" + provisions[key] if key[2] else heading
            url = ND168_CONGBAO
            amendment_parts = [
                edits[int(article), number, ""]
                for number, article in re.findall(
                    r"(?:(?i:khoản) (\d+) )?Điều (\d+)", case.amendment or ""
                )
            ]
        related = (case.secondary_reference or "").splitlines()
        if case.remedy_reference:
            related.append(case.remedy_reference)
        owner_point = OWNER_RULES.get(case.id)
        if owner_point:
            related.append(f"Điểm {owner_point} khoản 3 Điều 47 NĐ168")
        for ref in related:
            primary += "\n\n[" + ref + "]\n" + provisions[reference_key(ref, "NĐ168")]
        rows[case.id] = [primary, url, "\n\n".join(amendment_parts) or None, ND238 if amendment_parts else None]
    return rows


def verify_workbook_excerpts(filename, quoted_rows):
    workbook = load_workbook(filename, read_only=True, data_only=True)
    try:
        sheet = workbook["Bảng vi phạm"]
        for row in sheet.iter_rows(min_row=6, max_col=24, values_only=True):
            if row[0]:
                require(list(row[20:24]) == quoted_rows[row[0]],
                        f"Nguyên văn hoặc URL trong Excel không khớp bản Công báo ở mã {row[0]}.")
    finally:
        workbook.close()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx", type=Path, default=WORKBOOK)
    parser.add_argument("--csv", type=Path, help="Xuất dấu vết kiểm tra cho từng dòng hiện hành.")
    parser.add_argument("--lich-su", action="store_true", help="Kiểm tra thêm NĐ100 và NĐ123, cần pdftotext.")
    parser.add_argument("--nguyen-van-json", type=Path,
                        help="Tải PDF Công báo NĐ168 và xuất các đoạn trích theo mã, cần pdftotext.")
    args = parser.parse_args()
    cases, _, history = read_workbook(args.xlsx)
    converter = shutil.which("pdftotext") if args.lich_su or args.nguyen_van_json else None
    if args.lich_su or args.nguyen_van_json:
        require(converter, "Cần pdftotext để đọc PDF Công báo.")
    with ThreadPoolExecutor(max_workers=4) as pool:
        if args.nguyen_van_json:
            first = pool.submit(attachment, ND168_CONGBAO, "2025_75", ".pdf")
            second = pool.submit(attachment, ND168_CONGBAO, "2025_77", ".pdf")
        else:
            base = pool.submit(download, ND168)
        amendments = pool.submit(attachment, ND238, "2026_391_238", ".docx")
        if args.lich_su:
            original = pool.submit(attachment, ND100, "2020_21", ".pdf")
            changed = pool.submit(download, ND123)
        articles = set(range(6, 20)) | {47, 53}
        if args.nguyen_van_json:
            text = "\n".join(pdf_text(item.result(), converter) for item in (first, second))
            provisions = index_provisions(gazette_paragraphs(text), articles, continued=True)
        else:
            provisions = index_provisions(html_paragraphs(base.result()), articles)
        edits = index_provisions(docx_paragraphs(amendments.result()), {2, 3, 4, 5, 6, 19, 20}, continued=True)
        report = verify_current(cases, provisions.copy(), edits,
                                base_url=ND168_CONGBAO if args.nguyen_van_json else ND168)
        if args.lich_su:
            verify_history(history, pdf_text(original.result(), converter), pdf_text(changed.result(), converter),
                           provisions)

    if args.nguyen_van_json:
        quoted = excerpts(cases, provisions, edits)
        verify_workbook_excerpts(args.xlsx, quoted)
        args.nguyen_van_json.write_text(json.dumps(quoted, ensure_ascii=False),
                                        encoding="utf-8")

    if args.csv:
        with args.csv.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([
                "Mã lỗi", "Dòng Excel", "Căn cứ chính", "Hình thức chính", "Từ (đ)", "Đến (đ)",
                "Điểm GPLX", "Căn cứ điểm và bổ sung", "Căn cứ khắc phục", "Căn cứ sửa đổi",
                "Phiên bản từ", "URL căn cứ", "URL sửa đổi", "SHA-256 đoạn căn cứ",
            ])
            writer.writerows(report)

    print(f"Đã tải từ Chính phủ và đối chiếu {len(report)} trường hợp, "
          f"gồm {sum(bool(row[9]) for row in report)} trường hợp dẫn NĐ238.")
    if args.lich_su:
        print(f"Đã đối chiếu thêm {len(history)} phiên bản lịch sử theo NĐ100, NĐ123 và NĐ168.")


if __name__ == "__main__":
    main()

