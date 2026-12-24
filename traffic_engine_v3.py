"""Opt-in engine for the demo. RC2 engine, knowledge and scoring files remain frozen."""
from dataclasses import replace
from decimal import Decimal
from measures import speed_readings,numbers,NUM,UNIT
import re
from engine import Answer, Engine, extract, normalize_query, DATE_TOKEN
from knowledge import  VEHICLE_NAMES, SPEED_CASES, SPEED_CRASH_CASES, SIGNAL_CASES
from language_scope import DOUBT
from traffic_evidence_v3 import text_of, rx, find_manual
from llm import answer_from_analysis

# These words change the scope or the polarity of the claim. A matching noun alone
# does not establish a violation. In ambiguous narratives leave confirmation manual.
UNSURE=rx(r'khong phai|chua tung(?! co (?:bang lai|gplx|giay phep))|chua he|khong he|khong co viec|khong co chuyen|'
          r'khong thuc hien hanh vi|khong vi pham|khong co loi|khong dung nhu|phu nhan|'
          r'khong (?:di |cho xe |da |co )?(?:re|lui|vuot|qua|bang|park|stopxe|quay|dung|lap|gan|chay|bop|ru|vao|di vao|lai|keo|pushxe|net)|'
          r'bi nghi|bi cao buoc|duoc cho la|nghi ngo|khong bi cam|co can|chi ngoi|chi la hanh khach|'
          r'trong san|vao san|san nha|theo yeu cau|canh sat yeu cau|xe khac lai|khong dinh|chua chac|'
          r'bi cho la|ghi nham|khong con|da huy|het hieu luc cua bien|muon(?! (?:hoi|biet|tra|xem|tim hieu))|du dinh|co duoc phep|co duoc|'
          r'nhieu hanh vi|hai hanh vi|ca hai loi|dong thoi|vua .{1,110} vua|'
          r'nguoi khac|xe khac moi|truong hop ngoai le|(?<!khong lam )theo hieu lenh|theo huong dan|duoc mien|'
          r'(?<!muc )cho phep|tu choi ket qua|doi tuong khac')

MAX_ONLY=rx(r'(?:chi (?:hoi|xet|quan tam)|chi muon (?:hoi|biet)).{0,48}(?:toi da|gioi han tren|vuot toc do)')
MIN_ONLY=rx(r'(?:chi (?:hoi|xet|quan tam)|chi muon (?:hoi|biet)).{0,48}(?:toi thieu|gioi han duoi)')
SAME_DAY=rx(r'(?:xay ra|dien ra|vi pham|thuc hien hanh vi) (?:vao |trong )?(?:cung ngay|dung ngay do|ngay hom do)')

BLOCK_SECOND=rx(r'vuot den do|vuot toc do|nong do con|ma tuy|dien thoai|nguoc chieu|lan khan cap')

def same_day(q,local):
    if local['event_date'] or not local['report_date']:return None
    t=normalize_query(q)
    if (len(re.findall(DATE_TOKEN,t))==1 and SAME_DAY.search(t) and not DOUBT.search(t)
        and not rx('khong (?:he )?(?:xay ra|dien ra|vi pham)|khac ngay|truoc do|hom sau').search(t)):
        return local['report_date']
    return None

def claim_denied(t):
    """Require explicit counter-evidence, not a bare negation in a legal question."""
    if rx('toc do|km h|vuot den|nong do con|dong thoi|mo cua|cho them|co hai loi|xet ca').search(t):return None
    if DOUBT.search(t) or rx('nhung sau do|roi lai|co luc|luc sau|co doan|doi khi|khong lien tuc').search(t):
        return None
    if rx('(?:da |luon )?cai day (?:dung |dung cach )?(?:suot|tu dau den cuoi)').search(t) and not rx('khong cai|thao|bo day|khong that day suot').search(t):
        return 'đã cài dây suốt hành trình'
    if rx('(?:da|co) chen (?:banh|lop)').search(t) and rx('doc').search(t) and rx('park').search(t) and not rx('khong (?:he )?(?:da|co) chen|bo chen|chua chen|khong chac|quen chen').search(t):
        return 'đã chèn bánh xe trên dốc'
    if (rx('dien thoai .{0,16}trong tui suot').search(t) and rx('khong cam (?:hay|hoac|va) su dung').search(t)
        and not rx('lay ra|co cam|da cam|da su dung|cam len|rut ra').search(t)):
        return 'không cầm và sử dụng điện thoại'
    if rx('(?:da |luon )?(?:bat xi nhan|bao re) truoc khi (?:re|chuyen huong)').search(t) and rx(
        'duy tri .{0,18}(?:re xong|xong moi tat|hoan tat)|giu .{0,10}suot').search(t) and not rx(
        'khong (?:bat|duy tri|giu)|tat (?:som|truoc)|quen bat').search(t):
        return 'đã báo rẽ và duy trì tín hiệu'
    if rx('(?:thuc te|su that|camera|bang chung).{0,25}(?:luon |da )(?:cai|that|deo) (?:day|dai) .{0,16}(?:dung cach|dung quy dinh|suot)').search(t) and not rx('hanh khach|thao|bo day').search(t):
        return 'đã cài dây an toàn'
    return None

def measured_speed(query):
    """Use a measured value only if the question also provides an explicit bound."""
    raw=normalize_query(query)
    if 'km' not in raw or DOUBT.search(raw) or rx(
        'khong (?:he )?(?:chay|lai|vuot)|khong phai|khoang|uoc tinh|gan dung|xap xi|toi da thiet ke|'
        'sai lan|dung do|re trai|re phai|do xe|quay dau|di nguoc|hai hanh vi|deu bi|khong doi mu|'
        'dong thoi|vua .+ vua|den do|nong do con|dien thoai|khong do|khong biet|tam|thiet ke'
    ).search(raw):
        return None
    actual,lo,hi,delta=speed_readings(raw)
    if not (lo or hi) or any(len(x)>1 for x in (lo,hi,actual,delta)):
        return None
    actual|=numbers(r'(?<!duoc )(?<!phep )\b(?:chay dung|lai (?:xe )?(?:o to|xe con|xe hoi|mo to|xe gan may)) '+NUM+UNIT,raw)
    if len(actual)!=1:return None
    speed=next(iter(actual))
    low=next(iter(lo),None)
    high=next(iter(hi),None)
    delta|=numbers(r'\b(?:khai|ghi|noi|bao|tinh) (?:la )?vuot '+NUM+UNIT,raw)
    # Do not ignore unclassified measurements or contradictory values.
    if not numbers(NUM+UNIT,raw)<=(actual|lo|hi|delta):return None
    if low is not None and high is not None and low>high:return None
    if high is not None and delta and delta!={speed-high}:
        return Answer('clarify','Độ vượt đã nêu không khớp với tốc độ thực tế và giới hạn. Vui lòng xác nhận số đo.',
                      missing=('vuot_toc_do',))
    if not delta and (low is None or low<=speed) and (high is None or speed<=high):
        if rx('vuot muc|vuot toc do|toi da').search(raw) and high is None:return None
        if rx('duoi muc|toi thieu').search(raw) and low is None:return None
        return Answer('excluded','Tốc độ nằm trong giới hạn đã nêu. Chỉ đối chiếu các cận đã cung cấp.',
                      trace=('Tốc độ thực tế — '+str(speed)+' km/h',))
    return None

def typed(t,vehicle):
    """Extra lexical evidence, with no model-supplied confirmation keys."""
    def has(p):return bool(rx(p).search(t))
    found={}
    def add(code,**facts):
        found[code]=facts
    if vehicle=='ped' and has('mang|vac|khieng') and has('cong kenh|tam .{0,10}(?:lon|dai|rong)|qua kho') and has('gay can tro|chan het loi') and not has('khong (?:gay|vac|mang|khieng)'):
        add('GT-10-2-B',cong_kenh=True)
    if vehicle=='oto' and has('park .{0,25}doc') and has('(?:khong|quen|chua) chen (?:banh|lop)') and not has('da chen|khong phai doc|duong bang'):
        add('GT-6-2-D',do_doc=True,thieu_chen=True)
    if vehicle=='oto' and has('bao hiem .{0,35}bat buoc|bao hiem trach nhiem dan su') and has(
        'bao hiem .{0,60}het (?:han|hieu luc)') and has('lai (?:di|xe|o to)|dieu khien|van chay') and not has('chua het|da (?:mua|gia han)|khong (?:lai|chay)|giay phep|dang ky'):
        add('GT-18-4-C',dang_van_hanh=True,bao_hiem_bb=True)
    if vehicle in ('oto','special','moto','ganmay') and has('(?:trong|qua|vao) ham') and has(
        '(?:quen|khong|chua) (?:bat|mo|su dung) den (?:cot|chieu gan|chieu sang gan)') and not has('da (?:bat|mo) den'):
        add({'oto':'GT-6-3-N','special':'GT-8-4-B'}.get(vehicle,'XM06'),den_gan=True)
    if vehicle in ('moto','ganmay') and has('cho (?:dung |theo )?(?:2|hai) nguoi') and has(
        '(?:benh nhan|nguoi benh|nguoi bi thuong|nguoi bi nan).{0,28}(?:cap cuu|di vien)') and not has(
        'khong (?:can |phai )?cap cuu|khong cho|ve tu|tu benh vien|ba nguoi|3 nguoi'):
        add('XM02',so_khach=Decimal(2),ngoai_le_cho=True)
    if vehicle in ('moto','ganmay') and has('cho (?:dung |theo )?(?:2|hai) (?:ban|nguoi)') and has('khong (?:thuoc|co) .{0,14}(?:ngoai le|dac biet)') and not has('cap cuu|tre em|gia yeu|khuyet tat|ap giai'):
        add('XM02',so_khach=Decimal(2),ngoai_le_cho=False)
    if vehicle in ('bike','ebike','cycle','rickshaw') and has('phai co (?:phanh|thang|ham)') and has(
        'vo tac dung|phanh hong|mat phanh|dut phanh') and has('van (?:chay|di)|dang (?:chay|di)|dieu khien'):
        add('GT-15-2',dang_van_hanh=True,can_ham=True,hong_ham=True)
    if vehicle=='oto' and has('coi .{0,14}(?:to|am luong) .{0,8}(?:qua|vuot) muc cho phep') and has('chay|lai|dieu khien'):
        add('GT-13-5-D',dang_van_hanh=True,coi_to=True)
    if vehicle in ('moto','ganmay') and has('xet nghiem|kiem tra') and has('co the co .{0,10}ma tuy|duong tinh voi ma tuy') and has('dieu khien|lai|chay') and not has('am tinh|khong co|tu choi'):
        add('GT-7-9-E',chat_cam=True)
    return found

SPEED_IDS=set(SPEED_CASES)|set(SPEED_CRASH_CASES)|{'GT-6-3-O','GT-7-1-K','GT-8-3-Đ'}

class EvidenceEngine(Engine):
    def __init__(self,*args,benchmark_defaults=False,**kwargs):
        super().__init__(*args,**kwargs)
        self.benchmark_defaults=benchmark_defaults

    def candidates(self,query):
        found=super().candidates(query)
        if len(query)>1600:return found
        raw=normalize_query(query)
        if ('km' not in raw or not rx('cao toc').search(raw) or DOUBT.search(raw)
            or rx('thiet ke|lan khan cap|chuyen lan|khoang cach|di vao|cam vao|xe may|xe dap|'
                  'nguoc chieu|lui|quay dau|vuot den|tin hieu|dung xe|do xe|nong do|dien thoai|'
                  'tuoi|khong (?:he )?chay|gioi han trong ham|vuot xe').search(raw)):
            return found
        if not speed_readings(raw)[0]:return found
        if extract(query)['vehicle'] not in ('oto',None):return found
        # Generic highway terms can bring back LSA neighbours unrelated to speed.
        if all(code in SPEED_IDS or all(s.startswith('LSA cosine=') for s in terms)
               for code,terms in found.items()):
            return {k:v for k,v in found.items() if k in SPEED_IDS}
        return found

    def answer(self,query,supplied=None,*,interpreted=None,candidate_ids=()):
        fields=dict(supplied or {})
        # Only insert an explicit speed role after a verb of travel. Never after "biển" or "cho phép".
        if re.search(r'(?<!cho )(?<!phep )\bchay (?:xe )?tren (?:duong )?cao toc \d+\s*km/h',normalize_query(query)):
            query=re.sub(r'\b(chạy (?:xe )?trên (?:đường )?cao tốc|chay (?:xe )?tren (?:duong )?cao toc) (?=\d+\s*km/h)',
                         r'\1 với tốc độ ',query,flags=re.I)
        local=extract(query)
        day=same_day(query,local)
        if day and fields.get('event_date') is None:
            fields['event_date']=day
        t=text_of(query)
        if (not local.get('vehicle') and not fields.get('vehicle') and local['vehicle_options']==set(VEHICLE_NAMES)
            and rx('xe con|xe bon cho').search(t) and not rx('xe con lai|xe con dang|xe con duoc|xe con han').search(t)):
            fields['vehicle']='oto'
        base=super().answer(query,fields,interpreted=interpreted,candidate_ids=candidate_ids)
        if not query.strip() or query.strip().upper() in self.cases:return base
        if day and fields.get('event_date')==day:
            base=replace(base,trace=base.trace+('Ngày xảy ra trùng với ngày lập biên bản theo mô tả.',))
        if {'speed_min','speed_max'}<=set(base.missing):
            lo,hi=bool(MIN_ONLY.search(t)),bool(MAX_ONLY.search(t))
            if lo!=hi:
                skip='speed_max' if lo else 'speed_min'
                return replace(base,missing=tuple(k for k in base.missing if k!=skip))
        if (base.status!='version_gap' and not {'speed_min','speed_max'}&fields.keys()
            and set(candidate_ids)<=SPEED_IDS):
            numeric=measured_speed(query)
            if numeric and (base.status!='answer' or numeric.status=='clarify'):return numeric
        if base.status in ('version_gap','excluded') or DOUBT.search(t):
            return base
        if not fields.keys()-{'event_date'} and not rx('hai hanh vi|dong thoi|vua .+ vua').search(t):
            denial=claim_denied(t)
            if denial:
                return Answer('excluded','Mô tả phủ định hành vi đang hỏi. Chỉ xét tình tiết '+denial+'.',
                              trace=('Đối chiếu lời kể thực tế với hành vi bị nêu.',))
        if base.status=='answer' or len(query)>1600:
            return base
        if UNSURE.search(t) or local.get('hoi_khach') is True or local.get('tuoi_chu_the') is not None:
            return base
        if rx('gay tai nan|gay va cham').search(t) and not rx('khong (?:he )?gay tai nan').search(t):
            return base
        vehicle=fields.get('vehicle') or local.get('vehicle')
        if not vehicle and local['vehicle_options']!=set(VEHICLE_NAMES):return base
        if vehicle and vehicle not in local['vehicle_options']:return base
        if 'tai_nan' not in fields and local.get('tai_nan') is None and rx('khong tai nan|khong (?:gay )?(?:un tac|ket xe) (?:hay|va) tai nan').search(t) and not rx('nhung|va cham|co tai nan|da gay tai nan').search(t):
            fields['tai_nan']=False
        if 'tai_nan' in fields and 'tai_nan' in base.missing and fields['tai_nan'] is False:
            base=super().answer(query,fields,interpreted=interpreted,candidate_ids=candidate_ids)
        explicit=typed(t,vehicle)
        signs=find_manual(t)
        if (vehicle=='moto' and rx('hai banh|2 banh').search(t) and rx('(?:chua tung co|khong co|chua duoc cap) (?:gplx|bang lai|giay phep lai xe)').search(t)
            and rx('chay|lai|dieu khien').search(t) and not rx(r'quen|khong mang|het han|gia mao|xe dien|kw|trong nguoi|tuoi lai|tren \d+|duoi \d+').search(t)):
            m=re.findall(r'\b(\d{2,4})\s*(?:cm3|cm³|cc)\b',normalize_query(query))
            if len(m)==1 and 50<int(m[0])<=2000:
                signs['GT-18-5-A' if int(m[0])<=125 else 'GT-18-7-B']=('mô tô hai bánh',m[0]+' cm³','không có GPLX')
        valid={k for k in signs if vehicle in self.vehicle_codes(k) or 'general' in self.vehicle_codes(k)}
        if vehicle and any('general' in self.vehicle_codes(k) for k in valid):return base
        # A match must be unique. Never trust a prediction's case ID as proof of the condition.
        choices=valid|set(explicit)
        if len(choices)!=1:
            return self._ordinary(query,fields,interpreted,candidate_ids,base,local,t) if not choices else base
        code=next(iter(choices))
        if code not in self.cases or fields.get('vehicle') and vehicle not in self.vehicle_codes(code):return base
        if BLOCK_SECOND.search(t) and not all(piece in ' '.join(signs.get(code,())) for piece in BLOCK_SECOND.findall(t)):
            return base
        if any(k.startswith('confirm:') and k!=f'confirm:{code}:1' for k in fields):
            return base
        if fields.get('vehicle') is None and vehicle:fields['vehicle']=vehicle
        if code in valid:
            key=f'confirm:{code}:1'
            if key not in self.facts or key in fields:return base
            additions={key:True}
            source='Dấu hiệu trong câu (chuẩn hóa) — '+' · '.join(signs[code])
        else:
            additions=explicit[code]
            source='Đối chiếu các dữ kiện trong câu — '+', '.join(self.facts[k].label for k in additions)
        for key,value in additions.items():
            if fields.get(key) not in (None,value) or local.get(key) not in (None,value):return base
            if (interpreted or {}).get(key) not in (None,value):return base
            fields[key]=value
        # Re-evaluate against the original graph, version rules and all remaining checks.
        result=self._evaluate(query,fields,interpreted,(),{code:{'bằng chứng từ câu hỏi'}})
        result=self._ordinary(query,fields,interpreted,(),result,local,t,code)
        if result.status in ('answer','excluded') or (result.status=='clarify' and result.missing):
            return replace(result,trace=(source,*result.trace))
        return base

    def _ordinary(self,q,fields,interpreted,ids,base,local,t,code=None):
        # Experimental protocol defaults are disabled in the interactive demo.
        if not self.benchmark_defaults or base.status!='clarify' or len(base.case_ids)!=1:
            return base
        key=base.case_ids[0]
        if key in set(SIGNAL_CASES)|set(SPEED_CASES)|set(SPEED_CRASH_CASES):return base
        if (rx('dien thoai|toc do|den do|den tin hieu|tai nan|va cham|cao toc|trong ham|thuong tich|hieu lenh|uu tien').search(t)
            or local.get('tai_nan') is not None or (interpreted or {}).get('tai_nan') is not None
            or 'tai_nan' in fields or base.missing!=('tai_nan',)):return base
        if not any(getattr(c,'key',None)=='tai_nan' and c.expected is False for c in self.rules[key].checks):return base
        f=dict(fields,tai_nan=False)
        if code:out=self._evaluate(q,f,interpreted,(),{code:{'bằng chứng từ câu hỏi'}})
        else:out=super().answer(q,f,interpreted=interpreted,candidate_ids=ids)
        if out.case_ids!=base.case_ids or out.status!='answer':return base
        return replace(out,trace=('Giả định tình huống thông thường theo giao thức kiểm thử.',*out.trace))

def reviewed_analysis(engine,analysis,supplied=None):
    """Keep the LLM validator intact. A missing date cannot erase an explicit same-day relation."""
    if 'event_date' in analysis.conflicts:
        day=same_day(analysis.query,extract(analysis.query))
        if day and not (supplied or {}).get('event_date'):
            supplied=dict(supplied or {},event_date=day)
    if analysis.status=='single' and set(analysis.conflicts)=={'vuot_toc_do'}:
        actual,low,high,excess=speed_readings(normalize_query(analysis.query))
        if len(actual)==len(high)==1 and not low and not excess:
            check=engine.answer(analysis.query,supplied)
            if ((check.status=='answer' and set(check.case_ids)<=set(SPEED_CASES)|set(SPEED_CRASH_CASES))
                or (check.status=='clarify' and 'Độ vượt đã nêu' in check.text)
                or (check.status=='excluded' and 'giới hạn' in check.text)):
                return replace(check,trace=('Ưu tiên kiểm tra hai số đo và giới hạn đã nêu rõ.',*check.trace))
    return answer_from_analysis(engine,analysis,supplied)
