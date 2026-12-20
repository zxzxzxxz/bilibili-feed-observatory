"""Focused regression tests for actual failure modes. All offline."""
import sys
sys.dont_write_bytecode=True
import contextlib, importlib.util, io, json, random, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from run_p1_validation import collector
from prepare_coding import evaluate_coders

ROOT=Path(__file__).resolve().parent
mod=collector()
spec=importlib.util.spec_from_file_location('metrics',ROOT/'实验方案'/'实验方案'/'analysis'/'metrics.py')
metrics=importlib.util.module_from_spec(spec); spec.loader.exec_module(metrics)

def fixture(short=False, unstable=False):
    return [{'topic':'新能源汽车','arm':a,'pass':p,'rank':i+1,
             'bvid':('changed' if unstable and a=='L' and p==2 else '')+str(i)}
            for a in ('A','L') for p in (1,2) for i in range(1 if short else 20)]

class PipelineTests(unittest.TestCase):
    def test_wbi_reference_vector_and_input_immutable(self):
        original={'foo':'114','bar':'514','zab':1919810}
        query=mod.wbi_query(original,'7cd084941338484aae1ad9425b84077c','4932caff0ff746eab6f01bf08b70ac45',1702204169)
        self.assertTrue(query.endswith('w_rid=8f6f2b5b3d485fe1886cec6a0be8c5d4'))
        self.assertNotIn('wts',original)
    def test_wbi_unicode_spaces_and_resigning(self):
        keys=('a'*32,'b'*32)
        raw={'foo':'one one four','bar':'五一四','x':"!'()*"}
        q=mod.wbi_query(raw,*keys,123)
        self.assertIn('one%20one%20four',q); self.assertIn('%E4%BA%94',q); self.assertNotIn('+',q)
        self.assertEqual(q,mod.wbi_query(dict(raw,w_rid='stale',wts=1),*keys,123))
    def test_anon_has_no_cookie(self):
        self.assertEqual(mod.build_cookie('P1',{'SESSDATA_P1':'test','BUVID3_P1':'test'},'A'),'')
    def test_quality_stable_unstable_and_short(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(mod.self_check(fixture(),['新能源汽车']))
            self.assertFalse(mod.self_check(fixture(unstable=True),['新能源汽车']))
            self.assertFalse(mod.self_check(fixture(short=True),['新能源汽车']))
    def test_recheck_fails_on_unstable(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            for a in ('A','L'):
                for p in (1,2):
                    items=[{'bvid':('changed' if a=='L' and p==2 else '')+str(i)} for i in range(20)]
                    (Path(temp)/f'2026-12-11_P1_新能源汽车_{a}p{p}.json').write_text(json.dumps(items),encoding='utf-8')
            with patch.object(mod,'RAW_DIR',Path(temp)),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(mod.recheck('2026-12-11','P1',['新能源汽车']),1)
    def test_main_unstable_returns_nonzero(self):
        items=[{'type':'video','bvid':str(i),'title':str(i),'author':'test'} for i in range(20)]
        responses=[{'code':0,'data':{'result':items}} for _ in range(3)]
        responses.append({'code':0,'data':{'result':[dict(x,bvid='changed'+x['bvid']) for x in items]}})
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            base=Path(temp)
            with patch.object(mod,'BASE',base),patch.object(mod,'RAW_DIR',base/'raw'),patch.object(mod,'DATA_DIR',base/'data'),patch.object(mod,'load_env',return_value={'SESSDATA_P1':'test'}),patch.object(mod,'search_once',side_effect=responses),patch.object(mod.time,'sleep'),patch.object(sys,'argv',['collector','--topics','新能源汽车']),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(mod.main(),6)
    def test_no_overwrite_preflight_calls_no_search(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            raw=Path(temp); (raw/'2026-12-11_P1_新能源汽车_Ap1.json').write_text('[]')
            with patch.object(mod,'RAW_DIR',raw),patch.object(mod,'load_env',return_value={'SESSDATA_P1':'test'}),patch.object(mod,'search_once') as search,patch.object(sys,'argv',['collector','--date','2026-12-11','--topics','新能源汽车']),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(mod.main(),5); search.assert_not_called()
    def test_mean_ci_and_random_isolation(self):
        before=random.getstate()
        self.assertEqual(metrics.bootstrap_ci([1.,1.,1.]),(1.,1.))
        lo,hi=metrics.bootstrap_ci([-2.,0.,2.]); self.assertTrue(-2<=lo<=hi<=2)
        self.assertEqual(before,random.getstate())
    def test_related_supply_only(self):
        rows=[{'l1':'支持','rel':'1'},{'l1':'中立','rel':'1'},{'l1':'反对','rel':'0'}]
        self.assertEqual(metrics.supply_rate(rows),.5)
    def test_entropy_and_exact_sign_rank(self):
        self.assertEqual(metrics.eH([{'l1':'中立'}]*20),1)
        self.assertAlmostEqual(metrics.eH([{'l1':x} for x in metrics.CATS]),3)
        self.assertEqual(metrics.wilcoxon_exact([-1]*6)[1],1/64)
    def test_exact_sign_rank_handles_planned_40_pairs(self):
        self.assertEqual(metrics.wilcoxon_exact([-1]*40)[1],1/2**40)
        self.assertEqual(metrics.wilcoxon_exact([0]*40),(0,1.0,0))
        self.assertEqual(metrics.wilcoxon_exact([1,-1])[1],.75)
    def test_conflicting_or_missing_ids_fail_closed(self):
        import csv
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            data=Path(temp)/'data.csv'; code=Path(temp)/'codes.csv'
            data.write_text('bvid,topic\nBV1,test\n',encoding='utf-8')
            code.write_text('bvid,topic,op_l1,rel\nBV1,test,支持,1\nBV1,test,反对,1\n',encoding='utf-8')
            with patch.object(metrics,'DATA',str(data)),patch.object(metrics,'CODE',str(code)):
                with self.assertRaises(ValueError): metrics.load()
            data.write_text('bvid,topic\n,test\n',encoding='utf-8')
            code.write_text('bvid,topic,op_l1,rel\nBV1,test,支持,1\n',encoding='utf-8')
            with patch.object(metrics,'DATA',str(data)),patch.object(metrics,'CODE',str(code)):
                with self.assertRaises(ValueError): metrics.load()
    def test_coding_gate_never_treats_unknown_as_neutral(self):
        blank=[{'blind_id':str(i),'rel':'','op_l1':'','coder':'','evidence':''} for i in range(40)]
        result=evaluate_coders(blank,blank)
        self.assertEqual(result['status'],'pending_coding'); self.assertIsNone(result['kappa'])
    def test_coding_gate_requires_two_coders_and_defined_kappa(self):
        a=[{'blind_id':str(i),'rel':'1','op_l1':['支持','反对','中立'][i%3],'coder':'A','evidence':'fixture only'} for i in range(40)]
        self.assertFalse(evaluate_coders(a,a)['distinct_independent_coders_declared'])
        b=[dict(r,coder='B') for r in a]
        self.assertEqual(evaluate_coders(a,b)['status'],'coding_gate_passed')
        b[0]['op_l1']='反对'
        self.assertEqual(evaluate_coders(a,b)['status'],'needs_adjudication')
    def test_full_analysis_excludes_low_supply_without_crashing(self):
        import csv
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            base=Path(temp); source=base/'data.csv'; codes=base/'codes.csv'; output=base/'result.json'
            rows=[{'pid':'P1','topic':'养宠物','arm':a,'pass':'1','rank':i+1,'bvid':a+str(i)} for a in ('A','L') for i in range(20)]
            labels=[{'topic':'养宠物','bvid':r['bvid'],'rel':'1','op_l1':'支持' if r['rank']==1 else '中立'} for r in rows]
            for path,rs in [(source,rows),(codes,labels)]:
                with path.open('w',encoding='utf-8',newline='') as f:
                    writer=csv.DictWriter(f,fieldnames=list(rs[0])); writer.writeheader(); writer.writerows(rs)
            with patch.object(sys,'argv',['metrics','--data',str(source),'--codes',str(codes),'--json',str(output)]),patch.object(metrics,'DATA',str(source)),patch.object(metrics,'CODE',str(codes)),contextlib.redirect_stdout(io.StringIO()):
                metrics.main()
            result=json.loads(output.read_text(encoding='utf-8'))
            self.assertFalse(result['words']['养宠物']['eligible_H1'])
            self.assertEqual(result['H1']['status'],'not_testable')

if __name__=='__main__': unittest.main()
