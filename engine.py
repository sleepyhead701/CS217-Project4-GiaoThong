"""Đối sánh câu hỏi, kiểm tra luật IF–THEN và lấy căn cứ từ đồ thị."""

from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from knowledge import (
    OWNER_RULES, SIGNAL_CASES, SNAPSHOT, SPEED_CASES, SPEED_CRASH_CASES, TRAFFIC_LAW_URL,
    VEHICLE_NAMES, WORKBOOK, build_graph, compile_rules, fold, read_workbook, version_checks, words,
)
from language_scope import DOUBT, scope
from participants import ANIMAL, PASS_CODES, TOPICS, evidence, select_role
from measures import expiry_months, measurement_prompt, normalize_units, speed_delta, speed_readings
from rules import AGE_RULES, ALCOHOL_CASES, ALCOHOL_REFUSAL_CASES, Check, FACTS, alcohol_checks

NUMBER = r"(\d+(?:[.,]\d+)?)"
NEGATION = re.compile(r"\b(?:khong|chua|chang)(?: (?:he|co|vi pham|loi|phai)){0,3} $")
DATE_TOKEN = r"(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}(?:[/-]| thang )\d{1,2}(?:[/-]| nam )\d{4})"
REPORT_EVENT = (
    r"(?:(?:toi )?nhan (?:duoc )?(?:thong bao|giay bao|bien ban|quyet dinh|phat nguoi)|"
    r"bi phat hien|bi lap bien ban|ra quyet dinh xu phat)"
)
REPORT_DOCUMENT = r"(?:thong bao phat nguoi|bien ban|quyet dinh xu phat)(?: (?:lap|ky|ghi))?"
REPORT_DATES = (
    re.compile(rf"\b(?:den )?(?:ngay |hom )?({DATE_TOKEN})\s+(?:thi )?moi {REPORT_EVENT}\b"),
    re.compile(
        rf"\b(?:{REPORT_EVENT}|{REPORT_DOCUMENT})\b(?:(?!\bxay ra\b)[^.;,\d]){{0,32}}?\s+"
        rf"(?:vao |ngay |hom )*({DATE_TOKEN})\b"
    ),
    re.compile(rf"\b(?:den )?(?:ngay |hom )?({DATE_TOKEN})\s+{REPORT_EVENT}\b"),
)
CHILD_CASES = {"OT03", "OT04"}
VI_DIGITS = {"khong":0,"mot":1,"hai":2,"ba":3,"bon":4,"tu":4,"nam":5,"lam":5,
             "sau":6,"bay":7,"tam":8,"chin":9}
DIGIT_WORD = "(?:" + "|".join(VI_DIGITS) + ")"
SPOKEN_INTEGER = rf"(?:muoi(?: {DIGIT_WORD})?|{DIGIT_WORD}(?: muoi(?: {DIGIT_WORD})?)?)"


def spoken_integer(value: str) -> int | None:
    parts = value.split()
    if parts == ["muoi"]:
        return 10
    if len(parts) == 1:
        return VI_DIGITS.get(parts[0])
    if len(parts) == 2 and parts[0] == "muoi":
        return 10 + VI_DIGITS[parts[1]]
    if len(parts) in (2, 3) and parts[1] == "muoi" and VI_DIGITS.get(parts[0], 0) >= 2:
        return VI_DIGITS[parts[0]] * 10 + (VI_DIGITS[parts[2]] if len(parts) == 3 else 0)
    return None


def normalize_query(query: str) -> str:
    text = normalize_units(" ".join(fold(query).split()))
    text = re.sub(r"\b(?:nguoi dieu khien phuong tien|nguoi truc tiep cam lai)\b","nguoi lai",text)
    text = re.sub(r"\b(?:nguoi ngoi phia sau|nguoi ngoi tren yen sau|nguoi ngoi sau lung)\b","nguoi ngoi sau",text)
    text = re.sub(r"\b(?:ghe ben canh tai xe|ghe ben phai tai xe)\b","ghe phu",text)
    text = re.sub(r"\b(?:non bh|mu bh|mbh)\b","mu bao hiem",text)
    text = re.sub(r"\b(?:khong|ko) (?:he )?(?:cai|that|deo) (?:dai|day) an toan\b","khong cai day an toan",text)
    text = re.sub(r"\b(?:khong|chua) (?:co )?(?:bat ky )?tai nan(?: giao thong)? (?:nao )?xay ra\b", "khong co tai nan", text)
    text = re.sub(r"\b(?:khong|chua) (?:he )?(?:gay|lam) xay ra tai nan\b", "khong gay tai nan", text)
    text = re.sub(r"\b(?:khong|ko) (?:gay |lam )?(?:ach tac|ket duong|un u) (?:giao thong)?", "khong gay un tac ",text)
    text = re.sub(r"\b(?:khong|ko) (?:su dung|bat) (?:tin hieu |den )?(?:bao huong re|bao re|xi nhan)\b","khong bat xi nhan",text)
    text = re.sub(r"\b(?:khong dung|khong su dung|khong bat) (?:den )?chieu gan\b","khong bat den cot",text)
    text = re.sub(r"\b(?:di|chay) theo chieu nguoc lai (?:tren |cua )?duong mot chieu\b", "di nguoc chieu tren duong mot chieu",text)
    text = re.sub(r"\b(?:ko|khong|chua) (?:he |co )?gay (?:ra |nen )?tai nan(?: giao thong)?\b", "khong gay tai nan", text)
    text = re.sub(r"\b(?:khong|chua) (?:co )?(?:tai nan(?: giao thong)? nao|xay ra tai nan)\b", "khong co tai nan", text)
    text = re.sub(r"\b(?:khong|ko) (?:he )?(?:bat|mo|su dung|dung) (?:den )?(?:chieu sang gan|den cot|den chieu gan)\b","khong bat den cot",text)
    text = re.sub(r"\b(?:khi |luc )?(?:dang )?(?:di qua|chay qua|luu thong trong|chay trong) (?:duong )?ham\b","trong ham",text)
    text = re.sub(r"\b(?:day dai an toan|day dai bao hiem)\b","day an toan",text)
    text = re.sub(r"\b(?:dieu khien|lai) (?:chiec )?xe o to\b","lai o to",text)
    text = re.sub(r"\b(?:khong|chua) (?:he )?(?:gay nen|gay ra|dan toi) (?:vu )?tai nan\b","khong gay tai nan",text)
    text = re.sub(r"\b(?:khong|chua) (?:co )?(?:bat cu |bat ky )?(?:vu )?tai nan(?: giao thong)? nao\b","khong co tai nan",text)
    text = re.sub(r"\b(?:vong dau|quay dau chiec xe)\b","quay dau",text)
    text = re.sub(r"\b(?:tuyen |doan )?duong mot chieu\b","duong mot chieu",text)
    text = re.sub(r"\b(?:bang lai xe|giay phep lai xe|bang lai)\b","gplx",text)
    text = re.sub(r"\b(gplx|dang kiem) (?:da )?(?:qua han|het hieu luc|het han)\b", r"\1 het han", text)
    text = re.sub(r"\b(?:ko|khongg|khg|k0)\b", "khong", text)
    text = re.sub(r"\b(?:xi[- ]?nhan|xi nhang|xinhan|xinhanh)\b", "xi nhan", text)
    text = re.sub(r"\b(?:den tin hieu (?:da )?chuyen (?:sang )?do)\b", "den da do", text)
    text = re.sub(r"\bxe hop\b", "o to", text)
    text = re.sub(r"\bcam lai(?: chiec)?\b", "lai", text)

    def age(match):
        value = spoken_integer(match["number"])
        return match[0] if value is None else match["subject"] + str(value) + " tuoi"

    text = re.sub(
        rf"\b(?P<subject>(?:tre(?: em)?|be|chau|con|toi|nguoi lai|tai xe|nguoi dieu khien)"
        rf"(?: nha (?:toi|minh))? )(?P<number>{SPOKEN_INTEGER}) tuoi\b", age, text,
    )

    def height(match):
        meters = spoken_integer(match["meters"])
        centimeters = spoken_integer(match["centimeters"]) if match["centimeters"] else 0
        if not match["centimeters"] and re.match(r" (?:linh|le|phay)\b", text[match.end():]):
            return match[0]
        if meters is None or centimeters is None or (match["centimeters"] and centimeters < 10):
            return match[0]
        value = Decimal(meters) + Decimal(centimeters) / 100
        return f"cao {value} m"

    return re.sub(
        rf"\bcao (?P<meters>{SPOKEN_INTEGER}) met(?: (?P<centimeters>{SPOKEN_INTEGER}))?\b", height, text,
    )


@dataclass(frozen=True)
class Evidence:
    text: str
    url: str


@dataclass(frozen=True)
class Answer:
    status: str
    text: str
    case_ids: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    evidence: tuple[Evidence, ...] = ()
    trace: tuple[str, ...] = ()
    vehicle_options: tuple[str, ...] = ()


def measurement_clarification(query: str) -> Answer | None:
    if not any(c.isdigit() for c in query):
        return None
    raw = re.sub(rf"\b{DATE_TOKEN}\b", " ", normalize_query(query))
    prompt = measurement_prompt(raw)
    if prompt:
        return Answer("clarify", prompt, trace=("Chưa đủ căn cứ để gắn số đo với hành vi.",))
    return None


def hits(pattern: str, text: str) -> bool:
    if not pattern:
        return False
    return any(
        not NEGATION.search(text[:match.start()])
        for match in re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text)
    )


def boolean(text: str, yes: str, no: str) -> bool | None:
    positive, negative = hits(yes, text), hits(no, text)
    if positive != negative:
        return positive
    return None


def quantity(pattern: str, text: str) -> Decimal | None:
    values = {Decimal(match.replace(",", ".")) for match in re.findall(pattern, text)}
    return next(iter(values)) if len(values) == 1 else None


def dates(text: str) -> date | None:
    found = set()
    try:
        for year, month, day in re.findall(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", text):
            found.add(date(int(year), int(month), int(day)))
        for day, month, year in re.findall(
            r"\b(\d{1,2})(?:[/-]| thang )(\d{1,2})(?:[/-]| nam )(\d{4})\b", text
        ):
            found.add(date(int(year), int(month), int(day)))
    except ValueError:
        return None
    return next(iter(found)) if len(found) == 1 else None


def extract(query: str) -> dict:
    raw = normalize_query(query)
    text = words(raw)
    vehicle_patterns = {
        "oto": r"o to|oto|xe hoi|xe tai|taxi",
        "moto": r"mo to|moto",
        "ganmay": r"xe gan may",
        "special": r"xe may chuyen dung",
        "fourwheel": r"xe (cho (nguoi|hang) )?bon banh( co)? gan dong co",
        "bike": r"xe dap(?! (may|dien))",
        "ebike": r"xe dap (may|dien)",
        "cycle": r"xe tho so",
        "rickshaw": r"xich lo",
        "cart": r"xe day",
        "animalcart": r"xe vat nuoi keo|xe bo keo|xe ngua keo",
    }
    vehicles = {code for code, pattern in vehicle_patterns.items() if hits(pattern, text)}
    if hits(r"xe (?:may(?! chuyen dung)|tay ga|so(?! (?:cho|luong)))", text) and not vehicles.intersection({"moto", "ganmay"}):
        vehicles.update({"moto", "ganmay"})
    if not vehicles and hits(ANIMAL, text):
        vehicles.add("animal")
    if not vehicles and hits(r"(?:de|tha) (?:bo|ngua|trau|vat nuoi) keo xe", text):
        vehicles.add("animalcart")
    if not vehicles and hits(r"nguoi di bo|toi di bo|toi dang di bo|di bo (?:tren|vao|len|qua) (?:duong )?cao toc", text):
        vehicles.add("ped")
    if not vehicles and hits(r"dan dat vat nuoi|dan vat nuoi|dat vat nuoi", text):
        vehicles.add("animal")
    facts = {
        key: boolean(text, fact.yes, fact.no)
        for key, fact in FACTS.items()
        if not fact.unit
    }
    if facts["tai_nan"] is True and hits(
        r"(xe|tai xe|nguoi lai) (khac|phia sau|doi dien) (?:da )?(gay|dan den) tai nan", text,
    ):
        facts["tai_nan"] = None
    facts["nguoi_dieu_khien_cho_di"] = hits(
        r"(csgt|canh sat giao thong|nguoi dieu khien giao thong) "
        r"(?:da )?(?:ra hieu lenh |ra hieu |huong dan |chi dan )?(?:cho|yeu cau) "
        r"(?:toi |xe |toi dieu khien xe )?(?:di|tiep tuc di|re trai|re phai|qua|di qua)(?! (?:huong khac|xe khac))",
        text,
    )
    if hits(r"(?:csgt|canh sat giao thong|nguoi dieu khien giao thong) "
            r"(?:da )?(?:ra hieu|ra hieu lenh|huong dan|chi dan|cho xe khac|cho huong khac)|"
            r"(?:theo|tuan theo) (?:hieu lenh|chi dan) (?:cua )?(?:csgt|canh sat giao thong)", text):
        if not facts["nguoi_dieu_khien_cho_di"]:
            facts["nguoi_dieu_khien_cho_di"] = None
    if hits(r"den (phu|mui ten) (mau )?xanh|den xanh mui ten|bien phu cho (re|di)", text):
        facts["vi_pham_den"] = None
    facts["tuoi_chu_the"] = quantity(
        r"\b(?:toi|nguoi lai|tai xe|nguoi dieu khien|nguoi vi pham) (?:moi |du )?" + NUMBER + r"\s*tuoi", raw
    )
    occurrence = raw
    report_dates = set()
    for pattern in REPORT_DATES:
        report_dates.update(dates(value) for value in pattern.findall(occurrence))
        occurrence = pattern.sub(" ", occurrence)
    if hits(r"ngay (?:truoc|sau)|khong ro ngay", words(occurrence)) or re.search(
        rf"(?<!phia )\b(?:truoc|sau|tu|den|toi) (?:ngay )?{DATE_TOKEN}\b", occurrence
    ):
        event_date = None
    else:
        event_date = dates(occurrence)
    facts.update(vehicle=next(iter(vehicles)) if len(vehicles) == 1 else None,
                 vehicle_options=vehicles or set(VEHICLE_NAMES), event_date=event_date,
                 report_date=next(iter(report_dates)) if len(report_dates) == 1 else None)

    excess = speed_delta(raw)
    # Negation scopes over the speed phrase, not an unrelated accident clause.
    facts["toc_do_phu_dinh"] = bool(re.search(
        r"\b(?:khong|chua|chang) (?:he |co |phai )*(?:chay |di )?"
        r"(?:(?:vuot |qua )+(?:toc do|gioi han)|lo |chay [0-9])", text
    ))
    facts["vuot_toc_do"] = None if facts["toc_do_phu_dinh"] else excess
    alcohol_number = r"(?<![\d.,])(-?\d+(?:[.,]\d+)?)"
    facts["con_khi"] = quantity(alcohol_number + r"\s*mg\s*/\s*(?:1\s*)?(?:lit(?: khi tho)?|l)\b", raw)
    facts["con_mau"] = quantity(alcohol_number + r"\s*mg\s*/\s*100\s*(?:ml|mililit)\b", raw)
    facts["tuoi_tre"] = quantity(r"\b(?:tre(?: em)?|be|chau|con)(?: (?:nha )?toi)? " + NUMBER + r"\s*tuoi", raw)
    # Tuổi trẻ được chở không phải tuổi người lái.
    driver_ages = [facts["tuoi_chu_the"],quantity(
        r"\b(?:nguoi |em |chau |con toi )?(?:du )?" + NUMBER
        + r"\s*tuoi (?:dang |da )?(?:lai|dieu khien|chay) (?:xe|o to|mo to)", raw)]
    explicit = {a for a in driver_ages if a is not None}
    facts["tuoi_lai"] = next(iter(explicit)) if len(explicit)==1 else None
    if facts["tuoi_lai"] is None and not explicit and hits(r"tuoi (?:lai|chay|dieu khien)|du tuoi lai",text):
        facts["tuoi_lai"] = quantity(r"\b" + NUMBER + r"\s*tuoi\b", raw)
    height_m = quantity(r"\b(?:cao|chieu cao) " + NUMBER + r"\s*(?:met|m)\b", raw)
    height_cm = quantity(r"\b(?:cao|chieu cao) " + NUMBER + r"\s*cm\b", raw)
    if height_cm is not None:
        converted = height_cm / 100
        height_m = converted if height_m is None or height_m == converted else None
    compact_heights = {
        Decimal(meters) + Decimal(centimeters) / 100
        for meters, centimeters in re.findall(r"\bcao\s+(\d+)\s*m\s*(\d{2})(?!\d)", raw)
    }
    if compact_heights:
        if height_m is not None:
            compact_heights.add(height_m)
        height_m = next(iter(compact_heights)) if len(compact_heights) == 1 else None
    facts["chieu_cao"] = height_m

    if hits(r"cho (?:theo )?(?:2|hai) nguoi|kep ba|cho (?:3|ba)(?: nguoi)? tinh ca (tai xe|nguoi lai)", text):
        facts["so_khach"] = Decimal(2)
    else:
        facts["so_khach"] = quantity(r"\bcho (?:theo )?(\d+) nguoi", text)
        if hits(r"cho ba nguoi", text):
            facts["so_khach"] = None
    count = quantity(r"\b(\d+) xe (?:di |chay )?(?:dan hang|ngang hang)", text)
    if count is None:
        count = quantity(r"\bdan hang (?:ngang )?(\d+) xe", text)
    if count is None and hits(r"ba xe (?:di |chay )?(?:dan hang|ngang hang)|dan hang (?:ngang )?ba xe", text):
        count = Decimal(3)
    facts["so_xe_ngang"] = count

    times = set()
    for hour, minute in re.findall(r"\b(\d{1,2})(?::|h| gio)\s*(\d{2})(?!\d)", raw):
        if int(hour) < 24 and int(minute) < 60:
            times.add(Decimal(hour) + Decimal(minute) / 60)
    if not times:
        times = {
            Decimal(hour) for hour in re.findall(r"\b(\d{1,2})\s*(?:h|gio)\b", raw)
            if int(hour) < 24
        }
    facts["gio"] = next(iter(times)) if len(times) == 1 else None
    # Không suy GPLX hết hạn từ ngày cấp hoặc một con số ngoài phạm vi.
    facts["qua_han_thang"] = expiry_months(raw, r"gplx")
    facts["qua_kiem_thang"] = expiry_months(raw, r"dang kiem|tem kiem dinh|giay kiem dinh|chung nhan kiem dinh")
    if hits(r"cho (?:ba|3) (?:hanh khach|nguoi khong (?:ke|tinh) (?:nguoi lai|tai xe))", text):
        facts["so_khach"] = Decimal(3)
    role_facts = evidence(text)
    if "chu_phuong_tien" in role_facts and facts.get("chu_phuong_tien") is not None:
        if facts["chu_phuong_tien"] != role_facts["chu_phuong_tien"]:
            role_facts["chu_phuong_tien"] = None
    facts.update(role_facts)
    facts.update(scope(raw))
    # A matched pattern inside a hypothetical clause is not evidence.
    for clause in re.split(r"[,.;!?](?!\d)|\bnhung\b", raw):
        phrase = words(clause)
        cue = DOUBT.search(phrase)
        if cue:
            tail = phrase[cue.end():].strip()
            for key, fact in FACTS.items():
                if facts.get(key) is not None and (hits(fact.yes, tail) or hits(fact.no, tail)):
                    facts[key] = None
    return facts


def compare(check: Check, actual) -> bool | None:
    if actual is None:
        return None
    if isinstance(check.expected, bool):
        return actual is check.expected
    lo, hi, left, right = check.expected
    lower, upper = Decimal(str(lo)), Decimal(str(hi))
    return (actual > lower or (left and actual == lower)) and (
        actual < upper or (right and actual == upper)
    )


def money(amount: int) -> str:
    return f"{amount:,}".replace(",", ".")


class Engine:
    def __init__(self, workbook: Path = WORKBOOK, *, embedding=True):
        self.embedding = embedding
        self.cases, self.urls, history = read_workbook(workbook)
        self.rules, self.facts = compile_rules(self.cases)
        self.graph = build_graph(self.cases, self.urls, history, self.rules, self.facts)
        self.aliases = [
            (node, data["normalized"], re.compile(r"(?<!\w)" + re.escape(data["normalized"]) + r"(?!\w)"))
            for node, data in self.graph.nodes(data=True)
            if data["kind"] == "Cách diễn đạt"
        ]

    def semantic_search(self, query, top_k=5):
        from semantic_search import build_index
        if not hasattr(self, "_search"):
            corpus = tuple((k, f"{c.label} {c.label} {self.rules[k].terms} {c.condition}")
                           for k, c in self.cases.items())
            self._search = build_index(corpus)
        return self._search(normalize_query(query), top_k)

    def candidates(self, query: str) -> dict[str, set[str]]:
        code = query.strip().upper()
        if code in self.cases:
            return {code: {code}}
        if measurement_clarification(query):
            return {}
        text = words(normalize_query(query))
        matches = [
            (match.start(), match.end(), node, term)
            for node, term, pattern in self.aliases
            for match in pattern.finditer(text)
        ]
        result = {}
        for start, stop, node, term in matches:
            if any(other_start <= start and stop <= other_stop and
                   (start, stop) != (other_start, other_stop)
                   for other_start, other_stop, _, _ in matches):
                continue
            for action in self.graph.successors(node):
                result.setdefault(self.graph.nodes[action]["case_id"], set()).add(term)
        # Dữ kiện định lượng cũng có thể xác định nhóm luật khi thiếu alias.
        extracted = extract(query)
        # The same event can give rise to different questions about different people.
        for topic, keys in (("belt", ("dai_tai_xe", "dai_khach")),
                            ("helmet", ("mu_nguoi_lai", "khach_mu")),
                            ("umbrella", ("dung_o", "khach_o"))):
            group = TOPICS[topic]
            if result.keys() & group or any(extracted.get(x) is True for x in keys):
                for code in group:
                    result.setdefault(code, set()).add("hành vi và vai trò")
        if (not result and extracted["tuoi_lai"] is not None
                and extracted["dang_van_hanh"] is True and extracted["tuoi_lai"] < 18):
            result={k:{"tuổi người điều khiển"} for k in AGE_RULES}
        if extracted.get("an_uong") is True and extracted["di_via_he"] is None:
            # "vỉa hè" alone is a location, not evidence of driving on it.
            result.pop("OT15", None)
        if not result and extracted["vuot_toc_do"] is not None:
            result = {code: {"chênh lệch tốc độ từ số đo"} for code in SPEED_CASES}
        driver_belt = hits(r"(?:lai|dieu khien) (?:xe )?(?:o to|xe hoi)|tai xe|nguoi lai", text)
        if (driver_belt and hits(r"day dai|day an toan", text)
                and not re.search(r"\b(?:hanh khach|nguoi ngoi|ghe phu|cho|ban toi|con toi)\b",text)
                and not result and scope(normalize_query(query)).get("dai_tai_xe") is False):
            result["OT01"] = {"vai trò người lái và dây an toàn"}
        if self.embedding:
            options = extracted["vehicle_options"] | {"general"}
        if self.embedding and not any(options & self.vehicle_codes(k) for k in result):
            ranked = [(k, score) for k, score in self.semantic_search(query, 12)
                      if options.intersection(self.vehicle_codes(k))]
            if ranked and ranked[0][1] >= 0.57:
                result = {}
            for k, score in ranked[:4]:
                if score >= max(0.57, ranked[0][1] - 0.07):
                    result[k] = {f"LSA cosine={score:.3f}"}
        # Keep the full retrieval log. Responsibility is decided after clarification.
        return self.expand_candidates(result)

    def expand_candidates(self, result: dict[str, set[str]]) -> dict[str, set[str]]:
        result = {code: set(terms) for code, terms in result.items()}
        for group in (AGE_RULES, SIGNAL_CASES.keys(), SPEED_CASES.keys() | SPEED_CRASH_CASES,
                      ALCOHOL_CASES.keys(), ALCOHOL_REFUSAL_CASES):
            matched = result.keys() & group
            if matched:
                terms = set().union(*(result[code] for code in matched))
                for code in group:
                    result.setdefault(code, set()).update(terms)
        return result

    def rule_node(self, case_id: str) -> str:
        return f"rule:{case_id}:{self.cases[case_id].starts.isoformat()}"

    def rule_at(self, case_id: str, event_date: date) -> str | None:
        event = event_date.isoformat()
        for node in self.graph.successors("act:" + case_id):
            data = self.graph.nodes[node]
            if data["kind"] == "Quy tắc" and data["effective_from"] <= event <= data.get(
                "effective_to", SNAPSHOT.isoformat()
            ):
                return node
        return None

    def vehicle_codes(self, case_id: str) -> set[str]:
        return {
            self.graph.nodes[node]["code"]
            for node in self.graph.successors(self.rule_node(case_id))
            if self.graph.nodes[node]["kind"] == "Phương tiện"
        }

    def citations(self, sanction: str) -> tuple[Evidence, ...]:
        return tuple(
            Evidence(self.graph.nodes[clause]["label"], self.graph.nodes[document]["url"])
            for clause in self.graph.successors(sanction)
            for document in self.graph.successors(clause)
        )

    def _result(self, case_id: str, rule: str, event_date: date, vehicle: str, trace: list[str],
                report_date: date | None = None) -> Answer:
        lines, references = [], []
        for node in self.graph.successors(rule):
            data = self.graph.nodes[node]
            if self.graph.edges[rule, node]["relation"] != "KẾT_LUẬN":
                continue
            label = data["label"]
            if "minimum" in data:
                label = f"Phạt tiền từ {money(data['minimum'])} đến {money(data['maximum'])} đồng."
            if vehicle == "ganmay" and data["kind"] in {"Điểm GPLX", "Xử phạt bổ sung"}:
                if data["kind"] == "Điểm GPLX" or label.startswith("Tước quyền sử dụng GPLX"):
                    label = f"Quy định về GPLX tại điều khoản ghi {label.lower()}. " \
                            "Cần xác định giấy phép thuộc diện áp dụng cho tình huống."
                    if event_date >= date(2025, 1, 1):
                        references.append(Evidence("Khoản 4 Điều 56 Luật Trật tự, an toàn giao thông đường bộ",
                                                   TRAFFIC_LAW_URL))
            sources = self.citations(node)
            lines.append(f"{label.rstrip('.')}.\n  Căn cứ " + " · ".join(ref.text for ref in sources) + ".")
            references.extend(sources)
        header = (
            f"{self.cases[case_id].label} — {self.cases[case_id].subject.lower()}, "
            f"ngày áp dụng {event_date:%d/%m/%Y}."
        )
        if report_date is not None and report_date <= SNAPSHOT:
            if event_date < date(2025, 1, 1) <= report_date:
                references.append(Evidence("Khoản 1 Điều 54 Nghị định 168/2024/NĐ-CP", self.urls["NĐ168"]))
            if case_id in CHILD_CASES and event_date < self.cases[case_id].starts <= report_date:
                references.append(Evidence("Điều 21 Nghị định 238/2026/NĐ-CP", self.urls["NĐ238"]))
        return Answer("answer", "\n".join([header, *lines]), (case_id,), evidence=tuple(dict.fromkeys(references)),
                      trace=tuple(trace))

    def answer(self, query: str, supplied: dict | None = None, *,
               interpreted: dict | None = None, candidate_ids: tuple[str, ...] = ()) -> Answer:
        if not query.strip():
            return Answer("clarify", "Nhập câu hỏi về một tình huống giao thông đường bộ.")
        found = self.candidates(query)
        # No retrieval (including LLM proposals) may turn an untyped reading into an offence.
        if not found and (clarification := measurement_clarification(query)):
            return clarification
        raw = normalize_query(query)
        supplied = supplied or {}
        speed_codes = set(SPEED_CASES) | SPEED_CRASH_CASES
        minimum_codes = {"GT-6-3-O", "GT-7-1-K", "GT-8-3-Đ"}
        candidates = set(found) | set(candidate_ids)
        signal = hits(r"vuot den do|khong chap hanh den tin hieu", words(raw))
        if signal and "km" in raw and (local_delta := speed_delta(raw)) is not None and local_delta > 0:
            return Answer("clarify", "Có cả tín hiệu đèn và tốc độ. Hãy tra từng hành vi riêng để đối chiếu đúng điều kiện.",
                          trace=("Nhận diện hai nhóm hành vi. Chưa gộp chế tài.",))
        if ("km" in raw or "ki lo met" in raw) and candidates <= speed_codes | minimum_codes:
            actual, lower, upper, excess = speed_readings(raw)
            local = extract(query)
            if actual and re.search(r"\b(?:khong|chua|chang) (?:he |co )?(?:chay|di) (?:xe )?\d", raw):
                return Answer("clarify", "Bạn đang phủ định số đo. Hãy nhập tốc độ thực tế của xe.")
            if actual and not local["toc_do_phu_dinh"]:
                for key, values in (("speed_min", lower), ("speed_max", upper)):
                    if supplied.get(key) is not None:
                        try:
                            number = Decimal(str(supplied[key]).replace(",", "."))
                            if number.is_finite() and number >= 0:
                                values.add(number)
                        except InvalidOperation:
                            pass
                if any(len(values) > 1 for values in (actual, lower, upper, excess)):
                    return Answer("clarify", "Có nhiều số đo cho cùng một đại lượng. Hãy sửa câu hỏi để chỉ giữ một tình huống.")
                speed = next(iter(actual))
                low, high = next(iter(lower), None), next(iter(upper), None)
                trace = [f"Tốc độ thực tế — {speed} km/h"]
                if low is not None and high is not None and low > high:
                    return Answer("clarify", "Tốc độ tối thiểu lớn hơn tốc độ tối đa. Hãy kiểm tra lại hai giới hạn.",
                                  trace=tuple(trace))
                if excess and high is not None and speed - high not in excess:
                    return Answer("clarify", "Độ vượt đã nêu không khớp với tốc độ thực tế và giới hạn. Hãy kiểm tra lại.",
                                  trace=tuple(trace))
                if low is None and high is None and not excess:
                    vehicle = supplied.get("vehicle") or local["vehicle"]
                    missing = ([] if vehicle else ["vehicle"]) + ["speed_min", "speed_max"]
                    choices = tuple(k for k in VEHICLE_NAMES if k in local["vehicle_options"]
                                    and any(k in self.vehicle_codes(c) for c in speed_codes | minimum_codes))
                    return Answer("clarify", f"Bạn chạy {speed} km/h. Hãy cho biết giới hạn trên đoạn đường hoặc làn xe này.",
                                  missing=tuple(missing), vehicle_options=choices, trace=tuple(trace))
                if low is not None:
                    trace.append(f"So với mức tối thiểu — {speed} {'<' if speed < low else '≥'} {low} km/h")
                if high is not None:
                    trace.append(f"So với mức tối đa — {speed} − {high} = {speed-high} km/h")
                if low is not None and speed < low:
                    if excess:
                        return Answer("clarify", "Số đo dưới mức tối thiểu nhưng câu hỏi cũng nêu vượt tốc độ. Hãy kiểm tra lại.")
                    codes = minimum_codes
                    updates = {"duoi_toi_thieu": True}
                elif high is not None and speed > high:
                    codes = speed_codes
                    updates = {"vuot_toc_do": speed-high}
                elif not excess:
                    detail = ("Không thấp hơn mức tối thiểu." if high is None else
                              "Không vượt mức tối đa." if low is None else
                              "Tốc độ nằm trong khoảng đã cung cấp.")
                    return Answer("excluded", detail + " Chỉ đối chiếu các giới hạn bạn đã nêu.", trace=tuple(trace))
                else:
                    codes = None
                if codes:
                    matches = {k: {"so sánh tốc độ"} for k in codes}
                    result = self._evaluate(query, {**supplied, **updates}, interpreted, (), matches)
                    return replace(result, trace=(*trace, *result.trace))
        return self._evaluate(query, supplied, interpreted, candidate_ids, found)

    def _evaluate(self, query, supplied, interpreted, candidate_ids, found):
        for code in candidate_ids:
            if code in self.cases:
                found.setdefault(code, set()).add("phân tích ngữ nghĩa LLM")
        if candidate_ids:
            found = self.expand_candidates(found)
        if not found:
            return Answer("no_data", "Không có dữ liệu về hành vi được hỏi trong bộ 300 trường hợp.")

        facts = extract(query)
        uncertain_signal = facts["nguoi_dieu_khien_cho_di"] is None
        if interpreted is not None:
            if DOUBT.search(words(normalize_query(query))):
                interpreted = {k:v for k,v in interpreted.items() if facts.get(k) is not None}
            role_values = evidence(words(normalize_query(query)))
            extract_before = {k:facts[k] for k in role_values}
            # Never let the model supply a unit for a bare alcohol reading.
            if set(interpreted) & {"con_mau", "con_khi"}:
                interpreted = {k: v for k, v in interpreted.items()
                               if k not in {"con_mau", "con_khi"} or facts[k] is not None}
            facts.update(interpreted)
            # Scope and conflicts resolved from local evidence take precedence over guesses.
            facts.update(extract_before)
            facts.update(scope(normalize_query(query)))
        if facts["toc_do_phu_dinh"]:
            facts["vuot_toc_do"] = None
        if uncertain_signal:
            facts["nguoi_dieu_khien_cho_di"] = None
        supplied = supplied or {}
        for key, value in supplied.items():
            if value is None:
                continue
            if key == "vehicle" and value in facts["vehicle_options"]:
                facts[key] = value
            elif key in {"event_date", "report_date"} and type(value) is date:
                facts[key] = value
            elif key in self.facts and not self.facts[key].unit and type(value) is bool:
                facts[key] = value
            elif key in self.facts and self.facts[key].unit:
                try:
                    number = Decimal(str(value).replace(",", "."))
                except InvalidOperation:
                    continue
                if number.is_finite() and number >= 0 and (self.facts[key].unit not in {"xe", "người"} or number == int(number)):
                    facts[key] = number

        vehicle = facts["vehicle"]
        possible = {vehicle} if vehicle is not None else facts["vehicle_options"]
        available = tuple(sorted(
            case_id for case_id in found
            if possible.intersection(self.vehicle_codes(case_id)) or "general" in self.vehicle_codes(case_id)
        ))
        if not available:
            return Answer("no_data", "Không có dữ liệu cho hành vi với loại phương tiện đã nêu.", tuple(sorted(found)))

        if (set(available) <= {"GT-6-12","GT-6-13","GT-6-14"} and vehicle=="oto"
                and facts.get("lang_lach") is True and facts.get("tai_nan") is True
                and facts.get("tai_pham") is True):
            # A lookup by code or a single LLM candidate must not hide a second applicable rule.
            available=("GT-6-13","GT-6-14")
        if query.strip().upper() not in self.cases:
            if (facts["hoi_khach"] is True
                    and all(self.cases[k].subject == "Người điều khiển" for k in available)):
                return Answer("no_data", "Những quy tắc tìm được áp dụng cho người điều khiển, "
                              "chưa có căn cứ áp dụng cho hành khách.",available,
                              trace=("Không chuyển trách nhiệm của người lái sang hành khách.",))
            # An age adjacent to "lái xe" is contextual when the question
            # mentions a separate offence. Do not substitute an age sanction.
            if AGE_RULES.intersection(available) and set(available) - AGE_RULES:
                if not hits(r"du tuoi|do tuoi|chua du tuoi|tuoi toi thieu",words(normalize_query(query))):
                    available = tuple(k for k in available if k not in AGE_RULES)
            narrowed = select_role(available, facts)
            if facts["hoi_khach"] is False:
                narrowed -= PASS_CODES
            if not narrowed:
                return Answer("no_data", "Không có quy tắc phù hợp với người được hỏi.", available)
            available = tuple(sorted(narrowed))
            if facts["hoi_khach"] is None and set(available) & PASS_CODES and set(available) - PASS_CODES:
                return Answer("clarify", "Bạn hỏi cho người lái hay người được chở?", available,
                              ("hoi_khach",),trace=("Cần phân biệt trách nhiệm của hai chủ thể.",))
        event_date = facts["event_date"]
        alcohol_family = ALCOHOL_CASES.keys() | ALCOHOL_REFUSAL_CASES
        if set(available) <= alcohol_family:
            bands = tuple(code for code in available if code in ALCOHOL_CASES)
            refusal = tuple(code for code in available if code in ALCOHOL_REFUSAL_CASES)
            measured = [facts[key] for key in ("con_khi", "con_mau") if facts[key] is not None]
            if refusal and facts["tu_choi_do"] is True and not measured:
                available = refusal
            elif bands and (not refusal or facts["tu_choi_do"] is False):
                matching = tuple(code for code in bands if any(
                    compare(check, facts[check.key]) is True for check in alcohol_checks(ALCOHOL_CASES[code])
                ))
                if len({ALCOHOL_CASES[code] for code in matching}) > 1:
                    return Answer("clarify", "Các số đo thuộc hai khung khác nhau. Hãy nhập riêng kết quả "
                                  "được dùng để xử lý, kèm đơn vị.", matching)
                if measured and not matching:
                    return Answer("no_data", "Các khung nồng độ cồn trong bộ dữ liệu áp dụng cho số đo lớn hơn 0.",
                                  bands)
                if len(matching or bands) > 1:
                    choices = set().union(*(self.vehicle_codes(code) for code in matching or bands))
                    needed = [key for key in ("vehicle", "event_date", "lai_xe_tren_duong") if facts[key] is None]
                    if not measured:
                        needed.extend(("con_khi", "con_mau"))
                    return Answer("clarify", "Cần xác định loại xe, thời điểm và một kết quả đo kèm đơn vị.",
                                  matching or bands, tuple(needed),
                                  vehicle_options=tuple(code for code in VEHICLE_NAMES if code in choices & possible))
                available = matching or bands
        if all(code in SIGNAL_CASES for code in available) and facts["nguoi_dieu_khien_cho_di"] is None:
            return Answer("clarify", "Cần xác nhận hướng áp dụng của hiệu lệnh.",
                          available, ("nguoi_dieu_khien_cho_di",),
                          trace=("Có hiệu lệnh nhưng chưa rõ xe đang hỏi được phép đi hay không.",))
        if all(code in SIGNAL_CASES for code in available) and facts["nguoi_dieu_khien_cho_di"]:
            if event_date is not None and date(2025, 1, 1) <= event_date <= SNAPSHOT:
                ref = Evidence("Điểm a và điểm b khoản 2 Điều 11 Luật Trật tự, an toàn giao thông đường bộ",
                               TRAFFIC_LAW_URL)
                return Answer("excluded", "Hiệu lệnh của người điều khiển giao thông được ưu tiên hơn đèn tín hiệu. "
                              "Nếu bạn đi đúng hiệu lệnh cho phép, quy tắc phạt theo đèn đỏ không áp dụng.",
                              available, evidence=(ref,))
            return Answer("clarify", "Cần xác định hiệu lệnh áp dụng cho đúng hướng đi và thời điểm.",
                          available, ("event_date",) if event_date is None else ())
        if all(case_id in SIGNAL_CASES for case_id in available) and len(available) > 1:
            accident = facts["tai_nan"]
            if accident is not None:
                available = tuple(code for code in available if SIGNAL_CASES[code] in (None, accident))
            if len(available) > 1:
                missing = [key for key in ("vehicle", "event_date", "tai_nan") if facts[key] is None]
                if missing:
                    choices = set().union(*(self.vehicle_codes(code) for code in available))
                    return Answer("clarify", "Cần bổ sung dữ kiện để chọn quy tắc về đèn tín hiệu.", available,
                                  tuple(missing), vehicle_options=tuple(
                                      code for code in VEHICLE_NAMES if code in choices & possible
                                  ))
        if not available:
            return Answer("no_data", "Không có nhánh quy định phù hợp trong bộ dữ liệu.")
        if len(available) > 1 and all(code in SPEED_CASES or code in SPEED_CRASH_CASES for code in available):
            available = tuple(code for code in available if all(
                compare(check, facts.get(check.key)) is not False for check in self.rules[code].checks
            ))
            if not available:
                return Answer("no_data", "Không có nhánh tốc độ phù hợp với các dữ kiện đã nêu.")
            if len(available) > 1:
                missing = tuple(key for key in ("vehicle", "event_date", "vuot_toc_do", "tai_nan") if facts[key] is None)
                if missing:
                    choices = set().union(*(self.vehicle_codes(code) for code in available))
                    return Answer("clarify", "Cần bổ sung dữ kiện để chọn khung vượt tốc độ.", available, missing,
                                  vehicle_options=tuple(code for code in VEHICLE_NAMES if code in choices & possible))
        # Các nhánh cùng hành vi phải được phân biệt bằng tiền đề, không bằng điểm truy xuất.
        for family in (AGE_RULES, {"GT-6-12", "GT-6-13", "GT-6-14"}, {"XM11","GT-7-11-C"},
                       {"GT-18-8-A","GT-18-9-A"}, {"XM02","GT-7-3-B"},
                       {"GT-13-5-A","GT-13-6-B"}, {"GT-16-1-Đ","GT-16-2-B"}):
            if len(available) < 2 or not set(available) <= family:
                continue
            viable = []
            needed = set()
            for code in available:
                # Keep exceptions for the final exclusion branch, even if the owner is known.
                states = [(c.key, compare(c, facts.get(c.key))) for c in self.rules[code].checks
                          if not c.exception]
                if not any(v is False for _, v in states):
                    viable.append(code)
                    needed.update(k for k, v in states if v is None)
            if not viable:
                return Answer("no_data", "Không có nhánh thỏa các tiền đề đã nêu.", available)
            if len(viable) > 1:
                if (set(viable)=={"GT-6-13","GT-6-14"} and not needed and vehicle=="oto"
                        and event_date and all(self.rule_at(code,event_date) for code in viable)):
                    nodes=[self.rule_at(code,event_date) for code in viable]
                    refs=tuple(dict.fromkeys(ref for node in nodes for sanction in self.graph.successors(node)
                        if self.graph.edges[node,sanction]["relation"]=="KẾT_LUẬN" for ref in self.citations(sanction)))
                    return Answer("no_data","Không có dữ liệu xác định cách áp dụng đồng thời hai nhánh. "
                                  "Cần thẩm định khoản 13, khoản 14 và điểm c khoản 15 Điều 6 NĐ168. "
                                  "Hệ thống chưa kết luận chế tài.",tuple(viable), evidence=refs,
                                  trace=("GT-6-13 — có tình tiết gây tai nạn.",
                                         "GT-6-14 — có tình tiết tái phạm.",
                                         "Chưa có quy tắc phối hợp hoặc ưu tiên. Không cộng hai chế tài."))
                if not vehicle:
                    needed.add("vehicle")
                if not event_date:
                    needed.add("event_date")
                return Answer("clarify", "Cần phân biệt các khung còn phù hợp." if needed
                              else "Nhiều quy tắc cùng thỏa. Cần kiểm tra riêng từng hành vi.",
                              tuple(viable),tuple(sorted(needed)),trace=("Chưa có kết luận duy nhất.",),
                              vehicle_options=tuple(sorted(possible)))
            available = tuple(viable)
        if set(available) == CHILD_CASES:
            if event_date is None:
                return Answer("clarify", "Cần ngày xảy ra để phân biệt hai phiên bản quy định về chở trẻ em.",
                              available, ("event_date",))
            if facts["cung_hang"] is False or facts["mot_hang"] is True:
                available = ("OT04",)
            elif facts["thieu_thiet_bi"] is False or (
                facts["kinh_doanh"] is True and event_date >= self.cases["OT04"].starts
            ):
                available = ("OT03",)
            elif event_date < self.cases["OT04"].starts and facts["thieu_thiet_bi"] is True:
                available = ("OT04",)
            else:
                return Answer("clarify", "Có hai hành vi cần xét riêng. Hãy hỏi riêng về vị trí ngồi hoặc "
                              "thiết bị an toàn để đối chiếu từng căn cứ.", available)
        if len(available) > 1:
            labels = " · ".join(f"{code} {self.cases[code].label}" for code in available)
            return Answer("clarify", f"Tìm thấy nhiều trường hợp. Hãy nhập một tình huống rõ hơn hoặc dùng mã. {labels}.",
                          available)

        case_id = available[0]
        case = self.cases[case_id]
        if "general" in self.vehicle_codes(case_id):
            vehicle = "general"
        trace = [f"Đối sánh {', '.join(sorted(found[case_id]))} → {case_id} → dòng Excel {case.row}."]
        if facts["hoi_khach"] is not None and case_id in PASS_CODES | {"OT01","OT02","XM01","XM10"}:
            trace.append("Vai trò được hỏi — " + ("người được chở" if facts["hoi_khach"] else "người lái"))
        for key, val in scope(normalize_query(query)).items():
            if key not in supplied:
                trace.append(f"Phạm vi phủ định / bất định — {key} = {val}")
        rule = self.rule_at(case_id, event_date) if event_date is not None else None
        if event_date is not None and rule is None:
            trace.append(f"Phiên bản chính trong bảng từ {case.starts:%d/%m/%Y} đến {SNAPSHOT:%d/%m/%Y}.")
            return Answer("version_gap", f"Không có dữ liệu phiên bản cho ngày {event_date:%d/%m/%Y}.",
                          available, trace=tuple(trace))

        if (owner_point := OWNER_RULES.get(case_id)) and facts["chu_phuong_tien"] is True and rule:
            return Answer("excluded", "Tình huống thuộc nhánh chủ phương tiện trực tiếp điều khiển. "
                          "Cần tra chế tài tương ứng tại Điều 32 Nghị định 168/2024/NĐ-CP.",
                          available, evidence=(Evidence(
                              f"Điểm {owner_point} khoản 3 Điều 47 Nghị định 168/2024/NĐ-CP", self.urls["NĐ168"],
                          ),), trace=tuple(trace))

        age = facts["tuoi_chu_the"]
        if age is not None and age < 18 and case_id not in {"GT-18-1", "GT-18-6", "XM14"}:
            return Answer("no_data", "Cần đối chiếu quy định xử lý người chưa thành niên trước khi kết luận chế tài.",
                          available, trace=tuple(trace))

        missing = [key for key, value in (("vehicle", vehicle), ("event_date", event_date)) if value is None]
        blocked, exceptions = [], []
        historical = rule is not None and event_date < case.starts
        for item in version_checks(case, self.rules[case_id], historical):
            alternatives = item if isinstance(item, tuple) else (item,)
            checks = [(check, compare(check, facts.get(check.key))) for check in alternatives]
            label = " / ".join(self.facts[check.key].label for check, _ in checks)
            if any(state is True for _, state in checks):
                trace.append(f"Đạt — {label}")
            elif all(state is False for _, state in checks) or (
                len({check.key for check, _ in checks}) > 1 and any(state is False for _, state in checks)
            ):
                (exceptions if any(check.exception for check, _ in checks) else blocked).append(label)
                trace.append(f"Không khớp — {label}")
            else:
                missing.extend(check.key for check, state in checks if state is None)
                trace.append(f"Thiếu dữ kiện — {label}")

        if exceptions and rule is not None and vehicle is not None and (case_id not in CHILD_CASES or not blocked):
            primary = rule + ":primary"
            return Answer("excluded", f"Không áp dụng quy tắc {case_id} vì tình huống thuộc ngoại lệ. {case.scope}",
                          available, evidence=self.citations(primary), trace=tuple(trace))
        if blocked:
            return Answer("no_data", f"Không có dữ liệu phù hợp trong bộ mẫu. {case.scope or ''}".strip(),
                          available, trace=tuple(trace))
        if missing:
            return Answer("clarify", "Cần bổ sung dữ kiện trước khi xác định chế tài.", available,
                          tuple(dict.fromkeys(missing)), trace=tuple(trace),
                          vehicle_options=tuple(code for code in VEHICLE_NAMES if code in possible))
        if (all(term.startswith("LSA cosine=") for term in found[case_id])
                and case_id not in candidate_ids and not supplied
                and not any(isinstance(c, Check) and c.expected is True
                            and facts.get(c.key) is True for c in self.rules[case_id].checks)):
            return Answer("clarify", f"Bạn có đang hỏi về {case.label}? Hãy xác nhận bằng mã {case_id}.",
                          available, trace=tuple(trace))
        return self._result(case_id, rule, event_date, vehicle, trace, facts["report_date"])

