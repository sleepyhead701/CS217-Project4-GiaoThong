"""Ba thuật toán TH3 trên Horn Rules. Chỉ tối ưu bản sao, giữ nguyên workbook."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from itertools import combinations, product
import json
from pathlib import Path

from engine import Engine
from knowledge import SNAPSHOT, SPEED_CASES, version_checks
from rules import ALCOHOL_CASES

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Horn:
    name: str
    lhs: frozenset
    rhs: str


def closure(seed, rules):
    known = set(seed)
    while True:
        new = {r.rhs for r in rules if r.lhs <= known} - known
        if not new:
            return known
        known.update(new)


def analyze(rows, include_rules=False):
    # Each row holds a disjunction of conjunctions and one or more conclusions.
    rules, events = [], defaultdict(list)
    for name, branches, conclusions in rows:
        for branch in branches:
            for rhs in conclusions:
                r = Horn(name, frozenset(branch), rhs)
                if rhs in r.lhs:
                    events["trivial"].append(name)
                else:
                    rules.append(r)
    # Preserve witnesses even if subsequent optimization removes a rule.
    for i, r in enumerate(rules):
        rest = rules[:i] + rules[i + 1 :]
        if r.lhs and r.lhs <= closure({r.rhs}, rest):
            events["cycles"].append(r.name)
        neg = r.rhs[4:] if r.rhs.startswith("Not ") else "Not " + r.rhs
        if neg in closure(r.lhs, rest):
            events["conflicts"].append(r.name)
    clean = rules.copy()
    for r in rules:
        rest = clean.copy()
        rest.remove(r)
        if r.rhs in closure(r.lhs, rest):
            events["redundant"].append(r.name)
            clean = rest
    for i, r in enumerate(clean):
        for fact in sorted(r.lhs):
            short = Horn(r.name, r.lhs - {fact}, r.rhs)
            candidate = clean[:i] + [short] + clean[i + 1 :]
            # Also verify that the shortened implication follows from the ORIGINAL rules.
            if r.rhs in closure(short.lhs, clean) and closure(
                short.lhs, candidate
            ) == closure(r.lhs, clean):
                events["shortened"].append([r.name, fact])
                clean, r = candidate, short
    # Independent trial of TH3 conflict elimination in input order.
    trial = rules.copy()
    for r in rules:
        rest = trial.copy()
        rest.remove(r)
        neg = r.rhs[4:] if r.rhs.startswith("Not ") else "Not " + r.rhs
        if neg in closure(r.lhs, rest):
            trial = rest
            events["trial_removed"].append(r.name)
    if include_rules:
        events["optimized"] = serialize(clean)
        events["conflict_trial"] = serialize(trial)
    return dict(before=len(rules), after=len(clean), **events)


def scan_intervals(items):
    """Detect internal gaps and intersections including single boundary points."""
    hits = []
    if not items:
        return hits
    ordered = sorted(items, key=lambda x: (x[1][0], not x[1][2], x[1][1]))
    previous, (_, end, _, right) = ordered[0]
    for key, (start, high, left, closed) in ordered[1:]:
        if start < end or (start == end and left and right):
            hits.append(["overlap", previous, key])
        elif start > end or (start == end and not left and not right):
            hits.append(["gap", previous, key])
        if high > end or (high == end and closed):
            previous, end, right = key, high, closed
    return hits


def version_windows(windows):
    # Inclusive dates mapped to half-open ranges.
    return scan_intervals(
        [(k, (a.toordinal(), b.toordinal() + 1, True, False)) for k, a, b in windows]
    )


def intersect(left, right):
    """Intersection of two interval constraints, respecting open endpoints."""
    a, b, l, r = left
    x, y, i, j = right
    low, high = max(a, x), min(b, y)
    closed_low = (low > a or l) and (low > x or i)
    closed_high = (high < b or r) and (high < y or j)
    if low > high or (low == high and not (closed_low and closed_high)):
        return None
    return low, high, closed_low, closed_high


def compatible(branch):
    values = {}
    for c in branch:
        old = values.get(c.key)
        val = c.expected
        if old is not None and old != val:
            if isinstance(old, bool) or isinstance(val, bool):
                return None
            val = intersect(old, val)
            if val is None:
                return None
        values[c.key] = val
    return values


def pair_review(branches):
    """Sweep all same-subject/vehicle variants, including each side of OR."""
    checked = 0
    matches = {}
    for group in branches.values():
        for (a, k, s, t, left, terms), (b, h, u, v, right, other) in combinations(
            group, 2
        ):
            if k == h or max(s, u) > min(t, v):
                continue
            checked += 1

            # Sharing a context (e.g. no accident) alone does not make two
            # different traffic acts competing sanctions for the same act.
            def triggers(side):
                return {
                    c.key
                    for c in side
                    if not c.exception
                    and c.key
                    not in {
                        "dang_van_hanh",
                        "hoi_khach",
                        "tai_nan",
                        "tai_pham",
                        "cao_toc",
                        "ham",
                        "lai_xe_tren_duong",
                        "gio",
                        "ghe_co_day",
                        "tuoi_tre",
                        "chieu_cao",
                        "nguoi_cong_vu",
                        "uu_tien",
                        "hai_banh",
                        "bao_tri",
                        "kinh_doanh",
                        "chu_phuong_tien",
                    }
                    and c.expected is not False
                }

            shared = triggers(left) & triggers(right)
            if not shared and not (terms & other):
                continue
            facts = compatible(left + right)
            if facts is None:
                continue
            example = {
                key: val if isinstance(val, bool) else [str(x) for x in val]
                for key, val in sorted(facts.items())
            }
            matches.setdefault(
                (a, b),
                dict(
                    versions=[a, b],
                    period=[str(max(s, u)), str(min(t, v))],
                    shared_facts=sorted(shared),
                    shared_alias=sorted(terms & other),
                    joint_constraints=example,
                    kind="shared_predicate" if shared else "alias_only",
                ),
            )
    return checked, list(matches.values())


def serialize(rules):
    return [{"id": r.name, "if": sorted(r.lhs), "then": [r.rhs]} for r in rules]


def inspect_file(path):
    # Format of the TH3 exercises. any_of holds OR branches, each branch is an AND.
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    rows = []
    seen = set()
    for r in data["rules"]:
        key = r["id"]
        if key in seen or ("any_of" in r) == ("if" in r):
            raise ValueError("ID trùng hoặc sai cấu trúc IF")
        seen.add(key)
        alternatives = r["any_of"] if "any_of" in r else [r["if"]]
        groups = [*alternatives, r["then"]]
        if (
            not isinstance(alternatives, list)
            or not alternatives
            or not r["then"]
            or not all(
                isinstance(g, list) and all(isinstance(x, str) and x.strip() for x in g)
                for g in groups
            )
        ):
            raise ValueError("Mỗi nhánh phải là một danh sách mệnh đề")
        rows.append((key, alternatives, r["then"]))
    return analyze(rows, include_rules=True)


def inspect(engine):
    graph = engine.graph
    rows, temporal, numeric, issues = [], [], defaultdict(list), []
    manual, conclusions = [], defaultdict(list)
    expanded = defaultdict(list)
    for k, rule in engine.rules.items():
        if any(
            c.key.startswith("confirm:")
            for item in rule.checks
            for c in (item if isinstance(item, tuple) else (item,))
        ):
            manual.append(k)
        case = engine.cases[k]
        windows = []
        for node in graph.successors("act:" + k):
            meta = graph.nodes[node]
            if meta["kind"] != "Quy tắc":
                continue
            start = date.fromisoformat(meta["effective_from"])
            end = date.fromisoformat(meta.get("effective_to", SNAPSHOT.isoformat()))
            windows.append((node, start, end))
            if end < start:
                temporal.append(["inverted", node])
            sanctions = [
                v
                for v in graph.successors(node)
                if graph.edges[node, v]["relation"] == "KẾT_LUẬN"
            ]
            if not sanctions or any(not engine.citations(v) for v in sanctions):
                issues.append(["missing_evidence", node])
            signature = tuple(
                sorted(
                    json.dumps(graph.nodes[v], sort_keys=True, ensure_ascii=False)
                    for v in sanctions
                )
            )
            checks = version_checks(case, rule, start < case.starts)
            alternatives = [x if isinstance(x, tuple) else (x,) for x in checks]
            branches = []
            for branch in product(*alternatives):
                if compatible(branch) is None:
                    issues.append(["unsatisfiable_branch", node])
                facts = set()
                for c in branch:
                    if c.key not in engine.facts:
                        issues.append(["unknown_fact", node, c.key])
                    if isinstance(c.expected, bool):
                        atom = ("" if c.expected else "Not ") + c.key
                        if (c.key if not c.expected else "Not " + c.key) in facts:
                            issues.append(["contradictory_premises", node, c.key])
                    else:
                        lo, hi, left, right = c.expected
                        if lo > hi or (lo == hi and not (left and right)):
                            issues.append(["empty_interval", node, c.key])
                        atom = c.key + str(c.expected)
                    facts.add(atom)
                for vehicle in sorted(engine.vehicle_codes(k)):
                    expanded[(vehicle, case.subject)].append(
                        (
                            node,
                            k,
                            start,
                            end,
                            branch,
                            {
                                s.strip().casefold()
                                for s in rule.terms.split("|")
                                if s.strip()
                            },
                        )
                    )
                    context = facts | {"vehicle=" + vehicle, "subject=" + case.subject}
                    conclusions[frozenset(context)].append(
                        (node, start, end, signature)
                    )
                    branches.append(context | {f"window={start}/{end}"})
            rows.append((node, branches, ["sanction=" + str(signature)]))
        if any(start > SNAPSHOT or end > SNAPSHOT for _, start, end in windows):
            temporal.append(["out_of_snapshot", k])
        temporal.extend(version_windows(windows))
        if not windows or max(b for _, _, b in windows) != SNAPSHOT:
            temporal.append(["missing_current", k])
        if (
            k in SPEED_CASES
            or k in ALCOHOL_CASES
            or k
            in {
                "GT-18-8-A",
                "GT-18-9-A",
                "GT-13-5-A",
                "GT-13-6-B",
                "GT-16-1-Đ",
                "GT-16-2-B",
            }
        ):
            for item in rule.checks:
                for c in item if isinstance(item, tuple) else (item,):
                    if isinstance(c.expected, tuple):
                        for vehicle in sorted(engine.vehicle_codes(k)):
                            numeric[vehicle + "/" + c.key].append((k, c.expected))
    pairs = set()
    for group in conclusions.values():
        for (a, s, t, x), (b, u, v, y) in combinations(group, 2):
            if a != b and max(s, u) <= min(t, v):
                pairs.add(("same_effect" if x == y else "different_effect", a, b))
    count, overlaps = pair_review(expanded)
    checks = [x for x in overlaps if x["kind"] == "shared_predicate"]
    return dict(
        cases=len(engine.cases),
        versions=len(rows),
        manual_count=len(manual),
        manual_ids=manual,
        closure_analysis=analyze(rows),
        same_premises=sorted(pairs),
        possible_overlap=checks,
        candidate_overlap=[x for x in overlaps if x["kind"] == "alias_only"],
        comparable_pairs=count,
        interval_groups=len(numeric),
        interval_issues={
            k: v for k, items in sorted(numeric.items()) if (v := scan_intervals(items))
        },
        temporal_issues=temporal,
        structural_issues=issues,
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--rules", type=Path)
    args = parser.parse_args()
    if args.rules:
        print(json.dumps(inspect_file(args.rules), ensure_ascii=False, indent=2))
        raise SystemExit
    data = inspect(Engine())
    path = ROOT / "results/validation"
    path.mkdir(exist_ok=True, parents=True)
    (path / "consistency.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8"
    )
    print({k: v for k, v in data.items() if k != "manual_ids"})
