"""Offline, read-only scoring of RC2 official predictions. Only publish complete runs."""
from pathlib import Path
from collections import Counter
import json, sqlite3, csv, os
from official_paths import OUT,ROOT,RELEASE,save
from release_lock import verify,digest
from evaluate import score,unique

LABELS={'rules':'Hệ luật','gemini':'Gemini 3 Flash Preview','gpt':'GPT-5.4 nano',
        'hybrid_gemini':'Hybrid Gemini','hybrid_gpt':'Hybrid GPT'}
NAMES={'sanction':'Hành vi và chế tài','citations':'Căn cứ','followup':'Hội thoại',
       'premature':'Kết luận sớm ↓','calculation':'Đại lượng và đơn vị'}
def read(p):
    return json.loads(p.read_text('utf8'),object_pairs_hook=unique)
def predictions(p):
    return [json.loads(line,object_pairs_hook=unique) for line in p.read_text('utf8').splitlines()]
def fmt(pair):
    return f'{pair[0]}/{pair[1]}'
def pct(s):
    return f"{s['strict_accuracy']*100:.2f}%".replace('.',',')
def score_outputs():
    if verify()!=RELEASE:raise RuntimeError('RC2 mismatch')
    start=read(OUT/'start.json')
    status=read(OUT/'status.json')
    if start['release']!=RELEASE:raise RuntimeError('Release mismatch')
    gold=read(ROOT/'dataset/gold.json')
    questions={q['id']:q['question'] for q in predictions(ROOT/'dataset/questions.jsonl')}
    db=sqlite3.connect((OUT/'calls.sqlite').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    calls=[dict(r) for r in db.execute('SELECT * FROM calls ORDER BY rowid')]
    db.close()
    summary={}
    outputs={}
    for key,name in LABELS.items():
        path=OUT/(key+'.jsonl')
        if not path.exists():continue
        rows=predictions(path)
        if len(rows)!=300 or {x['id'] for x in rows}!=set(questions):
            raise ValueError('Incomplete '+key)
        outputs[key]={x['id']:x for x in rows}
        s=score(rows,gold)
        paid=[x for x in calls if x['job'].startswith(key+'/')]
        s.update(name=name,sha256=digest(path),calls=len(paid),attempt2=sum(x['attempt']==2 for x in paid),
                 http=dict(Counter(x['status'] for x in paid)),token_reference_usd=sum(x['token_usd'] or 0 for x in paid))
        if key!='rules':
            done={r['job']:json.loads(r['turn']) for r in paid if r['state']=='done'}
            for row in rows:
                for i,turn in enumerate(row['turns'],1):
                    if done.pop(f"{key}/{row['id']}/{i}")!=turn:raise ValueError('Turn mismatch')
            if done:raise ValueError('Unexpected extra predictions')
        summary[key]=s
        print(key,s['passed'],s['technical_errors'],s['calls'],s['http'])
    if len(summary)!=5 or status['status']!='finished':
        print('Incomplete, no official export')
        return
    if len(calls)!=status['calls'] or any(r['state'] in ('pending','blocked','stored') for r in calls):
        raise RuntimeError('Unsettled ledger')
    if abs(sum(x['token_usd'] or 0 for x in calls)-status['token_usd'])>1e-7:
        raise ValueError('Ledger mismatch')
    target=ROOT/'results_rc2'
    target.mkdir(exist_ok=True)
    for k,s in summary.items():
        save(target/(k+'_scores.json'),s)
        (target/(k+'.jsonl')).write_bytes((OUT/(k+'.jsonl')).read_bytes())
        s.pop('details')
    with (target/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['ID','Nhóm','Câu hỏi','Lời bổ sung']+list(LABELS.values()))
        by_key={k:{d['id']:d for d in read(target/(k+'_scores.json'))['details']} for k in LABELS}
        for item in gold:
            i=item['id']
            w.writerow([i,item['category'],questions[i],item['follow_up']]+[
                'Đạt' if by_key[k][i]['passed'] else ', '.join(by_key[k][i]['errors']) for k in LABELS])
    balance=read(OUT/'final_quota.json') if (OUT/'final_quota.json').exists() else status
    debit={k:round(start['balance'][k]['remaining']-balance['balance'][k]['remaining'],8)
           for k in start['balance'] if start['balance'][k]['refill'][:10]==balance['balance'][k]['refill'][:10]}
    spend=max(debit.values())
    from gemini_codes import ACTIONS
    save(target/'gemini_labels.json',ACTIONS)
    save(target/'summary.json',dict(release=RELEASE,models=start['models'],started=start['utc'],
         finished=status['utc'],calls=len(calls),observed_change_usd=debit,quota_usd=spend,
         quota_cap_usd=10.0,configs=summary))
    errors=sum(s['technical_errors'] for s in summary.values())
    if spend>10 or len(calls)>1650:raise RuntimeError('Check cap')
    technical=Counter((r['job'].split('/')[0],r['status']) for r in calls if r['status']!=200)
    retries=sum(r['attempt']==2 for r in calls)
    report=['# CS217 Traffic 300 · Kết quả RC2','',
      'Năm cấu hình cùng làm 300 tình huống, trong đó có 30 kịch bản hỏi lại. Mỗi tình huống được một điểm khi mọi trường và mọi lượt đều khớp. Lỗi kỹ thuật nhận 0 điểm. Không dùng RAG.',
      '',f'Đã xử lý 1.500 lượt đánh giá trên 300 tình huống. Có {errors} lỗi kỹ thuật sau khi hết lượt thử.',
      '', '| Cấu hình | Đúng / 300 | Tỷ lệ | Lỗi kỹ thuật | Yêu cầu Kaggle | Trung vị giây |',
      '|---|---:|---:|---:|---:|---:|']
    for key,s in sorted(summary.items(),key=lambda x:-x[1]['passed']):
        report.append(f"| {s['name']} | {s['passed']}/300 | {pct(s)} | {s['technical_errors']} | {s['calls']} | {s['median_s']:.3f} |")
    report+=['','## Nhận xét','',
        '- Hybrid Gemini đứng đầu với 177/300 câu, hơn Hybrid GPT 78 câu và hơn hệ luật 92 câu. Trong 123 câu chưa đạt của Hybrid Gemini, 65 câu thuộc nhóm tra cứu và 21 câu thuộc nhóm đời thường.',
        '- Gemini độc lập khớp đại lượng và đơn vị ở 58/59 tình huống có phép tính. Trên 250 tình huống cần kết luận, mô hình chỉ khớp đầy đủ tập căn cứ ở 2 câu. Điểm nghiêm ngặt yêu cầu đúng đồng thời cả nội dung và căn cứ.',
        '- GPT-5.4 nano chọn hỏi thêm ngay lượt đầu ở 236/300 câu, trong khi bộ đề chỉ có 30 tình huống cần hỏi thêm. Trường thông tin còn thiếu sai ở 278 câu. Đây là kết quả với cách đặt câu và định dạng đầu ra của đợt này.',
        '- Bộ đề có 300 tình huống, bao phủ 173 mã hành vi. Các điểm số chỉ phản ánh bộ đề và tiêu chí RC2.']
    for title,attr,labels in [('Kết quả từng nhóm','groups',summary['rules']['groups']),('Chỉ số phụ','metrics',NAMES)]:
        report+=['','## '+title,'','| Chỉ số | '+' | '.join(LABELS.values())+' |','|---|'+ '---:|'*5]
        for n in labels:
            report.append('| '+NAMES.get(n,n)+' | '+' | '.join(fmt(s[attr][n]) for s in summary.values())+' |')
    report+=['','Kết luận sớm càng ít càng tốt. Thời gian đo ở hệ luật là thời gian xử lý trên máy. Với API, thời gian cộng các lần gửi của tình huống, không gồm đọc quota hay chờ thử lại.',
        '','## Chi phí và khả năng kiểm tra lại','',
        f'Đã gửi {len(calls)} yêu cầu suy luận. Quota tài khoản giảm {spend:.8f} USD quy đổi. Dùng chênh lệch số dư, không cộng hạn mức ngày và tháng. Trần 10 USD áp dụng cho mức giảm quota Kaggle theo số dư thực tế. Chi phí lý thuyết theo token chỉ dùng để tham khảo.',
        '', f'Trong đó có {retries} lần thử lại và {sum(technical.values())} phản hồi HTTP khác 200. Mỗi lượt tối đa hai lần gửi. Tất cả yêu cầu bị từ chối vẫn tính vào số lần gửi. Số dư ban đầu có dao động, nên chênh lệch tài khoản chỉ là số quan sát được.',
        '', '## Khác biệt khi chạy thực tế',
        '', '- Gemini độc lập bị từ chối hai lần ở VN001 vì schema quá phức tạp. Giữ VN001 trong mẫu số và chấm 0. Từ VN002, dùng bảng mã 001–300 tương ứng một-một với nhãn hành vi trong danh sách gốc. Trả lại nhãn đầy đủ trước khi chấm. Các mã này không chứa đáp án. GPT độc lập nhận nhãn đầy đủ trực tiếp trong schema. Khác biệt về cách trình bày có thể ảnh hưởng so sánh, vì vậy kết quả đánh giá từng cấu hình cụ thể.',
        '- Đối với Hybrid, ký tự xuống dòng trong giá trị cho phép của trường trích dẫn được thay bằng dấu cách sau khi Kaggle từ chối lượt bổ sung VN024 của Hybrid GPT. Tin nhắn của người hỏi giữ nguyên. Bộ kiểm tra RC2 đã chuẩn hóa khoảng trắng.',
        '- Bản ghi bị lỗi sau khi hết lần thử được tính 0. Cần đọc kèm số lỗi kỹ thuật khi so sánh. Không dùng pilot hoặc các yêu cầu thử lại làm câu mới. Không có lượt nào được thử lại vì điểm thấp.',
        '', '## Thống kê gửi yêu cầu',
        '', '| Cấu hình | Số lần gửi | Thử lại | HTTP 200 | HTTP khác 200 |',
        '|---|---:|---:|---:|---:|',
        *[f"| {s['name']} | {s['calls']} | {s['attempt2']} | {s['http'].get(200,0)} | {s['calls']-s['http'].get(200,0)} |" for s in summary.values()],
        '', 'Có thể chấm lại toàn bộ bằng `python -B -X utf8 verify_results.py` trong thư mục `benchmark_300`. Lệnh đọc kết quả đã lưu, không gọi API.',
        '', 'Mã khóa RC2 là `'+RELEASE+'`. Xem [tổng hợp](summary.json), [từng tình huống](comparison.csv) và [quy tắc chấm](../protocol.md). Mỗi cấu hình có tệp dự đoán JSONL và kết quả chấm JSON kèm mã băm.']
    (target/'REPORT.md').write_text('\n'.join(report)+'\n','utf8',newline='\n')
if __name__=='__main__':score_outputs()
