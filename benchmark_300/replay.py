"""Read-only, offline replay. Original records remain untouched."""
import json
from contract import HERE, CONFIG, convert, InvalidReply, request, parse
from engine import Engine
from evaluate import assess
from jsonschema import Draft202012Validator

def replay():
    folder=HERE.parent.parent/'pilot20_rc1'
    rows=json.loads((folder/'records.json').read_text('utf8'))
    cases={i:(q,a) for i,q,a in json.loads((folder/'pilot_cases.json').read_text('utf8'))}
    engines=Engine()
    results=[]
    assert len(rows)==20 and {(x['id'],x['config']) for x in rows}=={
        (i,k) for i in cases for k,v in CONFIG['configs'].items() if v}
    for row in rows:
        i,k=row['id'],row['config']
        q,expected=cases[i]
        before='HTTP' if row['http']!=200 else 'invalid' if 'error' in row else 'miss' if row['issues'] else 'pass'
        info={'id':i,'config':k,'before':before,'after':'HTTP'}
        if row['http']==200:
            raw=row['raw']
            schema=request(engines,k,q)['response_format']['json_schema']['schema']
            info['raw_matches_new_schema']=False
            try:
                info['raw_matches_new_schema']=Draft202012Validator(schema).is_valid(parse(raw))
                turn=convert(engines,k,q,raw)
            except InvalidReply as exc:
                info.update(after='invalid',reason=str(exc))
            else:
                errors=assess({'expected':[expected]},[turn])
                info.update(after='miss' if errors else 'pass',errors=errors,turn=turn)
        results.append(info)
    return results

if __name__=='__main__':
    from collections import Counter
    r=replay()
    for x in r:
        print(x['id'],x['config'],x['before'],x['after'],x.get('reason',''),x.get('errors',''))
    print(Counter(x['after'] for x in r))
    (HERE/'replay_summary.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
