"""Check the grader with artificial replies only. No model calls."""
import copy
import json
import unittest
from evaluate import ROOT, score, assess, unique

G=json.loads((ROOT/'dataset/gold.json').read_text('utf8'))
def perfect():
    return [dict(id=g['id'],turns=copy.deepcopy(g['expected'])) for g in G]

class Grading(unittest.TestCase):
    def test_reference_roundtrip(self):
        r=score(perfect()[::-1],G)
        self.assertEqual((r['total'],r['passed'],r['strict_accuracy']),(300,300,1))
        self.assertEqual(r['metrics']['followup'],[30,30])
        self.assertEqual(r['metrics']['premature'][0],0)
        self.assertEqual(r['metrics']['citations'],[250,250])

    def test_missing_duplicate_unknown_and_error(self):
        rows=perfect()
        rows.pop()
        rows[0]['error']='timeout'
        r=score(rows,G)
        self.assertEqual((r['passed'],r['technical_errors']),(298,2))
        self.assertIsNone(r['total_usd'])
        for x in [rows[0],{'id':'foreign'}]:
            with self.assertRaises(ValueError):
                score(rows+[x],G)
        with self.assertRaises(ValueError):
            json.loads('{"id":"one","id":"two"}',object_pairs_hook=unique)

    def test_all_fields_required(self):
        for item in G:
            for i,turn in enumerate(item['expected']):
                for k in turn:
                    changed=copy.deepcopy(item['expected'])
                    del changed[i][k]
                    self.assertTrue(assess(item,changed), (item['id'],k))
                    changed=copy.deepcopy(item['expected'])
                    changed[i][k]=False
                    self.assertTrue(assess(item,changed), (item['id'],k))

    def test_citations(self):
        g=next(t for t in G if len(t['expected'][0]['citations'])>1)
        turns=copy.deepcopy(g['expected'])
        refs=turns[0]['citations']
        refs.reverse()
        refs[0]=refs[0].upper()
        self.assertFalse(assess(g,turns))
        refs.append(refs[0])
        self.assertTrue(assess(g,turns))
        refs[-1]='Điều không tồn tại'
        self.assertTrue(assess(g,turns))

    def test_wrong_fine_and_boundary(self):
        g=next(t for t in G if t['expected'][0]['calculation'] and t['expected'][0]['fine'])
        for key in ['fine','calculation']:
            turns=copy.deepcopy(g['expected'])
            if key=='fine':
                turns[0][key][1]+=1
            else:
                turns[0][key][next(iter(turns[0][key]))]+=0.001
            self.assertTrue(assess(g,turns))

    def test_early_answer_and_wrong_followup(self):
        rows=perfect()
        for g,r in zip(G,rows):
            if not g['follow_up']:
                continue
            self.assertTrue(assess(g,r['turns'][1:]))
            self.assertTrue(assess(g,r['turns'][:1]))
            r['turns'][0]['missing']=['unknown']
            self.assertTrue(assess(g,r['turns']))
            r['turns'][0]=r['turns'][1]
        r=score(rows,G)
        self.assertEqual(r['passed'],270)
        self.assertEqual(r['metrics']['premature'],[30,80])

    def test_no_results(self):
        r=score([],G)
        self.assertEqual((r['strict_accuracy'],r['technical_errors']),(0,300))

if __name__=='__main__':
    unittest.main()
