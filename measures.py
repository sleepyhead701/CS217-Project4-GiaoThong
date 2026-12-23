"""Chuẩn hóa đại lượng có đơn vị. Không lấy số trên biển làm độ vượt."""

from decimal import Decimal
import re

from knowledge import words
from language_scope import UNIT_DOUBT

NUM = r"(?<![\d.,-])(\d+(?:[.,]\d+)?)"
UNIT = r"\s*(?:km\s*/\s*h|km\s*gio|ki lo met (?:tren|moi) gio)\b"


def normalize_units(text):
    text = re.sub(
        r"(?<=\d)\s*(?:ki lo met|km)\s*(?:tren |moi |/ ?)?gio\b", " km/h", text
    )
    text = re.sub(
        r"(?<=\d)\s*(?:mg|mi li gam|miligam)\s*(?:/|tren |moi )\s*(?:mot |1 ?)?lit(?: khi tho)?\b",
        " mg/l",
        text,
    )
    text = re.sub(
        r"(?<=\d)\s*(?:mg|mi li gam|miligam)\s*(?:/|tren )\s*100\s*(?:ml|mi li lit)\b",
        " mg/100 ml",
        text,
    )
    text = re.sub(
        r"(?<![a-z])(?:ki[- ]?lo[- ]?met|km)\s*(?:tren |moi |/ ?| )gio\b", "km/h", text
    )
    text = re.sub(r"(?<=\d)\s*km\s*/\s*gio\b", " km/h", text)
    text = re.sub(
        r"(?<![a-z])(?:mili ?gam|mg)\s*(?:tren|moi|/)\s*(?:mot |1 ?)?lit\b",
        "mg/l",
        text,
    )
    text = re.sub(
        r"(?<![a-z])(?:mili ?gam|mg)\s*(?:tren|/)\s*100\s*(?:mi ?li ?lit|ml)\b",
        "mg/100 ml",
        text,
    )
    return text


# Require a reading cue. A bare number may be a date, plate, article or amount.
READING = re.compile(
    r"\b(?:duoc do|bi do|do duoc|do ra|ket qua do|chi so|so do|may (?:do )?(?:bao|hien thi|hien|chi)(?: so)?"
    r"|may do|csgt do|canh sat do|do (?:toc do|van toc))"
    r"(?: cua (?:toi|xe))?(?: cho)?(?: ket qua)?(?: la| len| bang)?\s*[:=]?\s*" + NUM
)
ALCOHOL = re.compile(r"\b(?:nong do con|thoi con|do con|khi tho|con trong mau)\b")
ALCOHOL_UNIT = re.compile(r"\d\s*mg\s*/\s*(?:(?:1\s*)?(?:lit|l)|100\s*(?:ml|mililit))\b")
SPEED = re.compile(r"\b(?:toc do|van toc)\b")
ALTERNATIVE_UNITS = re.compile(
    r"\bmg (?:l|lit|100 ml)(?: khi tho| mau)? (?:hay|hoac) (?:\d+ )*mg (?:l|lit|100 ml)\b"
)


def measurement_prompt(raw):
    """Check the measurement itself before inferring an offence from text similarity."""
    if not any(c.isdigit() for c in raw):
        return None
    reading = READING.search(raw)
    text = words(raw)
    uncertain = UNIT_DOUBT.search(text) or ALTERNATIVE_UNITS.search(text)
    if not reading and not uncertain:
        return None
    has_alcohol_unit = ALCOHOL_UNIT.search(raw)
    alcohol = ALCOHOL.search(raw) or has_alcohol_unit
    speed = SPEED.search(raw) or re.search(NUM + UNIT, raw)
    if alcohol and not speed:
        # Existing alcohol follow-up accepts either breath or blood, never infer
        # which one from a bare value. A disputed written unit must be re-entered.
        if uncertain and has_alcohol_unit:
            return ("Bạn chưa chắc đơn vị đo nồng độ cồn. Hãy kiểm tra lại kết quả "
                    "và ghi rõ mg/L khí thở hoặc mg/100 mL máu trong câu hỏi.")
        return None
    if speed and not alcohol:
        if uncertain or (reading and not re.match(UNIT, raw[reading.end():])):
            return "Hãy xác nhận đơn vị tốc độ và ghi rõ vận tốc kèm đơn vị trong câu hỏi."
        return None
    if reading and not uncertain and re.match(
        r"\s*(?:cm|m|kg|tan|mm|giay|phut|thang|nam|tuoi)\b", raw[reading.end():]
    ):
        if re.search(r"\b(?:chieu cao|tai trong|khoi luong|qua tai|dang kiem|gplx|tre em)\b", raw):
            return None
        return "Số đo này áp dụng cho đối tượng và hành vi nào? Hãy nêu rõ bối cảnh đo."
    return ("Bạn đang hỏi về đại lượng nào? Hãy bổ sung tên đại lượng, "
            "giá trị và đơn vị đo vào câu hỏi để tra cứu.")


def numbers(pattern, text):
    return {Decimal(n.replace(",", ".")) for n in re.findall(pattern, text)}


def speed_readings(raw):
    if re.search(r"\b(?:khoang|tam|gan|uoc tinh|xap xi|hon kem) " + NUM + UNIT, raw):
        return set(), set(), set(), set()
    # Direct excess, measured speed and posted limit are different slots.
    excess = numbers(
        r"\b(?:(?:qua|vuot|cao hon|nhanh hon) (?:muc )?(?:toc do(?: (?:quy dinh|gioi han|cho phep|toi da))?|gioi han(?: toc do)?|muc cho phep)|lo|"
        r"(?:qua|vuot) muc (?:cho phep|quy dinh)|vuot qua gioi han|(?:nhanh hon|cao hon|vuot qua) (?:quy dinh|muc cho phep)) (?:la |them |dung )?"
        + NUM
        + UNIT,
        raw,
    )
    excess |= numbers(
        r"\b(?:qua|vuot|lo) "
        + NUM
        + UNIT
        + r" (?:so voi |qua )?(?:toc do|muc|gioi han)",
        raw,
    )
    actual = numbers(
        r"(?<!cho )(?<!phep )\b(?:chay(?: (?:xe )?(?:o to|oto|xe hoi|xe tai|mo to|xe may|xe gan may))?|"
        r"(?:van toc|toc do) (?:xe|thuc te|do duoc|ghi nhan|thuc te do duoc)|(?:kim )?dong ho chi|"
        r"(?:may|camera) (?:do|ghi) duoc|(?:duoc|bi) do|do duoc|may do bao)"
        r" (?:(?:voi |o )?(?:van toc |toc do ))?(?:la |muc )?" + NUM + UNIT,
        raw,
    )
    # In "vượt tốc độ cho phép 7 km/h", 7 is not itself a speed limit.
    limits = numbers(
        r"\b(?:gioi han(?: toc do| cho phep)?|toc do (?:quy dinh|toi da|cho phep)|chi cho (?:phep )?chay|"
        r"bien(?: bao| ghi| cho phep| han che toc do)?|chi duoc chay|chi cho phep)"
        r" (?:la |toi da )?" + NUM + UNIT,
        re.sub(
            r"\b(?:qua|vuot|cao hon|nhanh hon) (?:toc do|gioi han)(?: (?:quy dinh|cho phep|toi da|toc do))? "
            + NUM
            + UNIT,
            " ",
            raw,
        ),
    )
    actual |= numbers(r"\b(?:voi (?:toc do|van toc)|toc do hien tai|dang di|chay xe|"
                      r"(?:tren (?:duong )?cao toc|xe chay) (?:voi )?(?:toc do|van toc)) "
                      r"(?:la )?" + NUM + UNIT, raw)
    lower = numbers(r"\b(?:toi thieu|thap nhat) (?:la )?" + NUM + UNIT, raw)
    limits |= numbers(r"(?<!toc do )\btoi da (?:la )?" + NUM + UNIT, raw)
    return actual, lower, limits, excess


def speed_delta(raw):
    actual, _, limits, excess = speed_readings(raw)
    if len(actual) > 1 or len(limits) > 1 or len(excess) > 1:
        return None
    if actual and limits:
        excess.add(next(iter(actual)) - next(iter(limits)))
    return next(iter(excess)) if len(excess) == 1 else None


def expiry_months(raw, subject):
    pattern = (
        r"\b(?:" + subject + r") (?:da )?(?:het han|qua han|het hieu luc) (?:duoc )?"
    )
    if re.search(r"\b(?:hoac|hay|den) \d+ (?:thang|nam)\b", raw):
        return None
    if subject == "gplx" and re.search(pattern + r"\d+[,.]\d+ (?:thang|nam)", raw):
        return None
    values = {
        Decimal(n.replace(",", ".")) * (12 if unit == "nam" else 1)
        for n, unit in re.findall(pattern + NUM + r" (thang|nam)\b", raw)
    }
    if re.search(
        r"\b\d+ (?:nam|thang) (?:va )?\d+ (?:thang|ngay)|\b(?:gan|khoang|hon|chua du|duoi) \d+ (?:thang|nam)",
        raw,
    ):
        return None
    return next(iter(values)) if len(values) == 1 else None
