"""Nạp bảng vi phạm và dựng đồ thị tri thức có căn cứ."""

from dataclasses import dataclass
from datetime import date, datetime
import json
from math import isfinite
from pathlib import Path
import re
import unicodedata

import networkx as nx
from openpyxl import load_workbook

from rules import (
    ALCOHOL_CASES, ALCOHOL_REFUSAL_CASES, ALCOHOL_REFUSAL_TERMS, ALCOHOL_TERMS, Check, FACTS, MOTION_CONDITIONS,
    RULES, SIGNAL_TERMS, Fact, Rule, alcohol_checks, flag, interval,
)

ROOT = Path(__file__).resolve().parent
WORKBOOK = ROOT / "data" / "300_loi_giao_thong.xlsx"
SNAPSHOT = date(2026, 11, 10)
VEHICLE_NAMES = {
    "oto": "Ô tô", "moto": "Mô tô", "ganmay": "Xe gắn máy",
    "special": "Xe máy chuyên dùng", "fourwheel": "Xe bốn bánh gắn động cơ",
    "bike": "Xe đạp", "ebike": "Xe đạp máy", "cycle": "Xe thô sơ khác",
    "rickshaw": "Xích lô", "cart": "Xe đẩy", "ped": "Đi bộ",
    "animal": "Dẫn dắt vật nuôi", "animalcart": "Xe vật nuôi kéo",
    "general": "Không phụ thuộc loại xe",
}
VEHICLE_SCOPE = {
    "Ô tô": ("oto",),
    "Mô tô": ("moto",),
    "Mô tô hoặc xe gắn máy": ("moto", "ganmay"),
    "Xe máy chuyên dùng": ("special",),
    "Xe bốn bánh gắn động cơ": ("fourwheel",),
    "Xe đạp, xe đạp máy hoặc xe thô sơ khác": ("bike", "ebike", "cycle", "rickshaw", "cart"),
    "Xe đạp hoặc xe đạp máy": ("bike", "ebike"),
    "Xe đạp, xe đạp máy hoặc xích lô": ("bike", "ebike", "rickshaw"),
    "Xe đạp máy": ("ebike",),
    "Xe đẩy": ("cart",),
    "Đi bộ": ("ped",),
    "Vật nuôi hoặc xe vật nuôi kéo": ("animal", "animalcart"),
    "Xe vật nuôi kéo": ("animalcart",),
    "Không phụ thuộc loại xe": ("general",),
    "Ô tô, mô tô, xe gắn máy hoặc xe bốn bánh gắn động cơ": ("oto", "moto", "ganmay", "fourwheel"),
}
DOCUMENTS = {
    "NĐ168": "Nghị định 168/2024/NĐ-CP", "NĐ238": "Nghị định 238/2026/NĐ-CP",
    "NĐ100": "Nghị định 100/2019/NĐ-CP", "NĐ123": "Nghị định 123/2021/NĐ-CP",
}

HEADERS = (
    "Mã lỗi", "Hành vi chuẩn hóa", "Phương tiện", "IF · Điều kiện áp dụng",
    "Ngoại lệ và nhánh liên quan", "THEN · Xử phạt chính", "Phạt tối thiểu (đ)",
    "Phạt tối đa (đ)", "Căn cứ xử phạt chính", "Trừ điểm GPLX", "Xử phạt bổ sung",
    "Căn cứ điểm hoặc bổ sung", "Nhóm tri thức", "Từ khóa đối sánh",
    "Phiên bản từ ngày", "Căn cứ sửa đổi", "Mã nguồn",
    "Chủ thể", "Biện pháp khắc phục", "Căn cứ khắc phục",
)
SIGNAL_CASES = {
    "OT06": False, "GT-6-10-B": True, "GT-7-7-C": False, "GT-7-10-B": True,
    "GT-8-7-C": False, "GT-8-8-D": True, "GT-9-2-Đ": None, "GT-10-1-B": None,
}
SPEED_CASES = {
    "GT-6-3-A": (5, 10, True, False), "OT05": (10, 20, True, True),
    "GT-6-6-A": (20, 35, False, True), "GT-6-7-A": (35, float("inf"), False, False),
    "GT-7-2-B": (5, 10, True, False), "GT-7-4-A": (10, 20, True, True),
    "GT-7-8-A": (20, float("inf"), False, False),
    "GT-8-3-A": (5, 10, True, False), "GT-8-4-A": (10, 20, True, True),
    "GT-8-6-A": (20, float("inf"), False, False),
}
SPEED_CRASH_CASES = {"GT-6-10-A", "GT-7-10-A", "GT-8-8-A"}
SPEED_TERMS = (
    "quá tốc độ | vượt tốc độ | đoạn giới hạn | đoạn đường giới hạn | vượt giới hạn | "
    "chỉ cho chạy | tốc độ tối đa | tốc độ cho phép"
    " | kim đồng hồ | đồng hồ chỉ"
)
OWNER_RULES = {
    "GT-13-4-A": "a", "GT-13-7-A": "a", "GT-13-7-B": "a", "GT-13-8-A": "a",
    "GT-14-2-A": "a", "GT-14-3-A": "a", "GT-16-1-A": "a", "GT-16-2-A": "a", "GT-16-2-D": "a",
    "GT-13-5-A": "b", "GT-13-6-B": "b", "GT-16-1-Đ": "b", "GT-16-2-B": "b",
    "GT-13-9-A": "d",
}
OWNER_CONDITION = "Người điều khiển không đồng thời là chủ phương tiện."
TRAFFIC_LAW_URL = "https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/3/55-vbhn-vpqh.pdf"


def fold(value: str) -> str:
    normalized = unicodedata.normalize("NFD", value.lower().replace("đ", "d").replace("Đ", "d"))
    return "".join(char for char in normalized if not unicodedata.combining(char))


def words(value: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", fold(value)))


def clause_label(reference: str) -> str:
    for short, full in DOCUMENTS.items():
        reference = reference.replace(short, full)
    return reference


def describe(check: Check, facts: dict[str, Fact]) -> str:
    fact = facts[check.key]
    if isinstance(check.expected, bool):
        label = fact.label.rstrip("?") + "? "
        return label + ("Có" if check.expected else "Không")
    lo, hi, left, right = check.expected
    bounds = ("[" if left else "(") + f"{lo:g}; {hi:g}" + ("]" if right else ")")
    return f"{fact.label} {bounds} {fact.unit}"


@dataclass(frozen=True)
class Case:
    id: str
    label: str
    vehicle: str
    condition: str
    scope: str
    primary: str
    minimum: int | None
    maximum: int | None
    reference: str
    points: int | None
    additional: str | None
    secondary_reference: str | None
    group: str
    keywords: str
    starts: date
    amendment: str | None
    source: str
    subject: str
    remedy: str | None
    remedy_reference: str | None
    row: int


@dataclass(frozen=True)
class History:
    id: str
    starts: date
    ends: date
    minimum: int
    maximum: int
    reference: str
    additional: str | None
    secondary_reference: str | None
    amendment: str | None


def read_workbook(filename: Path) -> tuple[dict[str, Case], dict[str, str], list[History]]:
    workbook = load_workbook(filename, read_only=True, data_only=True)
    cases = {}
    primary_references = set()
    try:
        data = iter(workbook["Bảng vi phạm"].values)
        for _ in range(4):
            next(data)
        if tuple(next(data)[:len(HEADERS)]) != HEADERS:
            raise ValueError("Tiêu đề bảng vi phạm không khớp cấu trúc dữ liệu.")
        for row_number, row in enumerate(data, 6):
            cells = list(row[:len(HEADERS)])
            if all(value is None for value in cells):
                continue
            case_id = cells[0]
            if not case_id or case_id in cases or not isinstance(cells[14], (datetime, date)):
                raise ValueError(f"Dòng {row_number} có mã trùng, thiếu mã hoặc thiếu ngày hiệu lực.")
            if isinstance(cells[14], datetime):
                cells[14] = cells[14].date()
            case = Case(*cells, row_number)
            if case.vehicle not in VEHICLE_SCOPE or not case.reference or not case.condition:
                raise ValueError(f"Dòng {row_number} thiếu phương tiện, điều kiện hoặc căn cứ.")
            if case.reference in primary_references or case.starts > SNAPSHOT:
                raise ValueError(f"Dòng {row_number} trùng căn cứ chính hoặc nằm ngoài mốc dữ liệu.")
            primary_references.add(case.reference)
            if case.primary == "Phạt tiền" and not (
                isinstance(case.minimum, int) and isinstance(case.maximum, int)
                and 0 < case.minimum <= case.maximum
            ):
                raise ValueError(f"Khung tiền tại dòng {row_number} không hợp lệ.")
            if case.primary != "Phạt tiền" and (
                case.primary not in {"Cảnh cáo", "Tịch thu phương tiện"}
                or case.minimum is not None or case.maximum is not None
            ):
                raise ValueError(f"Dòng {row_number} có hình thức xử phạt hoặc số tiền không hợp lệ.")
            if len((case.secondary_reference or "").splitlines()) != int(bool(case.points)) + int(bool(case.additional)):
                raise ValueError(f"Dòng {row_number} thiếu căn cứ trừ điểm hoặc xử phạt bổ sung.")
            if bool(case.remedy) != bool(case.remedy_reference) or not case.subject:
                raise ValueError(f"Dòng {row_number} thiếu chủ thể hoặc căn cứ khắc phục.")
            if case.id in OWNER_RULES and OWNER_CONDITION not in case.condition.splitlines():
                raise ValueError(f"Dòng {row_number} thiếu điều kiện về chủ phương tiện tại khoản 3 Điều 47.")
            cases[case_id] = case

        urls = {
            key: url
            for key, _, url in workbook["Quy ước và nguồn"].iter_rows(
                min_row=16, max_col=3, values_only=True
            )
            if key in DOCUMENTS and isinstance(url, str) and url.startswith("https://")
        }
        history = []
        for row in workbook["Phiên bản lịch sử"].iter_rows(min_row=6, max_col=9, values_only=True):
            if not row[0]:
                continue
            case_id, starts, ends, *sanctions = row
            starts, ends = (v.date() if isinstance(v, datetime) else v for v in (starts, ends))
            if case_id not in cases or not isinstance(starts, date) or not isinstance(ends, date):
                raise ValueError(f"Phiên bản lịch sử thiếu mã hoặc ngày hợp lệ {case_id}.")
            if not starts <= ends < cases[case_id].starts or any(
                h.id == case_id and h.starts <= ends and starts <= h.ends for h in history
            ):
                raise ValueError(f"Phiên bản lịch sử chồng thời gian cho {case_id}.")
            version = History(case_id, starts, ends, *sanctions)
            if not (isinstance(version.minimum, int) and isinstance(version.maximum, int)
                    and 0 < version.minimum <= version.maximum and version.reference
                    and bool(version.additional) == bool(version.secondary_reference)):
                raise ValueError(f"Khung phạt hoặc căn cứ lịch sử không hợp lệ cho {case_id}.")
            history.append(version)
    finally:
        workbook.close()

    if not RULES.keys() <= cases.keys():
        raise ValueError(f"Thiếu mã của bộ luật gốc {sorted(RULES.keys() - cases.keys())}.")
    if urls.keys() != DOCUMENTS.keys():
        raise ValueError("Thiếu đường dẫn văn bản xử phạt trong bảng nguồn.")
    return cases, urls, history


def compile_rules(cases: dict[str, Case]) -> tuple[dict[str, Rule], dict[str, Fact]]:
    rules, facts = dict(RULES), dict(FACTS)
    for case in cases.values():
        if case.id in rules:
            continue
        if case.id in ALCOHOL_CASES:
            rules[case.id] = Rule(ALCOHOL_TERMS, (
                flag("lai_xe_tren_duong"), alcohol_checks(ALCOHOL_CASES[case.id]),
            ))
            continue
        if case.id in ALCOHOL_REFUSAL_CASES:
            rules[case.id] = Rule(ALCOHOL_REFUSAL_TERMS, (flag("tu_choi_do"), flag("nguoi_cong_vu")))
            continue
        if case.id in SIGNAL_CASES and case.id != "GT-10-1-B":
            checks = [flag("vi_pham_den")]
            accident = SIGNAL_CASES[case.id]
            if accident is not None:
                checks.append(flag("tai_nan", accident))
            rules[case.id] = Rule(SIGNAL_TERMS, tuple(checks))
            continue
        if case.id in SPEED_CASES or case.id in SPEED_CRASH_CASES:
            crashed = case.id in SPEED_CRASH_CASES
            low, high, left, right = SPEED_CASES.get(case.id, (0, float("inf"), False, False))
            rules[case.id] = Rule(SPEED_TERMS, (
                interval("vuot_toc_do", low, high, left=left, right=right), flag("tai_nan", crashed),
            ))
            continue
        checks = []
        terms = case.keywords or ""
        for index, statement in enumerate(case.condition.splitlines(), 1):
            if statement == "Chính hành vi được hỏi không gây tai nạn giao thông.":
                checks.append(flag("tai_nan", False))
                continue
            if statement in MOTION_CONDITIONS:
                key, aliases = MOTION_CONDITIONS[statement]
                checks.append(flag(key))
                terms = " | ".join(filter(None, (terms, aliases)))
                continue
            if statement == OWNER_CONDITION:
                checks.append(flag("chu_phuong_tien", False, exception=True))
                continue
            key = f"confirm:{case.id}:{index}"
            facts[key] = Fact(f"Xác nhận điều kiện {statement.rstrip('.')}")
            checks.append(flag(key))
        rules[case.id] = Rule(terms, tuple(checks))
    return rules, facts


def version_checks(case: Case, rule: Rule, historical: bool) -> tuple[Check | tuple[Check, ...], ...]:
    if case.id == "OT04" and historical:
        return tuple(check for check in rule.checks if check != flag("kinh_doanh", False, exception=True))
    return rule.checks


def build_graph(cases: dict[str, Case], urls: dict[str, str], history: list[History],
                rules: dict[str, Rule], facts: dict[str, Fact]) -> nx.DiGraph:
    graph = nx.DiGraph(snapshot=SNAPSHOT.isoformat())

    def link(origin, target, relation, kind, label, **attrs):
        graph.add_node(target, kind=kind, label=label, **attrs)
        graph.add_edge(origin, target, relation=relation)

    def evidence(sanction, ref, code, version):
        clause = f"clause:{version}:{ref}"
        link(sanction, clause, "CĂN_CỨ", "Điều khoản", clause_label(ref), version=version)
        link(clause, f"doc:{code}", "THUỘC_VĂN_BẢN", "Văn bản", DOCUMENTS[code], url=urls[code])

    def add_rule(case, starts, ends=None):
        rule = f"rule:{case.id}:{starts.isoformat()}"
        data = {"effective_from": starts.isoformat(), "excel_row": case.row, "conditions_logic": "AND",
                "condition": case.condition, "scope": case.scope or ""}
        if ends:
            data["effective_to"] = ends.isoformat()
            if case.id == "OT04":
                data["scope"] = "Áp dụng theo điểm m khoản 3 Điều 6 Nghị định 168/2024/NĐ-CP trước khi sửa đổi."
        link("act:" + case.id, rule, "CÓ_TRƯỜNG_HỢP", "Quy tắc", case.id, **data)
        link(rule, "subject:" + case.subject, "CHỦ_THỂ", "Chủ thể", case.subject)
        for vehicle in VEHICLE_SCOPE[case.vehicle]:
            link(rule, "vehicle:" + vehicle, "ÁP_DỤNG_CHO", "Phương tiện", VEHICLE_NAMES[vehicle], code=vehicle)
        for index, item in enumerate(version_checks(case, rules[case.id], ends is not None), 1):
            alternatives = item if isinstance(item, tuple) else (item,)
            description = " HOẶC ".join(describe(check, facts) for check in alternatives)
            predicates = []
            for check in alternatives:
                value = check.expected
                if isinstance(value, tuple):
                    lo, hi, left, right = value
                    value = {"minimum": lo, "maximum": hi if isfinite(hi) else None,
                             "include_minimum": left, "include_maximum": right}
                predicates.append({"fact": check.key, "expected": value, "exception": check.exception,
                                   "unit": facts[check.key].unit})
            link(rule, f"{rule}:if:{index}", "YÊU_CẦU", "Điều kiện IF", description,
                 alternatives_json=json.dumps(predicates, ensure_ascii=False, allow_nan=False))
        return rule

    for case in cases.values():
        action = "act:" + case.id
        graph.add_node(action, kind="Hành vi", label=case.label, case_id=case.id)
        rule = add_rule(case, case.starts)
        link(action, "group:" + case.group, "THUỘC_NHÓM", "Nhóm", case.group)

        for alias in re.split(r"\s*\|\s*", f"{case.label} | {case.keywords or ''} | {rules[case.id].terms}"):
            term = words(alias)
            if term:
                node = "term:" + term
                graph.add_node(node, kind="Cách diễn đạt", label=alias, normalized=term)
                graph.add_edge(node, action, relation="ĐỐI_SÁNH")
        primary = f"{rule}:primary"
        attributes = {}
        if case.minimum is not None and case.maximum is not None:
            attributes = {"minimum": case.minimum, "maximum": case.maximum}
        link(rule, primary, "KẾT_LUẬN", "Xử phạt chính", case.primary, **attributes)
        evidence(primary, case.reference, "NĐ168", case.starts.isoformat())
        if case.amendment:
            amendment_target = rule + ":remedy" if case.remedy and case.amendment.startswith("Khoản 5 Điều 19 ") else primary
            evidence(amendment_target, case.amendment, "NĐ238", case.starts.isoformat())
        secondary = (case.secondary_reference or "").splitlines()
        if case.points:
            points = f"{rule}:points"
            link(rule, points, "KẾT_LUẬN", "Điểm GPLX", f"Trừ {case.points} điểm GPLX", points=case.points)
            evidence(points, secondary[0], "NĐ168", "2025-01-01")
        if case.additional:
            additional = f"{rule}:additional"
            link(rule, additional, "KẾT_LUẬN", "Xử phạt bổ sung", case.additional)
            evidence(additional, secondary[-1], "NĐ168", "2025-01-01")
        if case.remedy:
            remedy = f"{rule}:remedy"
            link(rule, remedy, "KẾT_LUẬN", "Khắc phục hậu quả", case.remedy)
            evidence(remedy, case.remedy_reference, "NĐ168", case.starts.isoformat())
        if owner_point := OWNER_RULES.get(case.id):
            evidence(rule, f"Điểm {owner_point} khoản 3 Điều 47 NĐ168", "NĐ168", "2025-01-01")
    for historical in history:
        rule = add_rule(cases[historical.id], historical.starts, historical.ends)
        primary, additional = rule + ":primary", rule + ":additional"
        version = historical.starts.isoformat()
        link(rule, primary, "KẾT_LUẬN", "Xử phạt chính", "Phạt tiền",
             minimum=historical.minimum, maximum=historical.maximum)
        source = historical.reference.rsplit(" ", 1)[-1]
        evidence(primary, historical.reference, source, version)
        if historical.amendment:
            evidence(primary, historical.amendment, "NĐ123", version)
        if historical.additional:
            link(rule, additional, "KẾT_LUẬN", "Xử phạt bổ sung", historical.additional)
            evidence(additional, historical.secondary_reference, source, version)
    return graph


if __name__ == "__main__":
    case_data, source_urls, history = read_workbook(WORKBOOK)
    rules, facts = compile_rules(case_data)
    knowledge_graph = build_graph(case_data, source_urls, history, rules, facts)
    target = ROOT / "results" / "validation" / "do_thi.graphml"
    target.parent.mkdir(exist_ok=True,parents=True)
    nx.write_graphml(knowledge_graph, target)
    print(f"{knowledge_graph.number_of_nodes()} nút, {knowledge_graph.number_of_edges()} cạnh → {target}")

