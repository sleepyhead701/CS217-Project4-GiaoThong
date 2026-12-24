"""Offline scoring of structured replies. No network, model or knowledge-engine dependencies."""
from pathlib import Path
from statistics import median
import argparse
import json
import math
import unicodedata

ROOT = Path(__file__).resolve().parent

def text(value):
    return " ".join(unicodedata.normalize("NFC",value).casefold().replace("–","-").split())

def same(key,expected,actual):
    if key in ('missing','citations'):
        if type(actual)!=list or any(type(s)!=str for s in actual):
            return False
        a=[text(s) for s in actual]
        return len(a)==len(set(a)) and set(a)==set(map(text,expected))
    if key=='calculation' and expected is not None:
        return (type(actual)==dict and actual.keys()==expected.keys()
                and all(type(actual[k]) in (float,int) and actual[k]==v for k,v in expected.items()))
    if type(actual)!=type(expected):
        return False
    if type(expected)==list:
        return len(expected)==len(actual) and all(type(v)==int for v in actual) and actual==expected
    if type(expected)==str:
        return text(expected)==text(actual)
    return actual==expected

def differences(expected,actual):
    if type(actual)!=dict:
        return ['format']
    return sorted([k for k,v in expected.items() if k not in actual or not same(k,v,actual[k])]
                  +['extra:'+k for k in actual.keys()-expected.keys()])

def assess(item,turns):
    gold=item['expected']
    if not isinstance(turns,list):
        return ['format']
    errors=[] if len(turns)==len(gold) else ['turn_count']
    for i,want in enumerate(gold):
        got=turns[i] if i<len(turns) else None
        errors.extend(f'{i+1}.{k}' for k in differences(want,got))
    return errors

def score(rows,items):
    ids={x['id'] for x in items}
    by_id={}
    for row in rows:
        if type(row)!=dict or row.get('id') not in ids or row['id'] in by_id:
            raise ValueError('Unknown or duplicate ID')
        if row.keys()-{'id','turns','error','latency_s','cost_usd'}:
            raise ValueError('Unexpected record field')
        for k in ('cost_usd','latency_s'):
            v=row.get(k)
            if v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0):
                raise ValueError(k)
        by_id[row['id']]=row
    details=[]
    groups={}
    metrics={k:[0,0] for k in ('sanction','citations','followup','premature','calculation')}
    for item in items:
        row=by_id.get(item['id'],{})
        turns=row.get('turns',[])
        technical=not row or bool(row.get('error')) or not isinstance(turns,list) or not turns
        problems=['technical'] if technical else assess(item,turns)
        passed=not problems
        group=groups.setdefault(item['category'],[0,0])
        group[0]+=int(passed)
        group[1]+=1
        details.append(dict(id=item['id'],passed=passed,errors=problems))
        gold=item['expected']
        def record(name,ok):
            metrics[name][0]+=int(ok)
            metrics[name][1]+=1
        if len(gold)>1:
            record('followup',passed)
        if gold[0]['status']!='answer':
            first=turns[0] if isinstance(turns,list) and turns and type(turns[0])==dict else {}
            record('premature',first.get('status')=='answer' or any(first.get(k) is not None for k in
                   ('fine','points','primary','additional','remedy')))
        if gold[-1]['status']=='answer':
            last={} if technical or len(turns)!=len(gold) or type(turns[-1])!=dict else turns[-1]
            def match(*keys):
                return all(k in last and same(k,gold[-1][k],last[k]) for k in keys)
            record('sanction',match('status','action','primary','fine','points','additional','remedy'))
            record('citations',match('citations'))
            if gold[-1]['calculation']:
                record('calculation',match('calculation'))
    passed=sum(d['passed'] for d in details)
    cost=[r['cost_usd'] for r in rows if r.get('cost_usd') is not None]
    times=[r['latency_s'] for r in rows if r.get('latency_s') is not None]
    return dict(total=len(items),passed=passed,strict_accuracy=passed/len(items),
                technical_errors=sum('technical' in d['errors'] for d in details),groups=groups,
                metrics=metrics,median_s=median(times) if times else None,timed=len(times),
                total_usd=sum(cost) if len(cost)==len(items) else None,details=details)

def unique(pairs):
    obj=dict(pairs)
    if len(pairs)!=len(obj):
        raise ValueError('Duplicate JSON field')
    return obj

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('predictions',type=Path)
    p.add_argument('--config',required=True,choices=json.loads((ROOT/'config.json').read_text('utf8'))['configs'])
    args=p.parse_args()
    rows=[json.loads(line,object_pairs_hook=unique) for line in args.predictions.read_text('utf-8-sig').splitlines()]
    gold=json.loads((ROOT/'dataset/gold.json').read_text('utf8'))
    if len(gold)!=300 or len({g['id'] for g in gold})!=300:
        raise ValueError('Invalid gold')
    print(json.dumps(dict(config=args.config,**score(rows,gold)),ensure_ascii=False,indent=2))
