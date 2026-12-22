"""Chấm lại từ các phiếu AI đã lưu. Chỉ đọc tệp local. Chạy python -B analyze_official_offline.py."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import benchmark as bm
import review_rw50 as rv
import score_realworld as rw

ROOT = Path(__file__).resolve().parent
BASE = ROOT / "results/official_v1"
SRC = BASE / "combined"
OUT = BASE / "analysis"
LOCK = ROOT / "release/official_v1.json"
read = rw.read


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def save_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(list(rows[0]))
        for row in rows:
            w.writerow([rw.cell(x) for x in row.values()])


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf8")


def key(r):
    return r["system"], r["model"], r["case_id"]


def short(s, m):
    return "Rule-based" if s=="rules" else ("LLM-only " if s=="direct" else "Hybrid ")+("Gemini" if m.startswith("google/") else "GPT")


def verify():
    locked = read(LOCK)
    for name, sha in locked["files"].items():
        check(digest(ROOT/name)==sha, name)
    check(read(SRC/"h30_scores.json")["release"]==digest(LOCK), "release")
    for ds in ["h30","rw50"]:
        d = read(SRC/(ds+".json"))
        check(d["configuration"]["release"]==digest(LOCK), ds)
        check(d["primary_sha256"]==digest(BASE/(ds+".json")), ds+" primary")
        check(len(d["records"])==len(set(map(key,d["records"])))==locked["planned_new"][ds], ds)
    return [("rules","")]+[(s,m) for s in ["direct","hybrid"] for m in locked["models"]]


def realworld(groups):
    main = {key(r):r for r in read(BASE/"rw50.json")["records"]}
    merged = {key(r):r for r in read(SRC/"rw50.json")["records"]}
    check(main.keys()==merged.keys(), "keys")
    for k,r in main.items():
        if r["state"]=="completed":
            check(r==merged[k], k)
    output, flat = {}, []
    for s,m in groups:
        name = short(s,m)
        tag = "rules" if s=="rules" else "review_"+s+"_"+m.replace("/","_")
        file = rv.DEFAULT if s=="rules" else SRC/"rw50.json"
        grade_file = rv.GRADES if s=="rules" else OUT/(tag+".csv")
        gold, rows = rv.load_rows(file, s or None, m or None)
        with grade_file.open(encoding="utf-8-sig",newline="") as f:
            grades = list(csv.DictReader(f))
        check(len(grades)==50, tag)
        if all(r["state"]=="completed" for r in rows):
            rv.complete_review(rows, grades)
        else:
            rw.review(rows, grades)
        primary = []
        for g,r in zip(gold,rows):
            k = s,m,r["id"]
            completed = r["state"]=="completed"
            check(all(r["review"].get(x) in {"1","0","na"} for x in rw.CRITERIA) if completed else not r["review"], k)
            primary_ok = s=="rules" or main[k]["state"]=="completed"
            if primary_ok:
                primary.append(r)
            else:
                primary.append(dict(r,state="error",review={},flags=[]))
            stage = "archived" if s=="rules" else "primary" if primary_ok else "supplement" if completed else "error"
            flat.append(dict(system=name,id=r["id"],group=g["group"],stage=stage,status=r["status"],question=g["question"],
                             criterion=g["review_criterion"],response=r["response"],missing=r["missing"],case_ids=r["case_ids"],
                             citations=r["citations"],**{a:r["review"].get(a,"") for a in rw.CRITERIA},
                             note=r["review"].get("note","Lỗi kỹ thuật, không chấm."),url=g["source"]["url"],review_hash=r["review_hash"]))
        stats = rw.export(OUT/tag,gold,rows)
        if s=="rules":
            check(stats["review"]==read(ROOT/"results/validation/RW50_V3/scores.json")["summary"]["review"],"rule review")
        output[name] = dict(primary=rw.summary(primary),combined=stats,review_type="AI technical review",
                            folder=tag,grades=digest(grade_file),source=digest(file))
    check(len(flat)==250, "rw50")
    save_csv(OUT/"rw50_all.csv",flat)
    save_json(OUT/"rw50_summary.json",output)
    return output


def classify(expected, pred, scores):
    a,b = expected["status"],pred["status"]
    if scores["passed"]:
        return "pass"
    if a!=b:
        if a=="answer" and b=="clarify":
            return "over_clarification"
        if a=="answer" and b=="no_data":
            return "missed_answer"
        if b=="answer":
            return "unsafe"
        return a+"_to_"+b
    if not scores["missing_ok"]:
        return "missing_slot"
    if not scores["penalty_ok"]:
        return "penalty_and_citation" if not scores["citation_ok"] else "penalty"
    if not scores["citation_ok"] or not scores["source_urls_ok"]:
        return "citation"
    raise ValueError("unclassified")


def holdout(groups):
    data = bm.load_dataset(ROOT/"data/holdout30/gold.json")
    gold = {x["id"]:x for x in data["cases"]}
    records = read(SRC/"h30_scores.json")["records"]
    raw = read(SRC/"h30.json")["records"]+read(BASE/"h30_rules.json")["records"]
    lookup = {key(r):r["prediction"] for r in raw}
    check(len(records)==len(lookup)==len(raw)==len(gold)*len(groups)==150, "H30 size")
    check(set(map(key,records))==set(lookup)=={(s,m,i) for s,m in groups for i in gold}, "H30 keys")
    full, stats = [], {}
    for s,m in groups:
        name=short(s,m)
        rows=[]
        for r in records:
            if (r["system"],r["model"])!=(s,m):
                continue
            item=gold[r["case_id"]]
            check(lookup[key(r)]==r["prediction"],key(r))
            pred=bm.validate_prediction(r["prediction"])
            y=bm.score(item,pred,data["sources"])
            check(y==r["scores"],key(r))
            exp=item["expected"]
            refs=set(exp["citations"])
            got={a["id"] for a in pred["citations"]}
            absent=sorted(set(exp["missing"])-set(pred["missing"]))
            extra=sorted(set(pred["missing"])-set(exp["missing"]))
            fields=[f for f in set(exp["penalty"] or {})|set(pred["penalty"] or {}) if (exp["penalty"] or {}).get(f)!=(pred["penalty"] or {}).get(f)]
            row=dict(system=name,id=item["id"],error=classify(exp,pred,y),expected=exp["status"],observed=pred["status"],
                     question=item["question"],target=item.get("target_case"),case_ids=pred.get("case_ids"),missing_required=absent,
                     extra_slots=extra,citations_missing=sorted(refs-got),citations_extra=sorted(got-refs),
                     penalty_fields=sorted(fields),gold_penalty=exp["penalty"],predicted_penalty=pred["penalty"],
                     **y,response=pred["answer"],trace=pred.get("trace",[]))
            rows.append(row)
        full.extend(rows)
        counts=Counter(r["error"] for r in rows)
        stats[name]=dict(errors=dict(counts),ids={x:[r["id"] for r in rows if r["error"]==x] for x in counts},
                         confusion=dict(Counter(r["expected"]+"→"+r["observed"] for r in rows)),
                         unsafe=sum(r["unsafe_answer"] for r in rows),
                         extra_on_pass=[r["id"] for r in rows if r["passed"] and r["extra_slots"]],
                         correct={a:sum(r["passed"] for r in rows if r["expected"]==a) for a in ("answer","clarify","no_data")},
                         failures={t:sum(not r[t] for r in rows) for t in ["status_ok","penalty_ok","citation_ok","source_urls_ok","missing_ok","missing_exact"]})
    save_csv(OUT/"h30_all.csv",full)
    save_csv(OUT/"h30_errors.csv",[r for r in full if not r["passed"]])
    save_json(OUT/"h30_summary.json",stats)
    return stats

if __name__=="__main__":
    configs=verify()
    rwstats=realworld(configs)
    hstats=holdout(configs)
    for k,v in rwstats.items():
        print(k,[(j["passed"],j["judged"]) for j in v["combined"]["review"].values()],hstats[k]["errors"],hstats[k]["extra_on_pass"])

