"""Supplement for invalid outputs only. Preserve original checkpoints and four-try counts."""
from pathlib import Path
import json,sys
import truststore
truststore.inject_into_ssl()
import official_benchmark as ob

PRIMARY=ob.OUT
SUP=PRIMARY/"supplement"

def collect(ds):
    config=ob.verify_release()
    source=PRIMARY/(ds+".json")
    d=ob.setup(ds,config,source)
    path=SUP/source.name
    ob.require(all(r["state"] in ("error","completed") for r in d["records"]),"Batch not closed")
    if path.exists():
        extra=ob.read(path)
        ob.require(extra["primary"]==ob.digest(source),"Primary changed")
    else:
        extra={"primary":ob.digest(source),"configuration":d["configuration"],"records":[]}
    def save():
        ob.bm.save_result(path,extra)
    waiting=[r for r in d["records"] if r["state"]=="error"]
    if waiting:
        from kaggle import api
        engine=ob.bm.Engine()
        q=ob.questions(ds)
        for r in waiting:
            ob.require(len(r["attempts"])==4 and not r.get("prediction") and all(a.get("error") for a in r["attempts"]),"Ineligible")
            key={k:r[k] for k in ["case_id","system","model"]}
            rec=next((x for x in extra["records"] if all(x[k]==v for k,v in key.items())),None)
            if rec is None:
                rec=dict(**key,state="error",attempts=[])
                extra["records"].append(rec)
            while rec["state"]!="completed" and len(rec["attempts"])<4:
                bal=ob.safe_quota(api)
                ob.check_room(bal,1,sum(len(z["attempts"]) for z in d["records"]+extra["records"]))
                access=ob.proxy.auth(api)
                hint=ob.feedback({"attempts":r["attempts"]+rec["attempts"]})
                meta=dict(started=ob.stamp(),daily_before=bal["DAILY"]["used"],monthly_before=bal["MONTHLY"]["used"])
                rec["attempts"].append(meta)
                save()
                info,pred=ob.proxy.attempt(engine,{"sources":ob.read(ob.ROOT/"release/sources.json")},{"question":q[r["case_id"]]},r["system"],r["model"],access,hint,"schema")
                meta.update(info)
                if pred is not None:
                    ob.bm.validate_prediction(pred)
                    rec.update(prediction=pred,state="completed")
                save()
                if pred is None and info.get("http")!=200:raise RuntimeError("Transport failure")
            print(ds,r["case_id"],r["system"],r["model"],rec["state"],len(rec["attempts"]),flush=True)
            if rec["state"]=="completed":
                r["attempts"].extend(rec["attempts"])
                r.update(state="completed",prediction=rec["prediction"],supplemental=True,seconds=sum(a.get("seconds",0) for a in r["attempts"]))
    ob.require(all(r["state"]=="completed" for r in d["records"]),"Unresolved failures")
    d["primary_sha256"]=extra["primary"]
    d["supplemental_count"]=len(waiting)
    target=PRIMARY/"combined"
    ob.bm.save_result(target/source.name,d)
    if ds=="h30":ob.bm.save_result(target/"h30_rules.json",ob.read(PRIMARY/"h30_rules.json"))
    ob.OUT=target
    try:
        if ds!="rw50" or not list(target.glob("review_*")):ob.score_completed(ds)
    finally:
        ob.OUT=PRIMARY
    print(ds,"validated",len(d["records"]))

if __name__=="__main__":
    with ob.exclusive(PRIMARY/"official.json"):
        for dataset in sys.argv[1:]:
            ob.require(dataset in ob.BLIND,"Unknown dataset")
            collect(dataset)

