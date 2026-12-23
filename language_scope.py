"""Vietnamese scope cues. Unknown is distinct from an explicit negative."""

import re
from knowledge import words

DOUBT = re.compile(
    r"\b(?:(?:khong|chua|chang) (?:he )?(?:ro|nho|biet|chac(?: chan)?|xac dinh)"
    r"|co le|hinh nhu|co the la|(?<!du )(?<!tai )(?<!vat )(?<!nhien )lieu co|khong biet lieu)\b"
)
# “Chưa rõ đơn vị ngày …” qualifies the unit, not every fact to its right.
UNIT_DOUBT = re.compile(
    rf"\b(?:{DOUBT.pattern}|khong ghi|thieu|quen|khong co) (?:ve |do la |la )?"
    r"(?:don vi|mg (?:l|lit|100 ml) (?:hay|hoac))\b"
    r"|\bdon vi(?: do)? (?:thi )?(?:khong|chua) (?:ro|biet|nho|xac dinh)\b"
)
TOPICS = {
    "qua_kiem_thang": r"dang kiem|kiem dinh",
    "dang_van_hanh": r"lai xe|dieu khien|luu thong",
    "qua_han_thang": r"het han|qua han",
    "lang_lach": r"lang lach|danh vong",
    "tai_pham": r"tai pham",
    "gio": r"gio|luc nao",
    "dai_tai_xe": r"day (?:dai|an toan)",
    "tai_nan": r"tai nan|va cham",
    "vi_pham_den": r"vuot den do|qua vach dung|den da do",
    "mu_nguoi_lai": r"doi (?:mu|non)|cai quai|dau tran",
    "vuot_toc_do": r"toc do|gioi han|km h|km gio|chay \d+",
    "chieu_cao": r"chieu cao|cao \d+",
    "event_date": r"ngay|hom nao|thoi diem|\d{1,2} \d{1,2} \d{4}",
    "con_khi": r"nong do con|khi tho|mg (?:l|lit)",
    "con_mau": r"nong do con|trong mau|mg 100",
    "chu_phuong_tien": r"chu xe|chu phuong tien",
    "so_khach": r"cho \d+ nguoi|so nguoi",
    "khong_xi_nhan": r"xi nhan|bao re",
    "nguoi_dieu_khien_cho_di": r"csgt|canh sat giao thong",
}


def scope(raw):
    """Return overrides and protect them from LLM guesses; user may clarify."""
    overrides = {}
    text = words(raw)
    if re.search(r"\b(?:da |luon |van |co )(?:that|cai) day (?:dai|an toan)\b", text):
        if not re.search(
            r"\b(?:hanh khach|nguoi ngoi|ghe phu|cho nguoi|ban toi|con toi)\b", text
        ):
            conflict = re.search(
                r"\b(?:toi|lai xe|tai xe) (?:da |lai )?khong (?:that|cai) day", text
            )
            overrides["dai_tai_xe"] = None if conflict else False
    accident_no = re.search(
        r"\b(?:khong|chang|chua)(?: he| co| truc tiep)* "
        r"(?:gay(?: ra)?|dan den|lam xay ra|xay ra) tai nan\b",
        text,
    )
    if accident_no:
        clean = re.sub(
            r"\b(?:khong|chang|chua)(?: he| co| truc tiep)* "
            r"(?:gay(?: ra)?|dan den|lam xay ra|xay ra) tai nan\b",
            " ",
            text,
        )
        overrides["tai_nan"] = (
            None if re.search(r"\b(?:gay(?: ra)?|dan den) tai nan\b", clean) else False
        )
    elif re.search(r"\bgay ra tai nan\b", text) and not re.search(
        r"\b(?:khac|phia sau|doi dien) (?:da )?gay ra", text
    ):
        overrides["tai_nan"] = True
    if re.search(
        r"\b(?:khong|chua|chang)(?: he| co| phai)* (?:vuot den do|di qua vach dung)\b",
        text,
    ):
        overrides["vi_pham_den"] = False
    if re.search(
        r"\b(?:da |co |van )?doi (?:mu|non)(?: bao hiem)? (?:dung (?:chuan|quy dinh) )?"
        r"(?:va )?cai quai (?:dung|day du)|\bkhong (?:he )?di dau tran\b",
        text,
    ):
        # Wearing a helmet alone is not proof that its strap was fastened.
        overrides["mu_nguoi_lai"] = (
            None if re.search(r"\b(?:khong cai quai|cai quai sai)\b", text) else False
        )
    if re.search(
        r"\b(?:khong|chua) (?:he )?(?:lai|dieu khien) (?:xe|o to|mo to)\b", text
    ):
        overrides["lai_xe_tren_duong"] = False
    for clause in re.split(
        r"[,.;!?](?!\d)|\b(?:nhung|tuy nhien|con viec|trong khi)\b", raw
    ):
        phrase = UNIT_DOUBT.sub(" ", words(clause)).strip()
        for cue in DOUBT.finditer(phrase):
            tail = phrase[cue.end() :].strip()
            topics = [
                k
                for k, pattern in TOPICS.items()
                if re.search(r"\b(?:" + pattern + r")\b", tail[:76])
            ]
            if not topics and not tail:
                topics = [
                    k
                    for k, pattern in TOPICS.items()
                    if re.search(
                        r"\b(?:" + pattern + r")\b", phrase[: cue.start()][-40:]
                    )
                ]
            for k in topics:
                overrides[k] = None
    return overrides
