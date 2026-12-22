"""Kaggle IT100 v1.1. Default is status only; --live uses Kaggle quota only."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from datetime import datetime, timezone
import json
from pathlib import Path
from time import sleep,time

import benchmark as bm
from engine import Engine
from gemini_queue import exclusive
from kaggle_it_adapter import MODELS,auth,quota,attempt
from run_it100_v11 import verify, NEW, ROOT, digest

OUT=ROOT/"results/kaggle_it100_v11.json"
CAP=8.0
RESERVE=0.05
MAX_ATTEMPTS=9


def stamp():
    return datetime.now(timezone.utc).isoformat()


def safe_quota(api):
    for n in range(4):
        try:
            return quota(api)
        except Exception:
            if n==3:
                raise RuntimeError("Quota unavailable, stopped") from None
            sleep(2**n)


def check_room(balance, count, calls):
    day,month=balance["DAILY"],balance["MONTHLY"]
    need=count*RESERVE
    if count<1 or day["used"]+need>CAP or day["remaining"]<2+need or month["remaining"]<2+need or calls+count>600:
        raise RuntimeError("Quota guard")


def setup(data):
    config=bm.run_config(NEW,data["cases"],MODELS)
    config.update(provider="Kaggle Model Proxy",protocol="v1",max_daily_used=CAP)
    order=[(x["id"],s,m) for x in data["cases"] for s in ("direct","hybrid") for m in MODELS]
    if OUT.exists():
        d=json.loads(OUT.read_text("utf8"))
        if config!=d["configuration"] or order!=[(r["case_id"],r["system"],r["model"]) for r in d["records"]]:
            raise RuntimeError("Invalid dataset, model list or checkpoint")
        for r in d["records"]:
            if r["state"]=="pending":
                r["state"]="not_run"
                r["attempts"][-1]["error"]="Interrupted"
        return d
    cats={x["id"]:x["category"] for x in data["cases"]}
    records=[dict(case_id=i,category=cats[i],system=s,model=m,state="not_run",attempts=[]) for i,s,m in order]
    return dict(configuration=config,created_at_utc=stamp(),records=records,as_of=data["as_of"],quota_log=[])


def save(d):
    d["updated_at_utc"]=stamp()
    for n in range(9):
        try:
            bm.save_result(OUT,d)
            return
        except PermissionError:
            if n==8:
                raise
            sleep(.12*(n+1))


def status(d):
    stats=Counter(r["state"] for r in d["records"])
    errors=Counter(a.get("reason",a.get("error")) for r in d["records"] for a in r["attempts"] if "error" in a)
    print(stamp(),dict(stats),"attempts",sum(len(r["attempts"]) for r in d["records"]),
          "daily_used",d.get("balance",{}).get("DAILY",{}).get("used"),"errors",errors.most_common(4),flush=True)


def feedback(r):
    for a in reversed(r["attempts"]):
        if a.get("http")==200 and a.get("error"):
            return a.get("reason","Kiểm tra cú pháp JSON và loại dữ liệu.")
    return ""


def run(data,d,limit,workers):
    from kaggle import api
    byid={x["id"]:x for x in data["cases"]}
    engine=Engine()
    access=None
    sent=0
    waiting=[r for r in d["records"] if r["state"]=="not_run" and len(r["attempts"])<MAX_ATTEMPTS]
    waiting.sort(key=lambda r:len(r["attempts"]))
    active={}
    refresh=0
    failures=0
    pause_until=0
    calls=sum(len(r["attempts"]) for r in d["records"])
    version=digest(ROOT/"kaggle_it_adapter.py")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        while (waiting and sent<limit) or active:
            if waiting and sent<limit and len(active)<workers and time()>=pause_until:
                if not access or access[2] < time()+180:
                    access=auth(api)
                if refresh<=0:
                    bal=safe_quota(api)
                    d.setdefault("initial_balance",bal)
                    d["balance"]=bal
                    d["quota_log"].append({"at":stamp(),"daily_used":bal["DAILY"]["used"],"monthly_used":bal["MONTHLY"]["used"]})
                    refresh=min(16,limit-sent,len(waiting),600-calls)
                    check_room(bal,refresh+len(active),calls-len(active))
                    d["summary"]=bm.summarize(data["cases"],d["records"])
                    save(d)
                    status(d)
                size=min(workers-len(active),len(waiting),refresh,limit-sent)
                jobs=[]
                for i in range(size):
                    r=waiting.pop(0)
                    style=d.get("style",{}).get(r["model"]+"/"+r["system"],"schema")
                    jobs.append((r,feedback(r),style))
                    r["state"]="pending"
                    r["attempts"].append({"started":stamp(),"adapter":version})
                save(d)
                for r,fb,style in jobs:
                    future=pool.submit(attempt,engine,data,byid[r["case_id"]],r["system"],r["model"],access,fb,style)
                    active[future]=r
                refresh-=size
                sent+=size
                calls+=size
            if not active:
                if time()<pause_until and sent<limit:
                    sleep(min(35,pause_until-time()))
                    continue
                return
            done,_=wait(list(active),return_when=FIRST_COMPLETED)
            for f in done:
                r=active.pop(f)
                meta,pred=f.result()
                r["attempts"][-1].update(meta)
                r["seconds"]=round(sum(x.get("seconds",0) for x in r["attempts"]),3)
                if pred is not None:
                    r.update(state="completed",prediction=pred,scores=bm.score(byid[r["case_id"]],pred,data["sources"]))
                    r.pop("error",None)
                    failures=0
                else:
                    failures+=1
                    r["state"]="not_run" if len(r["attempts"])<MAX_ATTEMPTS else "error"
                    r["error"]=meta.get("reason",meta["error"])
                    code=meta.get("http")
                    print(r["case_id"],r["model"],r["system"],code,r["error"],meta.get("invalid",""),flush=True)
                    if code in (400,422) and meta["style"]=="schema" and "max_completion_tokens" not in meta.get("invalid",[]):
                        d.setdefault("style",{})[r["model"]+"/"+r["system"]]="json"
                    elif code==401:
                        access=None
                    elif code==429:
                        pause_until=time()+35
                    elif code not in (None,200,408,500,502,503,504):
                        limit=sent
                    if failures>=max(12,workers*2):
                        limit=sent
                    if r["state"]=="not_run":
                        waiting.append(r)
                save(d)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--retry-errors",action="store_true")
    p.add_argument("--live",action="store_true")
    p.add_argument("--limit",type=int,default=600)
    p.add_argument("--workers",type=int,choices=range(1,13),default=8)
    args=p.parse_args()
    data=verify()
    if not args.live:
        status(json.loads(OUT.read_text("utf8")) if OUT.exists() else setup(data))
        return
    import truststore
    truststore.inject_into_ssl()
    with exclusive(OUT):
        d=setup(data)
        if args.retry_errors:
            for r in d["records"]:
                if r["state"]=="error" and len(r["attempts"])<MAX_ATTEMPTS:
                    r["state"]="not_run"
        try:
            run(data,d,args.limit,args.workers)
        finally:
            from kaggle import api
            d["summary"]=bm.summarize(data["cases"],d["records"])
            save(d)
            d["balance"]=safe_quota(api)
            save(d)
            status(d)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        import traceback
        print(type(exc).__name__,[(Path(x.filename).name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)][-6:])
        raise SystemExit(1)
