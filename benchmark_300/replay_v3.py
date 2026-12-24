"""Offline replay only. No network and no access to grading labels during conversion."""
import argparse,sqlite3,json,hashlib
from pathlib import Path
from collections import Counter
from contract import HERE,CONFIG,convert,repair,validate_analysis,parse,engine_turn,blank,extract,SNAPSHOT
from official_paths import OUT, RELEASE
from verify_rc2_source import check_source
from traffic_engine_v3 import EvidenceEngine, reviewed_analysis, same_day
from journal import followup
from evaluate import score
from pipeline import scripts
from report_official import predictions,read

def dev(i):
    return int(hashlib.sha256(i.encode()).hexdigest(),16)%3!=0

def predict(engine,method,query,raw):
    analysis=None
    if method!='rules':
        data=repair(parse(raw),query)
        analysis=validate_analysis(data,query,engine,CONFIG['configs'][method])
    local=extract(query)
    day=local['event_date'] or same_day(query,local)
    if day and day>SNAPSHOT:return blank('version_gap')
    fields={}
    if not day and not (analysis and analysis.facts.get('event_date')) and not local['report_date']:
        fields['event_date']=SNAPSHOT
    if day and not local['event_date']:fields['event_date']=day
    a=reviewed_analysis(engine,analysis,fields) if analysis else engine.answer(query,fields)
    return engine_turn(query,a,analysis)

def trial(engine,method,jobs,raw,original):
    results=[]
    for item in jobs:
        i=item['id']
        if method in ('gpt','gemini'):
            results.append(original[i])
            continue
        row=dict(id=i,turns=[])
        q=item['question']
        for n in (1,2):
            packet=raw.get(f'{method}/{i}/{n}')
            if method!='rules' and not packet:
                row['error']='original_invalid' if original[i].get('error') else 'no_cached_turn'
                break
            t=predict(engine,method,q,packet)
            row['turns'].append(t)
            if n==1 and t['status']=='clarify' and item['follow_up']:
                q=followup(q,item['follow_up'])
            else:break
        results.append(row)
    return results

def main(output=None):
    all_rows = output is not None
    if not (OUT/'calls.sqlite').is_file():
        raise SystemExit('Private cache is not available. Use verify_v3.py to score the published predictions.')
    if check_source(strict_env=True)!=RELEASE:raise ValueError('RC2 drift')
    db=sqlite3.connect((OUT/'calls.sqlite').as_uri()+'?mode=ro',uri=True)
    raw={job:s for job,s in db.execute("SELECT job,raw FROM calls WHERE state='done'")}
    db.close()
    jobs=[r for r in scripts() if all_rows or dev(r['id'])]
    engine=EvidenceEngine(benchmark_defaults=True)
    if all_rows:
        output.mkdir(parents=True, exist_ok=False)
    totals={}
    for method in ['rules','hybrid_gemini','hybrid_gpt','gemini','gpt']:
        previous={r['id']:r for r in predictions(HERE/'results_rc2'/(method+'.jsonl'))}
        revised=trial(engine,method,jobs,raw,previous)
        keys={r['id'] for r in jobs}
        gold=[x for x in read(HERE/'dataset/gold.json') if x['id'] in keys]
        old=score([previous[j['id']] for j in jobs],gold)
        new=score(revised,gold)
        gains,losses,changed=[],[],[]
        by_id={r['id']:r for r in revised}
        for a,b in zip(old['details'],new['details']):
            i=a['id']
            if a['passed']!=b['passed']:
                (gains if b['passed'] else losses).append(i)
            if previous[i]['turns']!=by_id[i]['turns']:
                changed.append(i)
        err=Counter(r['error'] for r in revised if r.get('error'))
        print(method,len(keys),old['passed'],new['passed'],'changed',len(changed),'gained',len(gains),'lost',len(losses),err,flush=True)
        if not all_rows:
            print('Dev regressions',losses)
            print('Dev changes still wrong',[i for i in changed if i not in gains+losses][:16])
        else:
            (output/(method+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in revised),'utf8',newline='\n')
            excluded=[g for g in gold if not dev(g['id'])]
            report=dict(before=old['passed'],after=new['passed'],gains=gains,losses=losses,changed=changed,
                        errors=err,groups=new['groups'],metrics=new['metrics'],
                        reserved_subset=[sum(t['passed'] for t in d['details'] if not dev(t['id'])) for d in (old,new)]+[len(excluded)])
            totals[method]=report
    if all_rows:
        (output/'summary.json').write_text(json.dumps(totals,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        help="Replay all 300 cases to a NEW folder. Without it, check development cases only.")
    main(parser.parse_args().output)
