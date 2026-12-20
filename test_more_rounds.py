import sys
sys.dont_write_bytecode=True
import unittest
from collect_more_rounds import make_plan
from analyze_more_rounds import assess_many, evidence_key
from screen_v2 import cell_metrics

def m(**counts):return cell_metrics(counts)

class MoreRoundTests(unittest.TestCase):
    def test_fixed_64_requests_and_pairing(self):
        p=make_plan(); self.assertEqual(len(p),64)
        self.assertEqual(len({(x['round'],x['word'],x['arm']) for x in p}),64)
        self.assertTrue(all(3<=x['delay_after']<=5 for x in p))
        for i in range(0,64,2):
            a,b=p[i:i+2]; self.assertEqual((a['round'],a['word']),(b['round'],b['word']))
            self.assertEqual([a['arm'],b['arm']],['A','L'] if a['round']%2 else ['L','A'])
    def test_all_four_required(self):
        with self.assertRaises(ValueError):assess_many([m(N=18,M=2)]*3,[m(N=18,M=2)]*3)
    def test_three_positive_rounds_do_not_become_four(self):
        a=[m(P=7,N=7,M=6)]*4; l=[m(N=18,M=2)]*3+[m(N=12,P=6,M=2)]
        r=assess_many(a,l)
        self.assertEqual(r['n_single_side_L_rounds'],3); self.assertFalse(r['repeated_signal'])
    def test_one_invalid_round_not_dropped(self):
        a=[m(P=7,N=7,M=6)]*4; l=[m(N=18,M=2)]*3+[m(M=20)]
        r=assess_many(a,l)
        self.assertEqual(r['n_valid_L_rounds'],3); self.assertEqual(r['status'],'至少一轮资料不足')
    def test_valid_four_same_side_can_pass(self):
        r=assess_many([m(P=7,N=7,M=6)]*4,[m(N=18,M=2)]*4)
        self.assertTrue(r['repeated_signal']); self.assertTrue(r['more_one_sided_than_anon'])
    def test_same_baseline_not_account_specific(self):
        r=assess_many([m(N=19,M=1)]*4,[m(N=18,M=2)]*4)
        self.assertTrue(r['repeated_signal']); self.assertFalse(r['more_one_sided_than_anon'])
    def test_reuse_requires_every_evidence_field(self):
        r={'topic':'婚姻','title':'title','description':'desc','tags':'tag','content_type_raw':'video'}
        self.assertEqual(evidence_key(r),evidence_key(dict(r)))
        for k in r:self.assertNotEqual(evidence_key(r),evidence_key(dict(r,**{k:r[k]+'changed'})))

if __name__=='__main__':unittest.main()
