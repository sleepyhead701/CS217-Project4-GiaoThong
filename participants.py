"""Phân biệt người được hỏi và người thực hiện hành vi. Không đọc tập đánh giá."""

import re
from language_scope import DOUBT

DRIVER = r"(?:tai xe|nguoi lai(?: xe)?|nguoi cam lai|nguoi dieu khien(?: xe)?)"
RIDER = r"(?:hanh khach|nguoi (?:duoc cho|ngoi (?:sau|sau xe|ghe phu|ghe sau|ben canh))|khach ngoi xe)"
SEAT = r"(?:ngoi (?:phia sau|sau|ghe phu|ghe sau|sau xe|sau lung)|duoc cho)"
WHEEL = r"(?:lai|dieu khien|cam lai|chay) (?:chiec )?(?:xe|o to|mo to|oto|moto)"
FIRST = r"(?:toi|minh|em)"
PASS_ROLE = r"(?:" + RIDER + "|" + SEAT + ")"
ACTOR = re.compile(
    r"\b(?P<passenger>"
    + PASS_ROLE
    + r"|(?:cho|cho theo) (?:ban|nguoi|khach|em|con)(?: toi)?)\b"
    r"|\b(?P<driver>" + DRIVER + "|" + WHEEL + r")\b|\b(?P<speaker>toi|minh)\b"
)
TOPICS = {
    "belt": {"OT01", "OT02", "GT-12-4"},
    "helmet": {"XM01", "GT-12-5-B"},
    "umbrella": {"XM10", "GT-12-1", "GT-12-2-D"},
}
PASS_CODES = {"GT-12-1", "GT-12-2-D", "GT-12-2-Đ", "GT-12-4", "GT-12-5-A", "GT-12-5-B"}
BEHAVIOR = {
    "belt": r"(?:khong|quen|chua) (?:that|cai|deo) (?:day|dai)(?: dai| an toan)?",
    "helmet": r"(?:khong|quen) doi (?:mu|non)|(?:khong|quen) cai quai|cai quai (?:sai|khong dung)|di dau tran",
    "umbrella": r"(?:che|dung|su dung|cam) (?:o(?! to)|du)",
}
ANIMAL = r"(?:dan dat|dan|dat|chan|dieu khien) (?:con |dan )?(?:vat nuoi|gia suc|bo(?! phan)|trau|ngua|cho(?! phep)|de)"


def has(pattern, text):
    return bool(re.search(r"\b(?:" + pattern + r")\b", text))


def focus(text):
    passenger = has(FIRST + r" (?:\d+ tuoi )?(?:chi |la |la nguoi )?" + PASS_ROLE, text)
    driver = has(
        FIRST
        + r" (?:dang |la )?(?:"
        + WHEEL
        + "|"
        + DRIVER
        + r"|di (?:mo to|xe may|xe gan may))",
        text,
    )
    if has(r"khong (?:phai |phai la )?" + DRIVER + "|khong " + WHEEL, text):
        driver = False

    def requested(role):
        return has(
            r"(?:hoi (?:cho |ve )?|xu phat |phat |trach nhiem cua |rieng |doi voi )"
            + role
            + "|"
            + role
            + r" (?:thi |se |co )?(?:bi phat|bi xu phat|bi tru|chiu phat|phat bao nhieu)",
            text,
        )

    ask_p, ask_d = requested(RIDER), requested(DRIVER)
    if ask_p or ask_d:
        return None if ask_p == ask_d else ask_p
    if passenger and not has(
        FIRST + r" (?:dang )?(?:" + WHEEL + "|la " + DRIVER + ")", text
    ):
        return True
    if driver or passenger:
        return None if driver == passenger else passenger
    p, d = has(RIDER, text), has(DRIVER + "|" + WHEEL, text)
    return None if p == d else p


def evidence(text):
    """Only bind the closest local subject to each fact, not every person mentioned."""
    target = focus(text)
    out = {"hoi_khach": target}
    actors = list(ACTOR.finditer(text))
    moving = has(
        r"(?:di|chay) (?:xe may|xe gan may|mo to)|(?:xe|o to|mo to) (?:van |dang )?(?:chay|di chuyen|lan banh|luu thong)|dang (?:chay|di chuyen|luu thong)|tren duong|"
        + WHEEL,
        text,
    )
    stopped = has(
        r"(?:xe|mo to|o to|xe dap|xe may) (?:dang |da )?(?:dung yen|do(?: tai cho)?|dung han|chua chay|chua lan banh|chua khoi hanh)",
        text,
    )
    equipped = has(
        r"(?:ghe|vi tri|cho ngoi)(?: ngoi| phu| sau| nay| do)? (?:da |duoc )?(?:co |trang bi |co san |co trang bi )(?:san )?(?:day|dai)",
        text,
    )
    if equipped and not has(r"(?:ghe|vi tri).{0,12}khong (?:co|trang bi) day", text):
        out["ghe_co_day"] = True
    for topic, pattern in BEHAVIOR.items():
        for m in re.finditer(r"\b(?:" + pattern + r")(?!\w)", text):
            prefix = text[: m.start()]
            if DOUBT.search(prefix[-50:]) or re.search(
                r"(?:khong|chua|chang)(?: he| phai| co)* $", prefix
            ):
                continue
            near = [a for a in actors if 0 <= m.start() - a.end() <= 58]
            if not near:
                continue
            actor = near[-1].lastgroup
            if actor == "speaker":
                actor = (
                    "passenger"
                    if target is True
                    else "driver"
                    if target is False
                    else None
                )
            if actor == "passenger":
                if topic == "belt" and moving and not stopped:
                    out.update(dai_khach=True, khach_day=True)
                elif topic == "umbrella":
                    out.update(dung_o=True, khach_o=True)
                elif topic == "helmet" and moving and not stopped:
                    out["khach_mu"] = True
            elif actor == "driver" and moving and not stopped:
                if topic == "belt":
                    out["dai_tai_xe"] = True
                if topic == "helmet":
                    out["mu_nguoi_lai"] = True
    if stopped:
        out.update(
            dai_khach=None,
            khach_day=None,
            dai_tai_xe=None,
            khach_mu=None,
            mu_nguoi_lai=None,
        )
    owner = has(
        r"(?:toi|minh) (?:chinh la |dong thoi la |cung la |la )?chu (?:xe|phuong tien)|xe (?:nay )?do toi dung ten|xe (?:nay )?thuoc so huu cua toi",
        text,
    )
    borrowed = has(
        r"(?:toi|minh) (?:di |co )?(?:muon|thue) (?:chiec )?(?:xe|o to|mo to)|xe (?:nay |toi )?(?:di )?(?:muon|thue)|khong (?:dong thoi )?la chu (?:xe|phuong tien)|xe dung ten nguoi khac",
        text,
    )
    if has(r"(?:khong|chua) (?:he )?(?:thue|muon) xe", text):
        borrowed = False
    if has(r"khong phai (?:la )?chu (?:xe|phuong tien)", text):
        borrowed = True
    if owner or borrowed:
        out["chu_phuong_tien"] = None if owner == borrowed else owner
    return out


def select_role(codes, facts):
    """Only constrain a family with explicit subject evidence."""
    target = facts.get("hoi_khach")
    result = set(codes)
    for topic, group in TOPICS.items():
        if not group & result or target is None:
            continue
        if target:
            result -= group - PASS_CODES
        elif topic == "belt":
            result -= PASS_CODES & group
            if facts["dai_khach"] is True and facts["dai_tai_xe"] is not True:
                result.discard("OT01")
            elif facts["dai_tai_xe"] is True and facts["dai_khach"] is not True:
                result.discard("OT02")
        else:
            result -= PASS_CODES & group
    return result
