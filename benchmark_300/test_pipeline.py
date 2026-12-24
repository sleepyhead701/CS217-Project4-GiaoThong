import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from jsonschema import Draft202012Validator as Validator
from contract import (calculation,blank,convert,request,parse,InvalidReply,hybrid_schema,
                      direct_schema,canonical,repair,CONFIG,HERE)
from engine import Engine
from journal import Journal,Stop,POLICY
from pipeline import permitted,scripts,KaggleTransport
from evaluate import assess
from replay import replay

Q='Ngày 12/06/2026 tôi lái ô tô vượt đèn đỏ, có cần xác nhận thêm không?'
ITEM=dict(id='mock',question=Q,follow_up='Không gây tai nạn.')
def response(t):
    return dict(http=200,input=1234,output=340,raw=json.dumps(t,ensure_ascii=False))

class Fake:
    def __init__(self,*outcomes):
        self.responses=list(outcomes)
        self.sent=[]
        self.remaining_usd=9.5
    def remaining(self):
        return self.remaining_usd,90.
    def send(self,body):
        self.sent.append(body)
        r=self.responses.pop(0)
        if isinstance(r,Exception):raise r
        return r

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.e=Engine()
    def test_guard(self):
        self.assertFalse(CONFIG['api_enabled'])
        self.assertFalse(POLICY['live_authorized'])
        with self.assertRaises(Stop):KaggleTransport()
        self.assertEqual(sum(1+bool(t['follow_up']) for t in scripts()),330)
    def test_schema(self):
        for k in ('gemini','gpt','hybrid_gpt','hybrid_gemini'):
            b=request(self.e,k,Q)
            self.assertEqual(b['response_format']['type'],'json_schema')
            s=b['response_format']['json_schema']['schema']
            Validator.check_schema(s)
            self.assertEqual(b['messages'][-1]['content'],Q)
            self.assertNotIn('VN001',str(b))
        v=Validator(direct_schema())
        self.assertFalse(v.is_valid(dict(blank('clarify'),missing=['mô tả tự do'])))
        self.assertTrue(v.is_valid(dict(blank('clarify'),missing=['tai_nan'])))
        h=Validator(hybrid_schema(self.e,Q))
        raw=dict(status='single',matches=[dict(case_id='OT06',quote=Q)],
                 facts=[dict(key='event_date',value='2026-06-12',quote='12/06/2026')],uncertain_facts=['tai_nan'])
        self.assertTrue(h.is_valid(raw))
        raw['facts'].append(dict(key='vehicle',value='general',quote='ô tô'))
        self.assertFalse(h.is_valid(raw))
        raw['facts'].pop()
        raw['matches'][0]['quote']='tên hành vi trong danh mục'
        self.assertFalse(h.is_valid(raw))
        with self.assertRaises(InvalidReply):convert(self.e,'hybrid_gpt',Q,json.dumps(raw))
    def test_followup_measurement(self):
        from types import SimpleNamespace
        from journal import followup
        a=SimpleNamespace(trace=[])
        value='Nồng độ cồn trong hơi thở là 0,3 mg/l.'
        self.assertEqual(calculation(followup('Tôi lái ô tô có nồng độ cồn.',value),a,None),{'breath_mg_l':0.3})
        self.assertIsNone(calculation(followup(value,'Tôi lái ô tô.'),a,None))
    def test_date_and_evidence(self):
        raw=dict(status='single',matches=[dict(case_id='OT06',quote=Q)],
                 facts=[dict(key='event_date',value='12/06/2026',quote='12/06/2026')],uncertain_facts=['tai_nan'])
        self.assertEqual(repair(raw,Q)['facts'][0]['value'],'2026-06-12')
        for wrong in ['06/12/2026','31/02/2026','2026-11-02']:
            raw['facts'][0]['value']=wrong
            with self.assertRaises(InvalidReply):convert(self.e,'hybrid_gpt',Q,json.dumps(raw))
    def test_all_gold_representable(self):
        # Static type validation only. No prediction or tuning on the 300 questions.
        v=Validator(direct_schema())
        for t in json.loads((HERE/'dataset/gold.json').read_text('utf8')):
            for a in t['expected']:v.validate(a)
    def test_hybrid_multiple(self):
        q='Tôi vừa vượt đèn đỏ vừa vượt tốc độ, hỏi cả hai lỗi.'
        obj=dict(status='multiple',matches=[],facts=[],uncertain_facts=[])
        for k in ('hybrid_gemini','hybrid_gpt'):
            self.assertEqual(convert(self.e,k,q,json.dumps(obj)),blank('multiple'))
    def test_bad_duplicate(self):
        f=dict(key='vehicle',value='oto',quote='ô tô')
        with self.assertRaises(InvalidReply):
            repair(dict(facts=[f,f],matches=[],uncertain_facts=[]),Q)
    def test_preserve_wrong_predictions(self):
        for k in ('gemini','gpt'):
            wrong=dict(blank('no_data'),missing=['not_a_code'])
            self.assertEqual(convert(self.e,k,Q,json.dumps(wrong)),wrong)
            self.assertTrue(assess({'expected':[blank('no_data')]},[wrong]))
        for raw in ['{"x":1,"x":2}','[]','{"s":NaN}','x']:
            with self.assertRaises(InvalidReply):parse(raw)
    def test_citation(self):
        d=dict(blank('answer'),citations=['Điểm a khoản 1 Điều 6 Nghị định 168/2024/NĐ-CP'])
        self.assertEqual(canonical(d)['citations'],['Điểm a khoản 1 Điều 6 NĐ168'])
    def test_rules_path(self):
        r=convert(self.e,'rules','Ngày 04/06/2026 tôi lái ô tô chạy 83 km/h nơi giới hạn 70 km/h và không gây tai nạn.')
        self.assertEqual(r['calculation'],{'delta_kmh':13})
        self.assertEqual(r['status'],'answer')
    @unittest.skipUnless((HERE.parent.parent/'pilot20_rc1/records.json').exists(),'Local pilot archive unavailable')
    def test_replay(self):
        rows=replay()
        self.assertEqual(len(rows),20)
        self.assertEqual(sum(x['after']=='pass' for x in rows),10)
        self.assertTrue(all(x['after']==x['before'] for x in rows if x['before']!='invalid'))

class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'run.db'
        self.j=Journal(self.path,'rc2')
        self.addCleanup(lambda:self.j.close())
        fast=patch.dict(POLICY,backoff_s=0)
        fast.start()
        self.addCleanup(fast.stop)
    def ask(self,t,item=ITEM):
        return self.j.scenario(None,'gpt',item,t)
    def reopen(self):
        self.j.close()
        self.j=Journal(self.path,'rc2')
    def test_follow_up(self):
        t=Fake(response(dict(blank('clarify'),missing=['tai_nan'])),response(blank('no_data')))
        r=self.ask(t)
        self.assertEqual(len(r['turns']),2)
        self.assertNotIn(ITEM['follow_up'],str(t.sent[0]))
        self.assertIn(ITEM['follow_up'],str(t.sent[1]))
        self.reopen()
        self.assertEqual(self.ask(t),r)
        self.assertEqual(len(t.sent),2)
    def test_first_valid_no_selection(self):
        t=Fake(response(blank('no_data')))
        self.ask(t)
        self.ask(t)
        self.assertEqual(len(t.sent),1)
        with self.assertRaises(Stop):self.ask(t,dict(ITEM,question='new query'))
    def test_resume_raw(self):
        t=Fake(response(blank('no_data')))
        with patch.object(self.j,'decode',side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):self.ask(t)
        self.reopen()
        self.assertEqual(len(self.ask(t)['turns']),1)
        self.assertEqual(len(t.sent),1)
    def test_transient(self):
        t=Fake({'http':429},response(blank('excluded')))
        self.assertEqual(len(self.ask(t)['turns']),1)
        self.assertEqual(len(t.sent),2)
    def test_malformed_capped(self):
        t=Fake(response({}),response([]))
        self.assertIn('error',self.ask(t))
        self.reopen()
        self.assertIn('error',self.ask(t))
        self.assertEqual(len(t.sent),2)
    def test_ambiguous_timeout_blocks_restart(self):
        t=Fake(TimeoutError())
        with self.assertRaises(TimeoutError):self.ask(t)
        self.reopen()
        with self.assertRaises(Stop):self.ask(t)
        with self.assertRaises(Stop):self.ask(t,dict(ITEM,id='other'))
        self.assertEqual(len(t.sent),1)
    def test_quota(self):
        t=Fake()
        for q in [2.0,float('nan'),-1]:
            t.remaining_usd=q
            with self.assertRaises(Stop):self.ask(t)
        t.remaining_usd=9.
        for field in ('cap_usd','max_calls'):
            with patch.dict(POLICY,{field:0}):
                with self.assertRaises(Stop):self.ask(t)
        self.assertFalse(t.sent)
    def test_cumulative_budget(self):
        t=Fake(response(blank('no_data')))
        self.ask(t)
        row=self.j.history('gpt/mock/1')[0]
        self.assertGreater(row['token_usd'],0)
        self.assertEqual(row['quota_delta'],0)
        self.reopen()
        from journal import reserve
        cap=reserve(t.sent[0])+row['charge']/2
        with patch.dict(POLICY,cap_usd=cap):
            with self.assertRaisesRegex(Stop,'Run cap'):self.ask(t,dict(ITEM,id='next'))
        self.assertEqual(len(t.sent),1)
    def test_unreadable_usage(self):
        t=Fake(dict(response(blank('no_data')),input=None))
        with self.assertRaises(Stop):self.ask(t)
        self.reopen()
        with self.assertRaises(Stop):self.ask(t)
        self.assertEqual(len(t.sent),1)
    def test_bad_config(self):
        t=Fake({'http':400})
        with self.assertRaises(Stop):self.ask(t)
        self.assertEqual(len(t.sent),1)
    def test_abnormal_quota_change(self):
        t=Fake(response(blank('no_data')))
        with patch.object(t,'remaining',side_effect=[(9,100),(8,99)]):
            with self.assertRaises(Stop):self.ask(t)
        self.reopen()
        with self.assertRaises(Stop):self.ask(t)
        row=self.j.history('gpt/mock/1')[0]
        self.assertEqual(row['quota_delta'],1)
        self.assertEqual(json.loads(row['quota_before']),[9,100])
        self.assertEqual(json.loads(row['quota_after']),[8,99])
        self.assertEqual(len(t.sent),1)
    def test_drift(self):
        with self.assertRaises(Stop):Journal(self.path,'changed')

if __name__=='__main__':
    unittest.main()
