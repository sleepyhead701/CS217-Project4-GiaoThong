"""Serial, restartable execution. No network unless a transport is supplied.
The executor receives questions and scripted replies only, never grading labels.
"""
import json
import hashlib
import math
import sqlite3
import time
from contract import CONFIG, HERE, InvalidReply, request, convert
from kaggle_it_adapter import PRICES

POLICY=json.loads((HERE/'policy.json').read_text('utf8'))

class Stop(RuntimeError):
    pass

def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def spend(model,inputs,outputs):
    inp,out=PRICES[model]
    if any(type(n)!=int or n<0 for n in (inputs,outputs)) or inputs==0:
        raise Stop('Missing token usage')
    return (inp*inputs+out*outputs)/1e6

def reserve(body):
    n=len(json.dumps(body,ensure_ascii=False).encode())+4096
    return 1.25*spend(body['model'],n,body['max_completion_tokens'])

def balances(transport):
    day,month=transport.remaining()
    if not all(type(x) in (float,int) and math.isfinite(x) and x>=0 for x in (day,month)):
        raise Stop('Bad quota')
    return day,month

def followup(query,answer):
    return query+'\nThông tin bổ sung của người hỏi: '+answer

class Journal:
    def __init__(self,path,release):
        self.db=sqlite3.connect(path,timeout=5,isolation_level='IMMEDIATE')
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS version(id INTEGER PRIMARY KEY, digest TEXT);
        CREATE TABLE IF NOT EXISTS calls(
            job TEXT, attempt INTEGER, payload TEXT, state TEXT, charge REAL,
            raw TEXT, turn TEXT, seconds REAL, status INTEGER, detail TEXT, token_usd REAL, quota_delta REAL, quota_before TEXT, quota_after TEXT,
            PRIMARY KEY(job,attempt));
        """)
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO version VALUES(1,?)',(release,))
        if self.db.execute('SELECT digest FROM version WHERE id=1').fetchone()[0]!=release:
            self.close()
            raise Stop('Checkpoint belongs to a different release')
        self.db.row_factory=sqlite3.Row

    def close(self):
        self.db.close()

    def history(self,job):
        return self.db.execute('SELECT * FROM calls WHERE job=? ORDER BY attempt',(job,)).fetchall()

    def start(self,job,attempt,digest,amount,before):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            if self.db.execute("SELECT 1 FROM calls WHERE state IN ('pending','blocked')").fetchone():
                raise Stop('Unsettled request. Reconcile before continuing.')
            count,total=self.db.execute('SELECT count(*),coalesce(sum(charge),0) FROM calls').fetchone()
            if count>=POLICY['max_calls'] or total+amount>POLICY['cap_usd']:
                raise Stop('Run cap')
            if min(before)<POLICY['keep_usd']+amount:
                raise Stop('Quota reserve')
            if len(self.history(job))!=attempt-1:
                raise Stop('Concurrent modification')
            self.db.execute("INSERT INTO calls(job,attempt,payload,state,charge,quota_before) VALUES(?,?,?,'pending',?,?)",
                            (job,attempt,digest,amount,json.dumps(before)))

    def settle(self,job,index,state,charge,raw,seconds,http,detail='',tokens=None,observed=None,after=None):
        with self.db:
            r=self.db.execute("""UPDATE calls SET state=?, charge=?, raw=?, seconds=?, status=?, detail=?, token_usd=?, quota_delta=?, quota_after=?
                                 WHERE job=? AND attempt=? AND state='pending'""",
                              (state,charge,raw,seconds,http,detail,tokens,observed,json.dumps(after),job,index))
            if r.rowcount!=1:
                raise Stop('Not pending')

    def decode(self,job,row,engine,key,query):
        try:
            turn=convert(engine,key,query,row['raw'])
        except InvalidReply:
            state,turn='invalid',None
        else:
            state='done'
        with self.db:
            self.db.execute("UPDATE calls SET state=?,turn=? WHERE job=? AND attempt=? AND state='stored'",
                            (state,json.dumps(turn,ensure_ascii=False),job,row['attempt']))
        return turn

    def run_turn(self,engine,key,job,query,transport):
        if key=='rules':
            return convert(engine,key,query)
        body=request(engine,key,query)
        digest=fingerprint(body)
        ceiling=reserve(body)
        while True:
            hist=self.history(job)
            if hist:
                row=hist[-1]
                if row['payload']!=digest:
                    raise Stop('Changed prompt')
                state=row['state']
                if state=='done':
                    return json.loads(row['turn'])
                if state=='stored':
                    self.decode(job,row,engine,key,query)
                    continue
                if state not in ('transient','invalid'):
                    raise Stop('Check pending or blocked request')
                if len(hist)>=POLICY['attempts_per_turn']:
                    return None
                time.sleep(POLICY['backoff_s'])
            index=len(hist)+1
            before=balances(transport)
            self.start(job,index,digest,ceiling,before)
            started=time.monotonic()
            # Crash, timeout or lost quota response leaves a durable pending guard.
            packet=transport.send(body)
            seconds=time.monotonic()-started
            status=packet['http']
            after=balances(transport)
            observed=max(0,*(a-b for a,b in zip(before,after)))
            raw=packet.get('raw')
            tokens=None
            fee=ceiling
            if status==200:
                fee=tokens=spend(body['model'],packet.get('input'),packet.get('output'))
                state='stored' if isinstance(raw,str) and raw.strip() else 'invalid'
            elif status in (429,500,502,503,504):
                state='transient'
            else:
                state='blocked'
            fee=max(fee,observed)
            if fee>ceiling or min(after)<POLICY['keep_usd']:
                state='blocked'
            self.settle(job,index,state,fee,raw,seconds,status,tokens=tokens,observed=observed,after=after)
            if state=='blocked':
                raise Stop('Unexpected HTTP response, quota or cost')

    def scenario(self,engine,key,item,transport=None):
        if key not in CONFIG['configs']:
            raise ValueError('Unknown configuration')
        q=item['question']
        output=dict(id=item['id'],turns=[],latency_s=0.0)
        for number in (1,2):
            job=f"{key}/{item['id']}/{number}"
            start=time.monotonic()
            turn=self.run_turn(engine,key,job,q,transport)
            elapsed=time.monotonic()-start
            output['latency_s']+=elapsed if key=='rules' else sum(x['seconds'] for x in self.history(job))
            if turn is None:
                output['error']='attempts_exhausted'
                break
            output['turns'].append(turn)
            if number==1 and turn['status']=='clarify' and item.get('follow_up'):
                q=followup(q,item['follow_up'])
            else:
                break
        return output
