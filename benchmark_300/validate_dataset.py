"""Review integrity, data separation, drift and phrasing overlap without evaluating models."""
import argparse
import re
import unicodedata
from build import BASE,DATA,OUT,CONFIGS,CATS,SOURCE,load,dump,sha,Counter,load_workbook,json

def norm(s):
    s=unicodedata.normalize('NFC',s.lower())
    return ' '.join(re.findall(r'\w+',s))
def shingles(s):
    words=norm(s).split()
    return set(zip(words,words[1:],words[2:]))
def audit():
    if not __debug__:
        raise RuntimeError('Run without -O')
    gold=load(OUT/'gold.json')
    blind=[json.loads(l) for l in (OUT/'questions.jsonl').read_text('utf8').splitlines()]
    assert blind==[dict(id=t['id'],question=t['question']) for t in gold]
    assert Counter(t['category'] for t in gold)==CATS
    assert len(set(norm(t['question']) for t in gold))==len(set(t['id'] for t in gold))==len(gold)==300
    assert len(CONFIGS)==5 and not load(BASE/'config.json')['api_enabled']
    old={}
    for file in DATA.rglob('*.json*'):
        if file.suffix=='.jsonl':
            items=[json.loads(s) for s in file.read_text('utf8').splitlines()]
        else:
            items=load(file)
            if type(items)==dict:
                items=items.get('cases',[])
        for t in items:
            if type(t)==dict and t.get('question'):
                old[norm(t['question'])]=file.name+' '+str(t.get('id'))
    book=load_workbook(SOURCE,read_only=True,data_only=True)
    for row in list(book.worksheets[1].values)[5:]:
        if row[2]:
            old[norm(row[2])]=row[0]
    prior=[(shingles(q),tag) for q,tag in old.items()]
    near=[]
    within=[]
    vocab=load(OUT/'vocabulary.json')
    for t in gold:
        q=norm(t['question'])
        assert q not in old,q
        tr=shingles(q)
        assert tr
        for pool,threshold,kind in [(prior,.45,'previous'),(within,.65,'internal')]:
            for other,tag in pool:
                rate=len(tr&other)/len(tr|other)
                if rate>=threshold:
                    near.append([kind,t['id'],tag,round(rate,3)])
        within.append((tr,t['id']))
        a=t['expected']
        assert len(a)==1+int(bool(t['follow_up'])) and t['explanation']
        if len(a)==2:
            assert a[0]['status']=='clarify' and a[0]['missing'] and a[1]['status']=='answer'
        for turn in a:
            if turn['status']=='answer':
                assert all(turn[k] is None or turn[k] in labels for k,labels in vocab.items())
                assert t['source'] and t['source_row'] and turn['action'] and turn['primary'] and turn['citations']
                assert (turn['primary']=='Phạt tiền')==(turn['fine'] is not None)
                if turn['fine']:
                    assert 0<turn['fine'][0]<=turn['fine'][1]
            else:
                assert not any(turn[k] for k in ['fine','points','primary','additional','remedy','citations'])
    assert sum(bool(x['follow_up']) for x in gold)==30
    report=dict(rows=len(gold),turns=sum(len(t['expected']) for t in gold),old_unique=len(old),
                exact=0,similar=near,distinct_cases=len({x['case'] for x in gold if x['case']}),
                statuses=Counter(x['expected'][0]['status'] for x in gold))
    return report

def fingerprint():
    files=[BASE/p for p in ('cases.txt','config.json','build.py','evaluate.py','validate_dataset.py',
            'dataset/questions.jsonl','dataset/gold.json','dataset/vocabulary.json','test_grading.py','dataset/similarity.json','protocol.md')]
    files+= [BASE.parent/p for p in ('engine.py','rules.py','knowledge.py','measures.py','language_scope.py',
           'participants.py','semantic_search.py','llm.py','app.py','traffic_view.py','requirements.txt',
           'results/official_excerpts.json','data/300_loi_giao_thong.xlsx','data/do_thi.graphml')]
    files.extend(sorted(DATA.rglob('*.json*')))
    return {p.relative_to(BASE.parent).as_posix():sha(p) for p in files}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--snapshot',action='store_true')
    opts=p.parse_args()
    result=audit()
    print({k:v for k,v in result.items() if k!='similar'},len(result['similar']))
    path=OUT/'manifest.json'
    if opts.snapshot:
        dump(OUT/'similarity.json',result)
        dump(path,dict(status='pending_review',base_commit='fef0ca5736351416de81a792f1f45f78879e9d3b',
                       sha256=fingerprint()))
    else:
        if result!=load(OUT/'similarity.json') or fingerprint()!=load(path)['sha256']:
            raise ValueError('Snapshot changed. Review before freezing.')
