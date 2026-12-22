from pathlib import Path
import csv, json
from collections import Counter

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf8'))

cases = read('data/independent_100_v1_1.json')['cases']
gold = {x['id']: x for x in cases}
records = read('results/kaggle_it100_v11.json')['records']
assert len(gold) == len(cases) == 100 and len(records) == 400
assert len({(x['case_id'], x['model'], x['system']) for x in records}) == 400
rows = []
for x in records:
    case = gold[x['case_id']]
    g, p, s = case['expected'], x['prediction'], x['scores']
    a, b = g['penalty'], p['penalty']
    wanted = set(g['citations'])
    actual = {t['id'] for t in p['citations']}
    missing = set(g['missing']) - set(p['missing'])
    checks = dict(status=g['status']==p['status'], penalty=a==b, citation=wanted==actual,
                  source_urls=s['source_urls_ok'], missing=not missing)
    assert x['state']=='completed' and all(s[k+'_ok']==v for k,v in checks.items())
    assert all(checks.values()) == s['passed']
    def prefix(refs,n):
        return {':'.join(t.split(':')[:n]) for t in refs}
    depth = next((n for n in range(4,-1,-1) if n==0 or prefix(wanted,n)==prefix(actual,n)),0)
    fields = [k for k in a if a[k]!=b[k]] if a and b else []
    row = dict(id=case['id'], model=x['model'], system=x['system'], category=case['category'],
        expected=g['status'], predicted=p['status'], passed=s['passed'], unsafe=s['unsafe_answer'],
        first_failure=next((k for k,v in checks.items() if not v),'pass'),
        all_failures='|'.join(k for k,v in checks.items() if not v),
        penalty_fields='|'.join(fields) if a and b else ('absent' if a else 'unexpected' if b else ''),
        fine_range_ok=(bool(b) and not {'kind','minimum','maximum'}.intersection(fields)) if a and a['kind']=='fine' else '',
        citation_depth=depth if wanted else '', missing_refs='|'.join(sorted(wanted-actual)),
        extra_refs='|'.join(sorted(actual-wanted)), missing_keys='|'.join(sorted(missing)),
        predicted_missing=json.dumps(p['missing'],ensure_ascii=False),adapter=x['attempts'][-1]['adapter'][:12],
        question=case['question'],answer=p['answer'])
    rows.append(row)
for key in sorted({(z['model'],z['system']) for z in rows}):
    group = [z for z in rows if (z['model'],z['system'])==key]
    assert len(group)==100
    ans = [z for z in group if z['expected']=='answer']
    print(key[0][:3],key[1],Counter(z['first_failure'] for z in group),sum(z['fine_range_ok']==True for z in ans),
          Counter(z['citation_depth'] for z in ans),sum(z['passed'] for z in ans))
    if key[1]=='direct':
        print('without citation match',sum(set(z['all_failures'].split('|')) <= {'','citation'} for z in group),
              'con_khi',sum('con_khi' in z['predicted_missing'] for z in ans))
with (ROOT/'results/kaggle_it100_v11_errors.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

