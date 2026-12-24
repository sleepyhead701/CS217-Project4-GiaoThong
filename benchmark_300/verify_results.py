"""Recompute official scores using only the five saved predictions and the frozen key."""
from evaluate import score, unique
from pathlib import Path
import json, hashlib, csv
ROOT=Path(__file__).resolve().parent
R=ROOT/'results_rc2'
def load(file):
    return json.loads(file.read_text('utf8'),object_pairs_hook=unique)
def check(ok,label):
    if not ok:raise ValueError(label)
if __name__=='__main__':
    totals=load(R/'summary.json')
    items=load(ROOT/'dataset/gold.json')
    check(len(items)==300 and len({i['id'] for i in items})==300,'Gold')
    check(set(totals['configs'])==set(load(ROOT/'config.json')['configs']),'Configuration set')
    check(sum(s['calls'] for s in totals['configs'].values())==totals['calls']<=1650,'Request count')
    check(max(totals['observed_change_usd'].values())==totals['quota_usd']<=10,'Quota')
    with (R/'comparison.csv').open(encoding='utf-8-sig',newline='') as fp:
        table=list(csv.reader(fp))
    check(len(table)==301 and table[0][4:]==[s['name'] for s in totals['configs'].values()],'Table')
    for c,(key,summary) in enumerate(totals['configs'].items(),4):
        f=R/(key+'.jsonl')
        check(hashlib.sha256(f.read_bytes()).hexdigest()==summary['sha256'],key+' file digest')
        pred=[json.loads(line,object_pairs_hook=unique) for line in f.read_text('utf8').splitlines()]
        check(len(pred)==300 and {t['id'] for t in pred}=={t['id'] for t in items},key+' IDs')
        recalculated=score(pred,items)
        full=load(R/(key+'_scores.json'))
        check(all(full[k]==v for k,v in recalculated.items()),key+' recalculated')
        check({k:v for k,v in full.items() if k!='details'}==summary,key+' summary')
        for row,d in zip(table[1:],full['details']):
            check(row[0]==d['id'] and row[c]==('Đạt' if d['passed'] else ', '.join(d['errors'])),key+' CSV')
        print(key,summary['passed'],summary['technical_errors'])
    print('Verified 1500 predictions and all scores. No network required.')
