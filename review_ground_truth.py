"""Review v1 against frozen sources. Offline, no model predictions or API calls."""
from collections import Counter
from datetime import date
import csv
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import unicodedata

from benchmark import citation_ids, load_dataset
from crawl_nguon import sanction, verify_workbook_excerpts
from knowledge import WORKBOOK, read_workbook

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'review_v1'
CUT = date(2026, 11, 10)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_baseline(manifest):
    changes = [f for f, digest in manifest["files"].items()
               if not (ROOT/f).is_file() or hashlib.sha256((ROOT/f).read_bytes()).hexdigest() != digest]
    require(not changes, "Khác Baseline, hãy dùng bản đã lưu trong tag. File thay đổi: " + str(changes))


def csv_file(name, headers, rows):
    with (OUT/name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)


def refset(item):
    return {ref for field in ("reference", "secondary_reference", "amendment")
            for line in (getattr(item, field, None) or "").splitlines()
            for ref in citation_ids(line)}


def versions_at(when, code, current, history):
    if not code or not when or when > CUT:
        return []
    return [x for x in [current[code], *history] if x.id == code
            and x.starts <= when <= getattr(x, "ends", CUT)]


def expected_penalty(x):
    other = x.additional or ""
    months = re.search(r"(\d+)[–-](\d+) tháng", other)
    require(not other or (months and "Tước" in other), f"{x.id} có hình thức bổ sung cần duyệt")
    return dict(kind="fine" if getattr(x, "primary", "Phạt tiền") == "Phạt tiền" else "warning",
                minimum=x.minimum, maximum=x.maximum, points=getattr(x, "points", 0) or 0,
                license_months=list(map(int, months.groups())) if months else None, confiscated=[])


def compare_sources(codes, cases):
    excerpts = json.loads(read("results/official_excerpts.json"))
    verify_workbook_excerpts(WORKBOOK, excerpts)
    with (ROOT/"results/legal_source_audit.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = {r[0]: r for r in list(csv.reader(f))[1:]}
    for code in codes:
        c = cases[code]
        row = rows[code]
        parts = excerpts[code][0].split("\n\n")
        anchor = parts[1] if c.reference.startswith("Điểm ") else parts[0]
        require(hashlib.sha256(anchor.encode()).hexdigest() == row[-1], f"{code} trích đoạn")
        require(sanction(parts[0]) == (c.primary, c.minimum, c.maximum), f"{code} khung tiền")
        compare = [c.id, c.row, c.reference, c.primary, c.minimum, c.maximum, c.points, c.secondary_reference,
                   c.remedy_reference, c.amendment, c.starts.isoformat()]
        require(row[:11] == [str(x) if x is not None else "" for x in compare], f"{code} bảng nguồn")
        require(excerpts[code][1] == row[11], f"{code} URL gốc")
        if c.amendment:
            require((excerpts[code][3] or excerpts[code][1]) == row[12], f"{code} URL sửa đổi")


def status_for(n):
    return ("answer" if n <= 78 else "version_gap" if n <= 80 else "excluded" if n <= 85
            else "clarify" if 91 <= n <= 95 else "no_data")


def review_it(dataset, notes, cases, history):
    require(dataset['as_of'] == CUT.isoformat(), 'Mốc dữ liệu thay đổi')
    require([x["id"] for x in dataset["cases"]] == list(notes) == [f"IT{i:03d}" for i in range(1,101)], "ID IT100")
    review, patches = [], []
    for n, x in enumerate(dataset["cases"], 1):
        key, gold = x["id"], x["expected"]
        label, why = notes[key]
        status = status_for(n)
        code = label if label != "-" and status != "clarify" else None
        missing = [label] if status == "clarify" else []
        require((status, code, missing) == (gold["status"], gold["case_id"], gold["missing"]), key+" nhãn")
        days = re.findall(r"\b(\d{2})/(\d{2})/(\d{4})\b", x["question"])
        when = date.fromisoformat(x["scenario_date"]) if x["scenario_date"] else None
        require([date(int(y), int(m), int(d)) for d,m,y in days] == ([when] if when else []), key+" ngày")
        versions = versions_at(when, code, cases, history)
        refs, penalty = set(), None
        if status == "version_gap":
            require(not versions, key+" có phiên bản")
        elif code:
            require(len(versions) == 1, key+" thiếu hoặc chồng phiên bản")
            refs = refset(versions[0])
            if status == "excluded":
                refs = set(citation_ids(versions[0].reference) + citation_ids(versions[0].amendment or ""))
            if status == "answer":
                penalty = expected_penalty(versions[0])
        elif n in (81,82):
            refs = {"LTTATGT:11:2:a","LTTATGT:11:2:b"}
        require(gold["penalty"] == penalty, key+" chế tài")
        require(sorted(refs) == sorted(gold["citations"]), key+" căn cứ")
        if refs:
            require(refs == set(x['source_basis']), key+" nguồn")
        else:
            require(not gold["citations"],key+" không được gán trích dẫn dự đoán")
        concern, alternative, extra = "keep", "", ""
        if n in (10, 12, 14, 15, 18, 43, 60):
            concern = "clarify_causation"
            extra = "168:6:10:b" if n in (14,15) else "168:7:10:b"
            detail = (" Tôi chỉ bấm còi một lần." if n == 10 else "")
            if n == 60:
                alternative = x["question"].replace(", phạt nhiu", ", ko gây tai nạn, phạt nhiu")
            else:
                opening, ending = x["question"].rsplit(". ", 1)
                alternative = opening + "." + detail + " Việc này không gây tai nạn giao thông. " + ending
        elif n == 65:
            concern = "clarify_date"
            alternative = x["question"].replace("Trên biên bản ngày 17/05/2026, lúc tôi lái ô tô tốc độ vượt quy định là", "Ngày 17/05/2026, tôi lái ô tô vượt tốc độ quy định")
        if alternative:
            patches.append(dict(id=key, issue=concern, original=x["question"], proposed_question=alternative,
                                alternate_branch=extra or None, preserve_existing_label_if_approved=True))
        review.append([key, x["question"],status,code,when, versions[0].starts if versions else "",
                       json.dumps(penalty,ensure_ascii=False) if penalty else "", " | ".join(sorted(refs)),
                       ", ".join(missing), " | ".join(x['source_basis']), concern, why, extra, alternative])
    return review, patches


def review_rw(rows, notes, cases):
    require([x["id"] for x in rows] == list(notes) == [f"RW{i:02d}" for i in range(1,51)], "ID RW50")
    seen = set()
    output, sheet = [], []
    for n, x in enumerate(rows,1):
        key, src = x["id"], x["source"]
        targets, task, note = notes[key]
        codes = targets.split() if targets != "-" else []
        group = "retrieval" if n <= 33 else "boundary" if n <= 43 else "other"
        require(group == x["group"] and sorted(codes) == sorted(x["reference_case_ids"]),key+" mã")
        url = urlsplit(src["url"])
        canonical = (url.hostname, url.path.rstrip("/"))
        require(url.scheme=="https" and url.hostname and url.path and canonical not in seen,key+" URL")
        seen.add(canonical)
        published = date.fromisoformat(src["published_on"])
        earlier = [c for c in codes if published < cases[c].starts]
        if n == 6:
            require(all(cases[c].starts.year > 2022 for c in codes),key+" lịch sử")
        if task in ("bands","multi"):
            require(len(codes)>1,key+" các nhánh")
        cue = "ngoài phạm vi" if task=="other" else "tình huống biên" if task=="boundary" else "truy xuất"
        scope = " | ".join(c + " từ " + cases[c].starts.isoformat() for c in codes)
        output.append(dict(id=key,question=x["question"],source=src,group=group,mode=task,
                           reference_case_ids=codes,source_predates_versions=earlier,
                           review_criterion=note,scope_note=x["review_note"],
                           scenario_date=None,score_exact_penalty=False))
        sheet.append([key,x["question"],cue,task,", ".join(codes),note,x["review_note"],src["url"],published,
                      scope,", ".join(earlier),"Không"])
    return output, sheet


def norm(q):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", q).casefold()))


def main():
    manifest = json.loads(read("review_v1/baseline.json"))
    check_baseline(manifest)
    notes = json.loads(read("review_v1/annotations.json"))
    cases, _, history = read_workbook(WORKBOOK)
    data = load_dataset(ROOT/"data/independent_100.json")
    rw = json.loads(read("data/realworld_50.json"))["cases"]
    rows = data["cases"]+rw
    old = {norm(x["question"]) for name in ("evaluation","challenge","holdout")
           for x in json.loads(read(f"data/{name}.json"))["cases"]}
    queries = {norm(x["question"]) for x in rows}
    require(len(queries)==150 and queries.isdisjoint(old),"Trùng câu sau chuẩn hóa")
    it, changes = review_it(data,notes["IT100"],cases,history)
    rubrics, rw_sheet = review_rw(rw,notes["RW50"],cases)
    codes = {r[3] for r in it if r[3]} | {c for x in rw for c in x["reference_case_ids"]}
    compare_sources(codes,cases)
    online = json.loads(read("review_v1/source_matches.json"))
    require(set(online) == codes, "Thiếu biên bản đối chiếu ngoài")
    excerpts = json.loads(read("results/official_excerpts.json"))
    for code, entry in online.items():
        require(entry["matched"] == entry["segments"] == len(excerpts[code][0].split("\n\n")),
                code + " số đoạn khác biên bản")
    stats = dict(baseline=manifest["commit"], IT100=dict(Counter(x[2] for x in it)),
                 proposed_edits=[r["id"] for r in changes], RW50=dict(Counter(x["group"] for x in rw)),
                 source_before_version=sum(bool(x["source_predates_versions"]) for x in rubrics),
                 current_codes=len(codes), source_segments=sum(v["matched"] for v in online.values()), normalized_distinct=len(queries))
    csv_file("IT100_review.csv",["ID","Câu hỏi","Trạng thái","Mã","Ngày trong nhãn","Phiên bản từ",
             "Chế tài theo nhãn","Căn cứ chấm","Cần hỏi","Căn cứ biên tập","Đề xuất","Nhận xét",
             "Nhánh nếu gây tai nạn","Câu đề nghị thay thế"],it)
    csv_file("RW50_review.csv",["ID","Câu hỏi","Nhóm","Hướng chấm","Mã truy xuất","Tiêu chí chấm",
             "Giới hạn ban đầu","URL nguồn","Ngày đăng","Phiên bản đang có","Mã có phiên bản sau ngày đăng",
             "Chấm chính xác mức phạt"],rw_sheet)
    for name,obj in [("IT100_proposals",changes),("RW50_rubric",rubrics),("summary",stats)]:
        (OUT/(name+".json")).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n", encoding="utf8")
    print(json.dumps(stats,ensure_ascii=False))


if __name__ == "__main__":
    main()
