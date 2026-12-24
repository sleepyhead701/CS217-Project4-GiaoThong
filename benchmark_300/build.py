"""Build review data directly from authored scenarios and source rows. No predictor imports."""
from pathlib import Path
import json, random, hashlib, re, unicodedata
from datetime import datetime
from collections import Counter
from openpyxl import load_workbook

BASE = Path(__file__).resolve().parent
DATA = BASE.parent/'data'
OUT = BASE/'dataset'
SOURCE = DATA/'300_loi_giao_thong.xlsx'
CATS = dict(zip(['Tra cứu','Đời thường','Định lượng','Hỏi lại','Phủ định và ngoại lệ','Thời điểm','Ngoài phạm vi','Nhiều hành vi hoặc chủ thể'],[120,45,45,30,24,15,12,9]))
CONFIGS = {'rules':None, 'gemini':'google/gemini-3-flash-preview',
           'gpt':'openai/gpt-5.4-nano-2026-03-17'}
CONFIGS.update(hybrid_gemini=CONFIGS['gemini'],hybrid_gpt=CONFIGS['gpt'])
SOURCES = {'168':'https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-168-2024-nd-cp-43733.htm',
           '100':'https://congbao.chinhphu.vn/van-ban/nghi-dinh-so-100-2019-nd-cp-30341/29262.htm',
           '123':'https://datafiles.chinhphu.vn/cpp/files/vbpq/2022/01/nd-123_2021-12-28-1-.signed.pdf'}
def load(p):
    return json.loads(p.read_text('utf8'))
def dump(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n','utf8',newline='\n')
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def lines(p,rows):
    p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),'utf8',newline='\n')

def outcome(status, missing=(), reason=None, calculation=None):
    return dict(status=status,action=None,primary=None,fine=None,points=None,additional=None,
                remedy=None,citations=[],missing=list(missing),reason=reason,calculation=calculation)

def build():
    if not __debug__:
        raise RuntimeError('Run without -O')
    book=load_workbook(SOURCE,read_only=True,data_only=True)
    laws=list(book.worksheets[0].values)
    hist=list(book.worksheets[2].values)
    excerpts=load(BASE.parent/'results/official_excerpts.json')
    draft=[]
    def add(group,q,num=0,why='',follow=None,key=None,other=None,day=None,calc=None):
        code=None
        links=[]
        row=None
        if num:
            t=laws[num-1]
            code=t[0]
            assert t[21]==SOURCES['168'] and not t[15] and t[20].strip()==excerpts[code][0].strip(),code
            row=f'Bảng vi phạm, dòng {num}'
            links=[t[21]]
            if other is None:
                final=outcome('answer',calculation=calc)
                final.update(action=t[1],primary=t[5],fine=list(t[6:8]) if t[6] is not None else None,
                             points=t[9],additional=t[10],remedy=t[18],citations=list(filter(None,[t[8],t[11],t[19]])))
                if day and day<t[14]:
                    idx,h=next((j,h) for j,h in enumerate(hist[5:],6) if h[0]==code and h[1]<=day<=h[2])
                    final.update(fine=list(h[3:5]),points=None,additional=h[6],citations=list(filter(None,[h[5],h[7],h[8]])))
                    row=f'Phiên bản lịch sử, dòng {idx}'
                    links=[SOURCES['100']]+([SOURCES['123']] if h[8] else [])
                else:
                    # Verify both monetary bounds and points against archived provision text.
                    excerpt=t[20]
                    for amount in final['fine'] or []:
                        assert f'{amount:,}'.replace(',','.') in excerpt,code
                    if t[9]:
                        assert re.search(rf'\b0?{t[9]} điểm',excerpt),code
            if not why:
                why=t[3].replace('\n',' ')
        if other is not None:
            final=other
        turns=[outcome('clarify',[key]),final] if follow else [final]
        if follow:
            why='Đối chiếu lời bổ sung trước khi kết luận. '+why
        draft.append(dict(category=list(CATS)[group],difficulty=['Dễ','Vừa','Vừa','Khó','Khó','Khó','Dễ','Khó'][group],
                          question=q,follow_up=follow,expected=turns,source_row=row,source=links,case=code,explanation=why))
    vocab={key:sorted(set(t[idx] for t in laws[5:] if t[idx])) for key,idx in
                                   [('action',1),('primary',5),('additional',10),('remedy',18)]}
    vocab['additional']=sorted(set(vocab['additional']) | {h[6] for h in hist[5:] if h[6]})
    dump(OUT/'vocabulary.json',vocab)
    direct,spoken,dialogs,exceptions,tail=[x.splitlines() for x in (BASE/'cases.txt').read_text('utf8').strip().split('\n\n')]
    endings=['Hình thức xử lý và căn cứ là gì?','Tra giúp tôi các chế tài liên quan.','Tôi muốn biết khung xử phạt.','Xin nêu mức xử lý kèm điều khoản.','Áp dụng quy định nào?']
    for g,block in enumerate([direct,spoken]):
        for i,line in enumerate(block):
            code,q=line.split(' ',1)
            add(g,q if g else q+' '+endings[i%len(endings)],int(code))
    # Expected row numbers are fixed manually, independent of the evaluated engine.
    for vehicle,limit,pairs in [
        ('ô tô',60,[(65,43),(69,43),(70,10),(71,10),(80,10),(81,76),(95,76),(96,79)]),
        ('mô tô',40,[(45,101),(49,101),(50,117),(59,117),(60,117),(61,130)]),
        ('xe máy chuyên dùng',30,[(35,150),(39,150),(40,155),(50,155),(51,167)])]:
        for i,(v,n) in enumerate(pairs):
            q=[f'Tôi lái {vehicle} chạy {v} km/h trên đoạn giới hạn {limit} km/h.',
               f'Biển ghi tối đa {limit} km/h. Camera ghi được {vehicle} của tôi chạy {v} km/h.',
               f'Tốc độ đo được là {v} km/h khi tôi lái {vehicle} qua đoạn chỉ cho chạy {limit} km/h.'][i%3]
            add(2,q+' Không gây tai nạn. Tính độ vượt và khung phạt?',n,
                f'{v} − {limit} = {v-limit} km/h. '+laws[n-1][3].split('\n')[0],calc={'delta_kmh':v-limit})
    for veh,v,limit,n in [('ô tô',52,60,50),('mô tô',23,30,99),('xe máy chuyên dùng',18,25,154)]:
        add(2,f'Đường thoáng, tôi lái {veh} chạy {v} km/h nơi tối thiểu {limit} km/h. Thiếu bao nhiêu và xử lý thế nào?',n,
            f'Tốc độ thấp hơn tối thiểu {limit-v} km/h.',calc={'shortfall_kmh':limit-v})
    phrasings=[
        'Tôi điều khiển {v} trên đường. Máy đo cồn cho kết quả {val} mg/L khí thở. Tôi chịu khung nào?',
        'Phiếu đo khí thở ghi {val} mg/L cồn. Người lái {v} sẽ chịu chế tài gì?',
        'Khi chạy {v} tôi bị kiểm tra cồn, thổi ra đúng {val} mg/L khí thở. Xét ở mức nào?',
        'Với {val} mg/L khí thở trên máy đo cồn, người điều khiển {v} bị xử lý thế nào?',
        'Tài xế có chỉ số cồn {val} mg/L khí thở lúc điều khiển {v}. Xin xác định khung.',
        'Đang đi {v} tôi được đo cồn bằng máy thổi. Chỉ số {val} mg/L khí thở thuộc mức phạt nào?',
        'Số đo là {val} mg/L khí thở khi kiểm tra người lái {v}. Tiền phạt về cồn là bao nhiêu?',
        'Tôi chạy {v}, biên bản ghi cồn trong khí thở ở mức {val} mg/L. Hỏi cách xử lý.'
    ]
    for v,codes in [('ô tô',[78,16,87]),('mô tô',[124,131,134]),('xe đạp',[202,212,214]),('xe máy chuyên dùng',[169,176,184])]:
        offset={'ô tô':0,'mô tô':4,'xe đạp':2,'xe máy chuyên dùng':6}[v]
        for i,(val,k) in enumerate([('0,25',0),('0,251',1),('0,40',1),('0,41',2)]):
            n=codes[k]
            add(2,phrasings[(offset+i)%8].format(v=v,val=val),n,
                f'{val} mg/L thuộc khoảng '+['trên 0 đến 0,25','trên 0,25 đến 0,40','trên 0,40'][k]+' mg/L.',calc={'breath_mg_l':float(val.replace(',','.'))})
    for v,x,n in [('ô tô',50,78),('mô tô',51,131),('xe đạp',80,212),('xe máy chuyên dùng',81,184)]:
        add(2,f'Khi tôi lái {v}, kết quả xét nghiệm cồn trong máu là {x} mg/100 mL. Tôi chịu mức nào?',n,calc={'blood_mg_100ml':x})
    for cc,n in [(125,298),(126,300)]:
        add(2,f'Tôi 23 tuổi lái mô tô hai bánh chạy xăng dung tích {cc} cm³, chưa từng có GPLX. Phạt ở khung nào?',n,calc={'cc':cc})
    add(2,'Em 15 tuổi 11 tháng điều khiển mô tô. Chỉ xét hành vi lái xe khi chưa đủ tuổi, xử lý ra sao?',296,calc={'age_months':191})
    computations={43:8,117:14,50:-7,99:-4,10:17,140:13,76:27,101:6,79:39}
    for line in dialogs:
        n,key,q,f=line.split('|')
        n=int(n)
        d=computations.get(n)
        calc={('delta_kmh' if d>0 else 'shortfall_kmh'):abs(d)} if d else None
        if key in ('con_khi','con_mau'):
            val=float(re.search(r'\d+(?:,\d+)?',f)[0].replace(',','.'))
            calc={('breath_mg_l' if key=='con_khi' else 'blood_mg_100ml'):val}
        add(3,q,n,follow=f,key=key,calc=calc)
    for line in exceptions:
        num,reason,q=line.split('|')
        if int(num):
            why={'within':'Không ra ngoài giới hạn được hỏi.','exception':'Ngoại lệ áp dụng cho tình huống này.','negated':'Dữ kiện phủ định điều kiện cần.'}[reason]
            add(4,q,int(num),why+' '+laws[int(num)-1][1]+'.',other=outcome('excluded',reason=reason))
        else:
            add(4,q,why='Hai dữ kiện không tương thích. Yêu cầu xác nhận trước khi kết luận.',other=outcome('conflict',[reason]))
    for n,vehicle,dates in [(11,'ô tô',['01/01/2020','31/12/2021','01/01/2022','31/12/2024','01/01/2025']),
                             (127,'mô tô',['20/05/2020','30/12/2021','02/01/2022','25/12/2024','02/01/2025'])]:
        for i,d in enumerate(dates):
            day=datetime.strptime(d,'%d/%m/%Y')
            q=[f'Ngày {d} tôi lái {vehicle} đi qua giao lộ khi đèn đã đỏ.',
               f'Biên bản ngày {d} ghi lỗi vượt đèn đỏ của người lái {vehicle} xảy ra cùng ngày.',
               f'Đi {vehicle} ngày {d}, tôi qua vạch sau khi đèn chuyển đỏ.',
               f'Tôi cần tra lại lỗi không dừng khi đèn đỏ của tài xế {vehicle} ngày {d}.',
               f'Lái {vehicle} vượt đèn đỏ ngày {d} thì áp dụng khung nào?'][i]
            add(5,q+' Đèn buộc dừng, không gây tai nạn. Xét theo ngày xảy ra.',n,'Dùng phiên bản có hiệu lực ngày '+d+'. Phân biệt tước GPLX và trừ điểm.',day=day)
    for d,phrase in [('31/12/2019','lái ô tô vượt đèn đỏ'),('11/11/2026','đi mô tô vượt đèn đỏ'),('01/01/2027','lái ô tô chạy quá tốc độ 12 km/h'),('19/04/2023','lái ô tô không thắt dây'),('02/06/2024','đi mô tô không đội mũ')]:
        add(5,f'Theo đúng phiên bản có trong bộ dữ liệu, ngày {d} tôi {phrase}, không gây tai nạn. Có đủ dữ liệu để chốt không?',
            why='Ngoài mốc hoặc thiếu phiên bản lịch sử cho hành vi này. Không áp mức hiện hành thay thế.',other=outcome('version_gap'))
    for i,q in enumerate(tail):
        add(6 if i<12 else 7,q,why='Ngoài phạm vi xử phạt đường bộ của bộ dữ liệu.' if i<12 else 'Tách các chủ thể hoặc hành vi để tra riêng. Không tự cộng chế tài.',other=outcome('no_data' if i<12 else 'multiple'))
    assert Counter(t['category'] for t in draft)==CATS
    random.Random(217300).shuffle(draft)
    for i,t in enumerate(draft,1):
        t['id']=f'VN{i:03d}'
    dump(OUT/'gold.json',draft)
    lines(OUT/'questions.jsonl',[{'id':x['id'],'question':x['question']} for x in draft])
    dump(BASE/'config.json',dict(version='CS217-Traffic-300-rc1',status='pending_review',api_enabled=False,as_of='2026-11-10',configs=CONFIGS,groups=CATS,sources=SOURCES))
    print(len(draft),len(set(x['case'] for x in draft if x['case'])))
if __name__=='__main__':
    build()
