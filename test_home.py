import unittest, json, zipfile
from analyze_home import analyse_rounds, snapshot, DIR, read, FAST, SHARE, grams
from datetime import datetime

def testrow(seq,drop=False,lag=5):
    arms={}
    for group in 'LA':
        slots=[dict(rank=i+1,kind='video',owner=str(i+100*(group=='A')),bv=f'{group}{seq}_{i}',title='电影推荐') for i in range(12)]
        if seq==2:
            if group=='A':
                slots[0]['bv']='L2_0'
                slots[1]['bv']='A1_1'
            else:
                slots[2]['owner']='0'
                slots[3]['owner']='0'
                slots[4]={'rank':5,'kind':'ad'}
                slots[10]['owner']='new'
        arms[group]=dict(time=f'2026-12-20T13:{(seq-1)*15:02}:00+08:00' if group=='A' else f'2026-12-20T13:{(seq-1)*15+lag//60:02}:{lag%60:02}+08:00',slots=slots)
    return dict(origin='LIVE_HOME',seq=seq,verified=not drop,scheduled=arms['A']['time'],arms=arms)

class TestHome(unittest.TestCase):
    def test_exposure_not_unique_and_ad_skipped(self):
        rows,_=analyse_rounds([testrow(1),testrow(2)])
        self.assertIsNone(rows[0]['A']['metrics'])
        self.assertEqual(rows[1]['L']['metrics']['author'],.9)
        self.assertEqual(rows[1]['L']['metrics']['video'],0)
        self.assertEqual(rows[1]['A']['metrics']['video'],.1)
        self.assertEqual(rows[1]['L']['grid'][4],'a')
        self.assertEqual(rows[1]['L']['grid'][10],'t')
        self.assertAlmostEqual(rows[1]['jaccard'],1/19)
    def test_no_bridging(self):
        for bad in [testrow(2,True),testrow(2,lag=61)]:
            rows,_=analyse_rounds([testrow(1),bad,testrow(3)])
            self.assertFalse(rows[1]['valid'])
            self.assertIsNone(rows[2]['L']['metrics'])
    def test_no_cross_title(self):
        self.assertEqual(grams([{'title':'甲乙'},{'title':'丙丁 B2B'}]),{'甲乙','丙丁','b2','2b'})
    def test_dedup_and_interval(self):
        s=snapshot()
        main=read(DIR/'plan.json')['times']
        extra=read(FAST/'plan.json')['times']
        self.assertEqual(len(set(main+extra)),43)
        self.assertEqual(len(set(s['fast']['times'])&set(s['times'])),14)
        self.assertEqual(s['overall']['slots'],sum(len(a[g]['grid']) for a in s['rounds'][:3]+s['fast']['rounds'] for g in 'LA'))
        self.assertEqual(s['overall']['n'],len(s['rounds'])+s['overall']['extra'])
        self.assertTrue(all(set(g['grid'])<=set('avtcbxr') for r in s['rounds'] for g in [r['L'],r['A']]))
    def test_display_no_identifiers(self):
        data=json.dumps(snapshot(),ensure_ascii=False).lower()
        for k in ['sessdata','bili_jct','buvid','"bv"','bvid','"owner"','"title"','"mid"','"pid"']:
            self.assertNotIn(k,data)
    def test_live_matches_raw(self):
        d=snapshot()
        for r in d['rounds']:
            src=read(DIR/('round_%02d.json'%r['seq']))
            for g,a in src['arms'].items():
                self.assertEqual(r[g]['n'],sum(x['kind']=='video' for x in a['slots']))
                self.assertEqual(r[g]['ads'],sum(x['kind']=='ad' for x in a['slots']))
        self.assertEqual(len(d['search']),8)
        ai=next(s for s in d['search'] if s['name']=='AI取代工作')
        self.assertEqual([p['L']['N'] for p in ai['pairs']],[7,7,7,6])
        self.assertTrue(all(p['A']['U']==5 and not p['A']['ok'] for p in ai['pairs']))
if __name__=='__main__':unittest.main()

