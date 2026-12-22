"""Local dispatch only. Use frozen CS217 official datasets, adapter, guard and scoring."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import truststore
truststore.inject_into_ssl()
import official_benchmark as ob
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from collections import Counter
import time,sys
from pathlib import Path
import json

def run(ds,workers,api):
    release=ob.verify_release()
    q=ob.questions(ds)
    public=ob.read(ob.ROOT/"release/sources.json")
    path=ob.OUT/(ds+".json")
    d=ob.setup(ds,release,path)
    rows=d["records"]
    def save():
        ob.bm.save_result(path,d)
    def report():
        print(ob.stamp(),ds,dict(Counter(x['state'] for x in rows)),sum(len(x['attempts']) for x in rows),flush=True)
    engine=ob.bm.Engine()
    engine.semantic_search("ô tô")
    access=None
    calls=sum(len(x['attempts']) for x in rows)
    active={}
    stop=None
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for phase in range(ob.MAX_TRIES):
            waiting=[x for x in rows if x["state"]=="not_run" and len(x["attempts"])<ob.MAX_TRIES]
            if not waiting:break
            report()
            while waiting or active:
                if waiting and len(active)<workers and not stop:
                    try:
                        bal=ob.safe_quota(api)
                        ob.check_room(bal,len(active)+1,calls-len(active))
                        if not access or access[2]<time.time()+180:
                            access=ob.proxy.auth(api)
                        r=waiting.pop(0)
                        hint=ob.feedback(r)
                        r["state"]="pending"
                        r["attempts"].append(dict(started=ob.stamp(),daily_before=bal["DAILY"]["used"],monthly_before=bal["MONTHLY"]["used"]))
                        save()
                        calls+=1
                        f=pool.submit(ob.proxy.attempt,engine,{"sources":public},{"question":q[r["case_id"]]},r["system"],r["model"],access,hint,"schema")
                        active[f]=r
                    except Exception as exc:
                        stop=type(exc).__name__+" quota or authorization check"
                if not active:break
                ready,_=wait(active,timeout=None if stop or not waiting or len(active)>=workers else 0,return_when=FIRST_COMPLETED)
                for f in ready:
                    r=active.pop(f)
                    info,pred=f.result()
                    r["attempts"][-1].update(info)
                    r["seconds"]=sum(a.get("seconds",0) for a in r["attempts"])
                    if pred is not None:
                        ob.bm.validate_prediction(pred)
                        ob.require(isinstance(pred.get("answer"),str) and pred["answer"].strip(),"Empty response")
                        r.update(state="completed",prediction=pred)
                    else:
                        r["state"]="error" if len(r["attempts"])>=ob.MAX_TRIES else "not_run"
                        if info.get("http")!=200: stop="Transport "+str(info.get("http"))
                    save()
                if stop and not active:break
            report()
            if stop: raise RuntimeError(stop)
    if not all(r['state']=='completed' for r in rows):raise RuntimeError("Check failed records")

def main():
    from kaggle import api
    with ob.exclusive(ob.OUT/"official.json"):
        for ds in sys.argv[1:]:
            ob.require(ds in ob.BLIND,"unknown")
            run(ds,8,api)
            print("Remaining",ob.safe_quota(api)["DAILY"]["remaining"],flush=True)

if __name__=="__main__":main()

