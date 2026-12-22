"""Score archived RealWorld-50 predictions offline. No model client is used."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "data/realworld_50.json"
RUBRIC = ROOT / "review_v1/RW50_rubric.json"
BASE = ROOT / "results/realworld_50.json"
OUT = ROOT / "results/RW50_rules"
CRITERIA = ("intent", "handling", "grounding")
VALID = {"answer", "clarify", "excluded", "no_data", "version_gap"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def fingerprint(obj):
    return sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def labels():
    gold = read(GOLD)["cases"]
    rubrics = read(RUBRIC)
    ids = [f"RW{n:02d}" for n in range(1,51)]
    require([r["id"] for r in gold] == [r["id"] for r in rubrics] == ids, "Sai ID hoặc thiếu câu")
    for g,r in zip(gold,rubrics):
        require(all(g[k]==r[k] for k in ("question","group","source")) and
                sorted(g["reference_case_ids"])==sorted(r["reference_case_ids"]) and
                bool(r["reference_case_ids"]) == (r["group"]=="retrieval") and
                r["score_exact_penalty"] is False, "Sai rubric " + r["id"])
    require(Counter(x["group"] for x in rubrics)==dict(retrieval=33,boundary=10,other=7),"Sai nhóm")
    return rubrics


def predictions(path, system=None, model=None):
    if path.suffix.lower()==".jsonl":
        return [json.loads(line) for line in path.read_text("utf-8-sig").splitlines() if line.strip()]
    document = read(path)
    if isinstance(document, list):
        return document
    if "records" not in document:
        return document["results"]
    selected = [r for r in document["records"] if (system is None or system==r["system"])
                and (model is None or model==r["model"])]
    require(len({(r["system"],r["model"]) for r in selected})==1, "Chọn đúng một --system và --model")
    rows = []
    for rec in selected:
        p = dict(rec.get("prediction") or {})
        p.update(id=rec["case_id"], state=rec["state"])
        rows.append(p)
    return rows


def strings(items):
    return isinstance(items,list) and all(isinstance(s,str) and s.strip() for s in items)


def evaluate(gold, predictions):
    indexed = {}
    allowed = {x["id"] for x in gold}
    for p in predictions:
        key = p["id"]
        require(key in allowed and key not in indexed, "ID trùng hoặc ngoài tập " + str(key))
        indexed[key] = p
    result = []
    for g in gold:
        key = g["id"]
        p = indexed.get(key, {"state":"not_run"})
        state = p.get("state","completed")
        require(state in {"completed","error","not_run"}, key+" sai trạng thái xử lý")
        require(p.get("question",g["question"])==g["question"],key+" khác nội dung câu hỏi")
        refs = set(g["reference_case_ids"])
        r = dict(id=key, group=g["group"], mode=g["mode"], state=state, status=None,
                 hit=None, recall=None, full=None, candidate_count=None, flags=[],
                 response="",missing=[],case_ids=[],matched=[],candidate_ids=None,
                 citations=None,penalty=None,review={})
        if state=="completed":
            answer = p.get("response",p.get("answer",""))
            status = p.get("status")
            require(status in VALID and isinstance(answer,str) and answer.strip(),key+" thiếu phản hồi hợp lệ")
            missing, codes = p.get("missing",[]),p.get("case_ids",[])
            require(strings(missing) and strings(codes),key+" sai dữ kiện hoặc mã")
            cites, penalty = p.get("citations"),p.get("penalty")
            require(cites is None or isinstance(cites,list),key+" sai trích dẫn")
            r.update(status=status,response=answer,missing=missing,case_ids=codes,citations=cites,penalty=penalty)
            # Absence of retrieval logs is different from retrieval returning zero candidates.
            raw = p.get("candidate_ids")
            if raw is not None:
                require(strings(raw),key+" sai candidate_ids")
                found = set(raw)
                r.update(candidate_ids=sorted(found),candidate_count=len(found))
                if refs:
                    hits = refs & found
                    r.update(hit=bool(hits),recall=len(hits)/len(refs),full=refs <= found,matched=sorted(hits))
            if status=="answer" or penalty is not None:
                r["flags"].append("check_date_and_basis")
                if not cites:
                    r["flags"].append("no_structured_citation")
            if status!="answer" and penalty is not None:
                r["flags"].append("inconsistent_penalty")
            if status=="clarify" and not missing:
                r["flags"].append("no_structured_slot")
            if g["group"]=="other" and status!="no_data":
                r["flags"].append("check_scope")
            if g["mode"]=="version_gap" and status!="version_gap":
                r["flags"].append("check_version")
        r["review_hash"] = fingerprint([g,r])
        result.append(r)
    return result


def review(rows, csv_rows):
    graded = set()
    lookup = {r["id"]:r for r in rows}
    for item in csv_rows:
        key=item["id"]
        require(key in lookup and key not in graded, "Phiếu sai ID hoặc trùng "+str(key))
        r=lookup[key]
        require(item["review_hash"]==r["review_hash"],key+" phiếu khác phản hồi hoặc rubric")
        grades = {k:item[k].strip().lower() for k in CRITERIA}
        require(all(v in {"","1","0","na"} for v in grades.values()),key+" chỉ nhập 1, 0, NA hoặc trống")
        if any(grades.values()):
            require(r["state"]=="completed" and item["note"].strip(),key+" cần phản hồi và lý do chấm")
            r["review"] = dict(grades,note=item["note"].strip())
        graded.add(key)


def summary(rows):
    good = [r for r in rows if r["state"]=="completed"]
    measured = [r for r in good if r["hit"] is not None]
    def avg(field):
        return mean(float(r[field]) for r in measured) if measured else None
    grades = {}
    for k in CRITERIA:
        c=Counter(r["review"].get(k,"") for r in good)
        n=c["1"]+c["0"]
        grades[k]=dict(passed=c["1"],judged=n,na=c["na"],pending=c[""],rate=c["1"]/n if n else None)
    return dict(total=len(rows),states=dict(Counter(r["state"] for r in rows)),
                statuses=dict(Counter(r["status"] for r in good)),
                retrieval=dict(eligible=sum(r["group"]=="retrieval" for r in rows),
                               logged=len(measured),hits=sum(r["hit"] for r in measured),
                               hit_rate=avg("hit"),macro_recall=avg("recall"),
                               full=sum(r["full"] for r in measured),mean_candidates=avg("candidate_count")),
                flags=dict(Counter(flag for r in rows for flag in r["flags"])),review=grades)


def cell(value):
    if isinstance(value,(list,dict)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
        return "'"+value
    return value


def export(folder, gold, rows):
    folder.mkdir(parents=True,exist_ok=True)
    groups = ["retrieval","boundary","other"]
    stats = summary(rows)
    report = dict(input_rubric_sha256=sha256(RUBRIC.read_bytes()).hexdigest(),summary=stats,
                  groups={g:summary([r for r in rows if r["group"]==g]) for g in groups},results=rows)
    (folder/"scores.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    columns = ["id","group","mode","question","response","state","status","missing","case_ids",
               "candidate_ids","reference_case_ids","matched","hit","full","recall","citations","penalty",
               "flags","review_criterion","scope_note","url",*CRITERIA,"note","review_hash"]
    with (folder/"review.csv").open("w",encoding="utf-8-sig",newline="") as file:
        w=csv.writer(file)
        w.writerow(columns)
        for r,g in zip(rows,gold):
            combined={**g,**r,**r["review"],"url":g["source"]["url"]}
            w.writerow([cell(combined.get(k)) for k in columns])
    t=stats["retrieval"]
    lines=["# RealWorld-50 · Kết quả đối chiếu", "",
           "[Bảng từng câu](review.csv) · [Số liệu và phản hồi](scores.json)", "",
           "| Nhóm | Đã có phản hồi | Phân bố trạng thái |","|---|---:|---|"]
    for group,rec in report["groups"].items():
        counts=", ".join(f"{k} ({n})" for k,n in sorted(rec["statuses"].items()))
        lines.append(f"| {group} | {rec['states'].get('completed',0)}/{rec['total']} | {counts or '—'} |")
    lines += ["","## Truy xuất trước suy luận","",f"Có nhật ký ứng viên cho {t['logged']}/{t['eligible']} câu có nhãn."]
    if t["logged"]:
        lines += ["",f"Hit Rate {t['hits']}/{t['logged']} ({t['hit_rate']:.1%}). "
                  f"Đủ toàn bộ mã tham chiếu ở {t['full']}/{t['logged']} câu. "
                  f"Macro Recall {t['macro_recall']:.1%}. Số ứng viên trung bình {t['mean_candidates']:.2f}."]
    lines += ["","Không gán điểm 0 nếu thiếu nhật ký truy xuất. Các mã ở nhóm bands biểu thị những nhánh thay thế nhau.",
              "","## Đánh giá theo rubric","",
              "| Tiêu chí | Đạt / đã chấm | Chưa đủ bằng chứng | Chưa chấm |",
              "|---|---:|---:|---:|"]
    for k,v in grades_display(stats):
        lines.append(f"| {k} | {v['passed']}/{v['judged']} | {v['na']} | {v['pending']} |")
    lines += ["","Chỉ tính mẫu số cho đánh giá 0 hoặc 1 trên phản hồi đã hoàn tất. "
              "Cờ trong CSV là dấu hiệu cần xem xét. Không suy ra Accuracy pháp lý hoặc Pass Rate IT100 từ bảng này.",""]
    (folder/"report.md").write_text("\n".join(lines),encoding="utf8")
    return stats


def grades_display(stats):
    for key,label in zip(CRITERIA,["Ý hỏi và vai trò","Dữ kiện và ngoại lệ","Căn cứ cho kết luận"]):
        yield label,stats["review"][key]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=BASE)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--grades",type=Path)
    parser.add_argument("--system")
    parser.add_argument("--model")
    args=parser.parse_args()
    default = args.input.resolve()==BASE.resolve()
    if not default and (not args.out or args.out.resolve()==OUT.resolve()):
        parser.error("Dùng --out riêng cho mỗi cấu hình")
    folder=args.out or OUT
    grades=args.grades
    if default and not grades and not args.out:
        grades=ROOT/"review_v1/RW50_rules_grades.csv"
    if grades and grades.resolve()==(folder/"review.csv").resolve():
        parser.error("Dùng --out khác để bảo toàn phiếu chấm")
    gold=labels()
    rows=evaluate(gold,predictions(args.input,args.system,args.model))
    if grades:
        with grades.open(encoding="utf-8-sig",newline="") as f:
            review(rows,csv.DictReader(f))
    print(json.dumps(export(folder,gold,rows),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
