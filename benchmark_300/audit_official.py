from official_paths import *
from pipeline import scripts
from journal import followup, fingerprint, reserve, spend
from contract import convert, InvalidReply, request
from engine import Engine
from gemini_codes import short_request,short_turn
from collections import Counter, defaultdict
import sqlite3

def audit():
    if verify()!=RELEASE:raise ValueError('release')
    db=sqlite3.connect((OUT/'calls.sqlite').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    records=[dict(r) for r in db.execute('select * from calls order by rowid')]
    db.close()
    qs={s['id']:s for s in scripts()}
    def query(job):
        k,i,n=job.split('/')
        item=qs[i]
        return k,item['question'] if n=='1' else followup(item['question'],item['follow_up'])
    e=Engine()
    errors=Counter()
    examples={}
    groups=defaultdict(list)
    details=[]
    states=Counter()
    for r in records:
        job=r['job']
        k,q=query(job)
        short=k=='gemini' and job!='gemini/VN001/1'
        b=short_request(q) if short else request(e,k,q)
        def decode():return short_turn(r['raw']) if short else convert(e,k,q,r['raw'])
        assert fingerprint(b)==r['payload']
        states[k,r['state']]+=1
        reason=''
        if r['state']=='invalid':
            try:turn=decode()
            except InvalidReply as ex:
                reason=str(ex)
                errors[(k,reason)]+=1
                if reason not in examples:examples[reason]=[job,q,r['raw']]
            else:raise ValueError('Missed data '+job)
        if r['state']=='done':
            assert decode()==json.loads(r['turn']),job
        groups[job].append((r['attempt'],r['state'],reason,r['charge'],r['raw']))
        if reason:details.append([job,r['attempt'],reason])
    print(states)
    print(errors)
    if any(len(seq)>2 or [v[0] for v in seq]!=list(range(1,len(seq)+1)) for seq in groups.values()):raise RuntimeError('Unexpected attempt')
    stats=Counter()
    for job,attempts in groups.items():
        if len(attempts)==2:
            first,last=attempts
            stats[(first[2],last[1],last[2],first[-1]==last[-1])]+=1
    print('Retries',sum(stats.values()),'reserve+charged',sum(v[-2] for vals in groups.values() for v in vals if v[0]==2))
    save(OUT/'diagnostics.json',details)
if __name__=='__main__':audit()
