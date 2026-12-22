"""Kiểm tra gói tri thức, đáp án biên tập và tải lại nguồn chính thức khi được yêu cầu."""

from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime, timezone
from hashlib import sha256
from io import StringIO
import json
import subprocess
import sys
import unittest

import networkx as nx
from openpyxl import load_workbook

from benchmark import citation_ids, load_dataset, save_result
from engine import Engine
from knowledge import ROOT, WORKBOOK, read_workbook


def audit_gold() -> dict:
    dataset = load_dataset()
    cases, _, history = read_workbook(WORKBOOK)
    checked = []
    for item in dataset["cases"]:
        expected = item["expected"]
        if expected["status"] != "answer":
            continue
        case = cases[expected["case_id"]]
        event = date.fromisoformat(item["scenario_date"])
        applicable = case
        if event < case.starts:
            applicable = next(version for version in history if version.id == case.id and version.starts <= event <= version.ends)
        penalty = expected["penalty"]
        assert (penalty["minimum"], penalty["maximum"]) == (applicable.minimum, applicable.maximum), item["id"]
        references = set(citation_ids(applicable.reference))
        for field in ("secondary_reference", "amendment"):
            reference = getattr(applicable, field)
            if reference:
                references.update(citation_ids(reference))
        # Điều khoản chuyển tiếp phụ thuộc cả ngày xảy ra và ngày nhận thông báo.
        substantive = {ref for ref in expected["citations"] if ref not in {"168:54:1:", "238:21::"}}
        assert substantive == references, (item["id"], substantive, references)
        if applicable is case:
            assert penalty["points"] == (case.points or 0), item["id"]
            assert penalty["kind"] == ("fine" if case.primary == "Phạt tiền" else "warning"), item["id"]
        else:
            assert penalty["points"] == 0 and penalty["kind"] == "fine", item["id"]
        additional = applicable.additional or ""
        if penalty["license_months"]:
            low, high = penalty["license_months"]
            assert f"{low}–{high} tháng" in additional, item["id"]
        else:
            assert "Tước quyền sử dụng GPLX" not in additional, item["id"]
        checked.append(item["id"])
    return {
        "questions": len(dataset["cases"]), "sanction_answers_checked": len(checked),
        "checked_ids": checked, "categories": dict(Counter(item["category"] for item in dataset["cases"])),
        "splits": dict(Counter(item["split"] for item in dataset["cases"])),
        "review_status": dataset["review_status"],
    }


def audit(crawl: bool = False, tests: bool = False) -> dict:
    engine = Engine()
    from consistency import inspect
    checks=inspect(engine)
    target=ROOT/"results"/"validation"
    target.mkdir(parents=True,exist_ok=True)
    (target/"consistency.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding="utf8")
    if not (target/"do_thi.graphml").exists():
        nx.write_graphml(engine.graph,target/"do_thi.graphml")
    saved = nx.read_graphml(ROOT / "results" / "validation" / "do_thi.graphml")
    assert saved.nodes == engine.graph.nodes and saved.edges == engine.graph.edges
    workbook = load_workbook(WORKBOOK)
    try:
        violations = workbook["Bảng vi phạm"]
        assert len(engine.cases) == 300
        assert len({case.reference for case in engine.cases.values()}) == 300
        assert violations.tables["ViPhamGiaoThong"].ref == "A5:X305"
        assert all(violations.cell(row, col).value for row in range(6,306) for col in (21,22))
        assert all(cell.data_type != "e" for sheet in workbook for row in sheet for cell in row)
        hyperlinks = sum(cell.hyperlink is not None for row in violations for cell in row)
        assert hyperlinks == 322
        assert not any(isinstance(cell.value,str) and "BT1" in cell.value for sheet in workbook for row in sheet for cell in row)
    finally:
        workbook.close()
    report = {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(), "as_of": "2026-11-10",
        "workbook_sha256": sha256(WORKBOOK.read_bytes()).hexdigest(), "current_cases": len(engine.cases),
        "graph_nodes": len(engine.graph), "graph_edges": engine.graph.number_of_edges(),
        "rule_versions": sum(data["kind"] == "Quy tắc" for _,data in engine.graph.nodes(data=True)),
        "rules_with_manual_confirmation": sum(
            any(check.key.startswith("confirm:") for item in rule.checks
                for check in (item if isinstance(item,tuple) else (item,)))
            for rule in engine.rules.values()
        ),
        "TH3": {key:checks[key] for key in ("closure_analysis","same_premises","temporal_issues",
               "interval_issues","structural_issues","possible_overlap","candidate_overlap","comparable_pairs")},
        "hyperlinks": hyperlinks, "gold": audit_gold(),
        "official_source_check": {"state":"not_run"},
    }
    if crawl:
        output = ROOT / "results"
        output.mkdir(exist_ok=True)
        command = [sys.executable, "-B", "-X", "utf8", str(ROOT / "crawl_nguon.py"), "--lich-su",
                   "--csv", str(output / "legal_source_audit.csv"),
                   "--nguyen-van-json", str(output / "official_excerpts.json")]
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=180)
        if completed.returncode:
            raise ValueError(completed.stderr or completed.stdout)
        report["official_source_check"] = {"state":"completed", "log":completed.stdout.strip()}
    if tests:
        suite = unittest.defaultTestLoader.discover(str(ROOT),pattern="test*.py",top_level_dir=str(ROOT))
        output = StringIO()
        result = unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
        report["tests"] = {
            "run":result.testsRun, "passed":result.testsRun-len(result.skipped)-len(result.failures)-len(result.errors),
            "failures":len(result.failures), "errors":len(result.errors),
            "skipped":[{"test":str(test),"reason":reason} for test,reason in result.skipped],
            "successful":result.wasSuccessful(),
        }
        (ROOT / "results").mkdir(exist_ok=True)
        (ROOT / "results" / "validation" / "test_output.txt").write_text(output.getvalue(),encoding="utf-8")
        if not result.wasSuccessful():
            raise ValueError(output.getvalue())
    return report


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--crawl", action="store_true")
    parser.add_argument("--tests", action="store_true")
    args = parser.parse_args()
    report = audit(args.crawl,args.tests)
    destination = ROOT / "results" / "validation" / "audit.json"
    save_result(destination, report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
