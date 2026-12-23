"""Chuẩn hóa đại lượng có đơn vị. Không lấy số trên biển làm độ vượt."""

from decimal import Decimal
import re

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
        r"(?:van toc|toc do) (?:xe|thuc te|do duoc|ghi nhan|thuc te do duoc)|(?:kim )?dong ho chi|(?:may|camera) (?:do|ghi) duoc)"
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
