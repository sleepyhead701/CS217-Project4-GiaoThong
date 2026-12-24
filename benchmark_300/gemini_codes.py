"""Approved Gemini direct transport variant. No gold, credentials, network or scoring data."""
import json
from contract import VOCAB,request,convert,parse,direct_turn,direct_schema,blank
from jsonschema import Draft202012Validator
from journal import reserve
from copy import deepcopy

ACTIONS={f'{i:03}':x for i,x in enumerate(VOCAB['action'],1)}
LOOKUP='\n'.join(k+' '+v for k,v in ACTIONS.items())

def short_request(question):
    body=request(None,'gemini',question)
    field=body['response_format']['json_schema']['schema']['properties']['action']['anyOf'][0]
    if field['enum']!=list(ACTIONS.values()):raise ValueError('Mapping mismatch')
    field['enum']=list(ACTIONS)
    body['messages'][0]['content']+=(
        '\nRiêng trường action, khi cần trả nhãn hành vi, điền chuỗi mã ba chữ số tương ứng '
        'với nguyên văn nhãn trong danh sách dưới đây. Khi không áp dụng, vẫn trả null.\n'+LOOKUP)
    return body

def short_turn(raw):
    data=parse(raw)
    code=data.get('action')
    if isinstance(code,str):
        data['action']=ACTIONS.get(code,'[invalid code] '+code)
    return direct_turn(data)

def test_codes():
    from pipeline import scripts
    from journal import followup
    if len(ACTIONS)!=300 or len(set(ACTIONS.values()))!=300 or len(LOOKUP.splitlines())!=300:
        raise ValueError('Not bijective')
    v=Draft202012Validator(short_request('Test')['response_format']['json_schema']['schema'])
    Draft202012Validator.check_schema(v.schema)
    original=Draft202012Validator(direct_schema())
    for code,label in list(ACTIONS.items())+[(None,None)]:
        before=dict(blank('answer'),action=code)
        v.validate(before)
        actual=short_turn(json.dumps(before,ensure_ascii=False))
        original.validate(actual)
        if actual!=dict(before,action=label):raise ValueError('Not reversible')
    if v.is_valid(dict(blank('answer'),action='301')):raise ValueError('Invalid code accepted')
    count=0
    ceiling=[]
    for item in scripts():
        first=item['question']
        for q in [first]+([followup(first,item['follow_up'])] if item['follow_up'] else []):
            b=short_request(q)
            ceiling.append(reserve(b))
            copy=deepcopy(b)
            copy['response_format']['json_schema']['schema']['properties']['action']['anyOf'][0]['enum']=list(ACTIONS.values())
            copy['messages'][0]['content']=copy['messages'][0]['content'].split('\nRiêng trường action,')[0]
            if copy!=request(None,'gemini',q):raise ValueError('Other fields changed')
            count+=1
    print('Verified 300 codes + null and', count, 'requests offline. Max reserve',max(ceiling))
if __name__=='__main__':test_codes()
