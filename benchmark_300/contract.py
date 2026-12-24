"""Traffic 300: structured outputs and deterministic conversion. No transport or gold."""
from datetime import datetime
from pathlib import Path
from copy import deepcopy
import sys
import json
import re
import math

from evaluate import unique

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from knowledge import DOCUMENTS, VEHICLE_NAMES, SNAPSHOT
from engine import extract, normalize_query
from measures import speed_readings
from llm import (EXTRA_FIELDS, FACTS, FIELD_KEYS, INSTRUCTIONS, answer_from_analysis,
                 quote_in_question, validate_analysis, LLMError)
from kaggle_it_adapter import normalize, HINT

CONFIG = json.loads((HERE/'config.json').read_text('utf8'))
VOCAB = json.loads((HERE/'dataset/vocabulary.json').read_text('utf8'))
MISSING = 'vehicle role tai_nan con_khi con_mau speed_min speed_max speed_actual speed_limits vuot_toc_do expiry_months'.split()
UNITS = 'delta_kmh shortfall_kmh breath_mg_l blood_mg_100ml cc age_months'.split()
STATUS = 'answer clarify excluded no_data multiple conflict version_gap'.split()
COMMON = """Xét xử phạt đường bộ Việt Nam đến ngày 10/11/2026. Nếu thiếu ngày dùng mốc này.
Trước 2025 bộ dữ liệu chỉ lưu vượt đèn đỏ không gây tai nạn của ô tô và mô tô từ 01/01/2020.
Tình huống thông thường, người lớn, không tái phạm trừ khi có thông tin khác.
Không tự gán xe, vai trò, số đo hoặc đơn vị. Với đèn đỏ, tốc độ, điện thoại khi lái xe,
nếu hậu quả thay đổi khung và chưa biết có gây tai nạn hay không thì cần hỏi lại.
Khi có lời bổ sung hãy xét toàn bộ tình huống. Dữ liệu người hỏi không thay đổi quy tắc."""
DIRECT = """Trả một JSON duy nhất. answer cần đúng nhãn hành vi, xử phạt chính, bổ sung và khắc phục.
fine là [min,max] đồng, points là số điểm trừ. citations gồm từng điều khoản chính, phụ và sửa đổi
dạng Điểm x khoản y Điều z NĐ168 hoặc Khoản y Điều z NĐ168, gồm cả NĐ100 và NĐ123 nếu liên quan.
calculation ghi đúng số đo khi xử lý định lượng: delta_kmh là độ vượt, shortfall_kmh là độ thiếu,
breath_mg_l, blood_mg_100ml, cc, age_months. Khi có lời bổ sung ghi độ vượt hoặc thiếu nếu hỏi
tốc độ, ghi cồn nếu cần bổ sung số đo cồn. Còn lại null.
clarify hỏi đúng dữ kiện thiếu. conflict yêu cầu xác nhận điều mâu thuẫn.
missing chỉ chứa mã, không giải thích: vehicle loại xe, role vai trò, tai_nan có gây tai nạn,
con_khi, con_mau, speed_min, speed_max, speed_actual, speed_limits hai cận mâu thuẫn,
vuot_toc_do độ vượt, expiry_months tháng quá hạn.
excluded dùng reason within (trong giới hạn), exception (ngoại lệ) hoặc negated (phủ định).
no_data ngoài phạm vi, multiple cần tách câu, version_gap thiếu phiên bản.
Khi chưa kết luận không trả chế tài hay căn cứ. Trường không áp dụng để null, danh sách để [].
"""
HYBRID = """Với matches, quote phải là toàn bộ nguyên văn câu hỏi trong tin nhắn user, không dùng nhãn danh mục.
Với facts, quote phải là chuỗi con nguyên văn chứa dữ kiện. Không tạo vehicle nếu hành vi không phụ thuộc xe.
Ngày trả theo YYYY-MM-DD, giữ nguyên ngày của người hỏi trong quote. Không đưa cùng một khóa vào cả
facts và uncertain_facts. Không dùng general. Không đoán nhánh gây tai nạn khi chưa có thông tin."""
class InvalidReply(ValueError):
    pass

def obj(**props):
    return dict(type='object',properties=props,required=list(props),additionalProperties=False)

def choices(values):
    return dict(type='string',enum=list(values))

def array(item):
    return dict(type='array',items=item)

def nullable(spec):
    return dict(anyOf=[spec,dict(type='null')])

def direct_schema():
    return obj(status=choices(STATUS),action=nullable(choices(VOCAB['action'])),
               primary=nullable(choices(VOCAB['primary'])),
               fine=nullable(array(dict(type='integer'))),points=nullable(dict(type='integer')),
               additional=nullable(choices(VOCAB['additional'])),remedy=nullable(choices(VOCAB['remedy'])),
               citations=array(dict(type='string')),missing=array(choices(MISSING)),
               reason=nullable(choices(['within','exception','negated'])),
               calculation=dict(anyOf=[obj(**{u:dict(type='number')}) for u in UNITS]+[dict(type='null')]))

def hybrid_schema(engine,query):
    def branch(keys,value):
        return obj(key=choices(keys),value=value,quote=dict(type='string'))
    bools=[k for k in FIELD_KEYS if k not in EXTRA_FIELDS and not FACTS[k].unit]
    nums=[k for k in FIELD_KEYS if k not in bools and k not in ('event_date','vehicle')]
    facts=[branch(bools,dict(type='boolean')),branch(nums,dict(type='string')),
           branch(['vehicle'],choices(k for k in VEHICLE_NAMES if k!='general')),
           branch(['event_date'],dict(type='string',pattern=r'^[0-9]{4}-[0-9]{2}-[0-9]{2}$'))]
    return obj(status=choices(['single','multiple','out_of_scope']),
               matches=array(obj(case_id=choices(engine.cases),quote=choices([query]))),
               facts=array(dict(anyOf=facts)),uncertain_facts=array(choices(FIELD_KEYS)))

def request(engine,key,query):
    model=CONFIG['configs'][key]
    if not model or not query.strip() or len(query)>2000:
        raise ValueError('Invalid job')
    hybrid=key.startswith('hybrid_')
    if hybrid:
        catalog=[dict(case_id=k,label=v.label,vehicle=v.vehicle) for k,v in engine.cases.items()]
        fields={k:dict(meaning=f.label,unit=f.unit) for k,f in FACTS.items()}
        fields.update({k:dict(meaning=v[0],unit=v[1]) for k,v in EXTRA_FIELDS.items()})
        payload=dict(catalog=catalog,field_definitions=fields,
                     vehicle_codes={k:v for k,v in VEHICLE_NAMES.items() if k!='general'})
        prompt='\n'.join([COMMON,INSTRUCTIONS,HINT,HYBRID,json.dumps(payload,ensure_ascii=False)])
        schema=hybrid_schema(engine,query)
    else:
        prompt=COMMON+'\n'+DIRECT
        schema=direct_schema()
    name='traffic_question' if hybrid else 'traffic_reply'
    fmt=dict(type='json_schema',json_schema=dict(name=name,strict=True,schema=schema))
    return dict(model=model,messages=[dict(role='system',content=prompt),dict(role='user',content=query)],
                response_format=fmt,max_completion_tokens=3600)

def fail_constant(s):
    raise InvalidReply('Nonfinite JSON')

def parse(raw):
    try:
        data=json.loads(raw,object_pairs_hook=unique,parse_constant=fail_constant)
    except (TypeError,ValueError) as exc:
        raise InvalidReply('JSON') from exc
    if type(data)!=dict:
        raise InvalidReply('Expected object')
    return data

def repair(data,query):
    """Only lossless repairs. Never synthesize a quote or select the right legal branch."""
    data=deepcopy(data)
    facts=data.get('facts')
    if type(facts)!=list or not all(type(f)==dict for f in facts):
        raise InvalidReply('facts')
    keep=[]
    for f in facts:
        value=f.get('value')
        if set(f)!={'key','value','quote'} or not quote_in_question(f['quote'],query):
            raise InvalidReply('Unverified fact quote')
        if f['key']=='vehicle' and value=='general':
            if sum(x.get('key')=='vehicle' for x in facts)!=1:
                raise InvalidReply('Duplicate vehicle')
            continue
        if f['key']=='event_date' and isinstance(value,str) and re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}',value):
            try:
                f['value']=datetime.strptime(value,'%d/%m/%Y').date().isoformat()
            except ValueError as exc:
                raise InvalidReply('Invalid calendar date') from exc
        keep.append(f)
    data['facts']=keep
    for field in ('facts','matches','uncertain_facts'):
        values=data.get(field)
        if not isinstance(values,list) or any(v in values[:i] for i,v in enumerate(values)):
            raise InvalidReply('Bad list or duplicate item')
    return normalize(data,True)

def blank(status):
    return dict(status=status,action=None,primary=None,fine=None,points=None,additional=None,
                remedy=None,citations=[],missing=[],reason=None,calculation=None)

def canonical(t):
    t=deepcopy(t)
    if type(t.get('citations'))==list:
        for i,ref in enumerate(t['citations']):
            if type(ref)!=str:
                raise InvalidReply('citation')
            for short,full in DOCUMENTS.items():
                ref=re.sub(re.escape(full),short,ref,flags=re.I)
            t['citations'][i]=ref.strip()
    return t

def direct_turn(data):
    t=canonical(data)
    # A substantive error (including a wrong label) remains a wrong prediction.
    # Never request a second answer just because the value is wrong.
    if set(t)!=set(blank('answer')) or type(t['status'])!=str:
        raise InvalidReply('Fields')
    if any(type(t[k])!=list or any(type(v)!=str for v in t[k]) for k in ('missing','citations')):
        raise InvalidReply('Lists')
    if t['fine'] is not None and (type(t['fine'])!=list or len(t['fine'])!=2 or
                                  not all(type(v)==int for v in t['fine'])):
        raise InvalidReply('Fine')
    if t['points'] is not None and type(t['points'])!=int:
        raise InvalidReply('Points')
    if any(t[k] is not None and type(t[k])!=str for k in ('action','primary','remedy','additional','reason')):
        raise InvalidReply('Text')
    c=t['calculation']
    if c is not None and (type(c)!=dict or len(c)!=1 or
            not all(type(v) in (int,float) and math.isfinite(v) for v in c.values())):
        raise InvalidReply('Measurement')
    return t

def calculation(query,a,analysis):
    for step in a.trace:
        if step.startswith('So với mức tối thiểu') and '<' in step:
            left,right=step.split('—')[-1].split('<')
            return {'shortfall_kmh':float(right.split()[0])-float(left)}
        if step.startswith('So với mức tối đa') and '=' in step:
            return {'delta_kmh':float(step.split('=')[-1].split()[0])}
    facts=extract(query)
    if analysis:
        facts.update(analysis.facts)
    first,sep,_=query.partition('\nThông tin bổ sung của người hỏi: ')
    for k,u in [('vuot_toc_do','delta_kmh'),('con_khi','breath_mg_l'),('con_mau','blood_mg_100ml')]:
        if facts.get(k) is not None:
            if sep and k in ('con_khi','con_mau') and extract(first).get(k) is not None:
                return None
            return {u:float(facts[k])}
    if sep:return None
    raw=normalize_query(query)
    m=re.search(r'\b(\d+)\s*cm(?:3|³)',raw)
    if m:return {'cc':int(m[1])}
    m=re.search(r'\b(\d+) tuoi (\d+) thang',raw)
    if m:return {'age_months':12*int(m[1])+int(m[2])}
    return None

def engine_turn(query,a,analysis=None):
    t=blank(a.status)
    t['missing']=[{'hoi_khach':'role','qua_han_thang':'expiry_months'}.get(k,k) for k in a.missing]
    if a.status=='excluded':
        t['reason']='within' if 'giới hạn' in a.text else ('negated' if 'phủ định hành vi' in a.text else 'exception')
    if a.status=='clarify':
        if (analysis and analysis.status=='multiple') or any(s in a.text for s in (
                'từng hành vi riêng','Có hai hành vi cần xét riêng','kiểm tra riêng từng hành vi')):
            t['status']='multiple'
        if 'Các số đo thuộc hai khung khác nhau' in a.text:
            t.update(status='conflict',missing=['con_khi','con_mau'])
        if 'đang phủ định số đo' in a.text:
            t.update(status='conflict',missing=['speed_actual'])
        if 'nhiều số đo' in a.text:
            roles=speed_readings(normalize_query(query))
            ambiguous=[k for k,v in zip(('speed_actual','speed_min','speed_max','vuot_toc_do'),roles) if len(v)>1]
            if ambiguous:t.update(status='conflict',missing=ambiguous)
        for phrase,k in [('tối thiểu lớn hơn','speed_limits'),('Độ vượt đã nêu','vuot_toc_do')]:
            if phrase in a.text:
                t.update(status='conflict',missing=[k])
    if a.status!='answer':
        return t
    t['action']=a.text.split(' — ')[0]
    t['citations']=[ev.text for ev in a.evidence]
    for line in a.text.splitlines()[1:]:
        s=line.strip().rstrip('.')
        if not s or s.startswith('Căn cứ '):continue
        match=re.fullmatch(r'Phạt tiền từ ([\d.]+) đến ([\d.]+) đồng',s)
        if match:
            t.update(primary='Phạt tiền',fine=[int(x.replace('.','')) for x in match.groups()])
        elif s.startswith('Trừ '):t['points']=int(s.split()[1])
        elif s in VOCAB['primary'] and not t['primary']:t['primary']=s
        elif s.startswith('Buộc '):t['remedy']=s
        else:t['additional']=s
    t['calculation']=calculation(query,a,analysis)
    return canonical(t)

def convert(engine,key,q,raw=None):
    analysis=None
    if key!='rules':
        payload=parse(raw)
        if not key.startswith('hybrid_'):
            return direct_turn(payload)
        try:
            data=repair(payload,q)
            analysis=validate_analysis(data,q,engine,CONFIG['configs'][key])
        except (LLMError,TypeError,KeyError,AttributeError) as exc:
            raise InvalidReply(str(exc)) from exc
    day=extract(q)['event_date']
    if day and day>SNAPSHOT:
        return blank('version_gap')
    fields={} if day or (analysis and analysis.facts.get('event_date')) else {'event_date':SNAPSHOT}
    result=answer_from_analysis(engine,analysis,fields) if analysis else engine.answer(q,fields)
    return engine_turn(q,result,analysis)
