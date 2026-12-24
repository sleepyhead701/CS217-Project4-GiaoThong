import unittest
from datetime import date
from knowledge import SNAPSHOT
from traffic_engine_v3 import EvidenceEngine, reviewed_analysis
from traffic_evidence_v3 import MANUAL
from llm import validate_analysis, LLMError

class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.e=EvidenceEngine()
    def check_q(self,q,**supplied):
        return self.e.answer(q,{'event_date':SNAPSHOT,**supplied})
    def test_catalog(self):
        for rule in MANUAL:
            for code in rule.codes:
                self.assertIn('confirm:'+code+':1',self.e.facts)
                self.assertTrue(rule.required)
    def test_evidence(self):
        for q,code in [
          ('Tôi lái ô tô lùi xe trên đường một chiều, không gây tai nạn.','GT-6-4-E'),
          ('Xe máy chuyên dùng lùi trên đường một chiều, không gây tai nạn.','GT-8-4-E'),
          ('Tôi lái mô tô qua dải phân cách cố định, không gây tai nạn.','GT-7-3-D'),
          ('Tôi lái ô tô đi qua dải phân cách cố định, không gây tai nạn.','GT-6-5-B')]:
            with self.subTest(q=q):
                a=self.check_q(q)
                self.assertEqual(a.status,'answer')
                self.assertEqual(a.case_ids,(code,))
                self.assertTrue(a.evidence)
                self.assertTrue(any('Dấu hiệu' in t for t in a.trace))
    def test_not_proof(self):
        for phrase in ['không lùi trên đường một chiều','định lùi trên đường một chiều',
              'chưa rõ có lùi trên đường một chiều','bị nghi lùi trên đường một chiều',
              'không hề lùi trên đường một chiều','lùi trên đường một chiều theo hiệu lệnh',
              'chạy trên đường một chiều và nhìn thấy biển cấm lùi',
              'lùi trong sân nhà gần đường một chiều','lùi trên đường một chiều và vượt đèn đỏ']:
            with self.subTest(phrase=phrase):
                self.assertNotEqual(self.check_q('Tôi lái ô tô '+phrase+', không gây tai nạn.').status,'answer')
    def test_no_accident_default_in_demo(self):
        a=self.check_q('Tôi lái ô tô lùi trên đường một chiều.')
        self.assertEqual(a.status,'clarify')
        self.assertIn('tai_nan',a.missing)
    def test_explicit_override(self):
        t='Tôi lái ô tô lùi trên đường một chiều, không gây tai nạn.'
        self.assertNotEqual(self.check_q(t,**{'confirm:GT-6-4-E:1':False}).status,'answer')
        self.assertNotEqual(self.check_q(t,vehicle='moto').status,'answer')
    def test_injection(self):
        q='Tôi lái ô tô lùi ở đường một chiều.'
        with self.assertRaises(LLMError):
            validate_analysis(dict(status='single',matches=[dict(case_id='GT-6-4-E',quote=q)],
                facts=[dict(key='confirm:GT-6-4-E:1',value=True,quote=q)],uncertain_facts=[]),q,self.e,'fixture')
    def test_speed(self):
        q='Tôi lái ô tô chạy trên cao tốc 60km/h thì có bị phạt không?'
        self.assertEqual(self.check_q(q).missing,('speed_min','speed_max'))
        self.assertEqual(self.check_q(q,speed_max=60).status,'excluded')
        self.assertEqual(self.check_q(q,speed_max=50).missing,('tai_nan',))
        self.assertEqual(self.check_q(q,speed_max=50,tai_nan=False).case_ids,('OT05',))
        self.assertEqual(self.check_q('Xe con chạy đúng 68 km/h, biển tối đa 68 km/h.').status,'excluded')
        self.assertNotEqual(self.check_q('Biển tối đa 60 km/h trên cao tốc. Tôi đi xe con.').status,'answer')
    def test_conflict(self):
        for n in (4,11,15):
            q=f'Tôi lái ô tô chạy 65 km/h nơi giới hạn 55 km/h, khai vượt {n} km/h. Không gây tai nạn.'
            self.assertEqual(self.check_q(q).status,'clarify')
    def test_report_day(self):
        q='Biên bản ngày 12/04/2021 ghi lỗi ô tô vượt đèn đỏ xảy ra cùng ngày, không gây tai nạn.'
        a=self.e.answer(q)
        self.assertEqual(a.status,'answer')
        self.assertIn('12/04/2021',a.text)
        self.assertNotEqual(self.e.answer(q.replace('xảy ra cùng ngày','không rõ ngày xảy ra')).status,'answer')
        self.assertIn('10/11/2026',self.check_q(q).text)
    def test_numeric_license(self):
        for cc,code in [(124,'GT-18-5-A'),(125,'GT-18-5-A'),(126,'GT-18-7-B')]:
            q=f'Tôi điều khiển mô tô hai bánh {cc} cm³, chưa từng có GPLX.'
            a=self.check_q(q)
            self.assertEqual((a.status,a.case_ids),('answer',(code,)))
            self.assertNotEqual(self.check_q(q.replace('chưa từng có','quên mang')).status,'answer')
    def test_denials(self):
        q='Tôi đỗ ô tô trên dốc, đã chèn bánh. Tôi có mắc lỗi không chèn bánh không?'
        self.assertEqual(self.check_q(q).status,'excluded')
        self.assertNotEqual(self.check_q(q.replace('đã chèn','quên chèn')).status,'excluded')
    def test_unchanged_user_fields(self):
        fields={'event_date':date(2026,4,8)}
        self.e.answer('Tôi lái ô tô lùi trên đường một chiều, không gây tai nạn.',fields)
        self.assertEqual(fields,{'event_date':date(2026,4,8)})

if __name__=='__main__':unittest.main()
