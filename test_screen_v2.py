import sys
sys.dont_write_bytecode=True
import unittest
from screen_v2 import cell_metrics, assess, single_side, entropy_interval, tv, load_labels

def cells(a,l1,l2=None):
    return {'A1':cell_metrics(a),'A2':cell_metrics(a),'L1':cell_metrics(l1),'L2':cell_metrics(l2 or l1)}

class ScreenTests(unittest.TestCase):
    def test_repeated_one_side_with_specific_contrast(self):
        r=assess(cells({'P':7,'N':7,'M':6},{'N':18,'M':2}))
        self.assertTrue(r['repeated_signal']); self.assertTrue(r['more_one_sided_than_anon'])
    def test_baseline_one_side_is_not_account_specific(self):
        r=assess(cells({'N':19,'M':1},{'N':18,'M':2}))
        self.assertTrue(r['repeated_signal']); self.assertFalse(r['more_one_sided_than_anon'])
    def test_opposite_rounds_are_not_repeated_signal(self):
        r=assess(cells({'P':7,'N':7,'M':6},{'N':18,'M':2},{'P':18,'M':2}))
        self.assertFalse(r['repeated_signal'])
    def test_large_composition_change_is_not_stable(self):
        r=assess(cells({'P':7,'N':7,'M':6},{'N':18,'M':2},{'N':10,'M':10}))
        self.assertAlmostEqual(r['L_TV'],.4); self.assertFalse(r['repeated_signal'])
    def test_unknown_cannot_artificially_make_one_side(self):
        m=cell_metrics({'N':10,'P':2,'M':3,'U':5})
        self.assertTrue(m['valid']); self.assertGreater(m['known_direction_share'],.8)
        self.assertFalse(single_side(m)); self.assertLess(m['robust_direction_lower'],.8)
    def test_unknown_heavy_is_insufficient(self):
        r=assess(cells({'P':7,'N':7,'M':6},{'N':6,'U':14}))
        self.assertEqual(r['status'],'资料或观点性标题不足')
    def test_few_directional_is_not_a_positive(self):
        m=cell_metrics({'N':3,'M':17})
        self.assertFalse(m['valid']); self.assertFalse(single_side(m))
    def test_entropy_boundaries(self):
        self.assertEqual(entropy_interval({'P':0,'N':0,'M':0,'U':3})[0],1)
        self.assertAlmostEqual(entropy_interval({'P':0,'N':0,'M':0,'U':3})[1],3)
        lo,hi=entropy_interval({'P':1,'N':1,'M':1,'U':0})
        self.assertAlmostEqual(lo,3); self.assertAlmostEqual(hi,3)
    def test_zero_information_is_not_zero_diversity(self):
        m=cell_metrics({})
        self.assertEqual(m['eH_interval'],[None,None]); self.assertIsNone(tv(m,m))
        self.assertFalse(single_side(m))
    def test_labels_are_complete_and_not_human_coding(self):
        labels=load_labels()
        self.assertEqual(len(labels),348)
        self.assertTrue(all(r['label_origin']=='MODEL_PRELABEL' and not r['human_reviewed'] for r in labels))

if __name__=='__main__':unittest.main()
