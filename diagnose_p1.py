"""One fixed reliability diagnostic; no selection for a desired stance conclusion."""
import sys
sys.dont_write_bytecode=True
import collections, contextlib, io, itertools, json, statistics, time, urllib.parse
from datetime import datetime
from pathlib import Path
from run_p1_validation import collector, dump, jac

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_reliability_diagnostic'
WORD='新能源汽车'
PLAN=['A','L','L','A','L','A','A','L']

def regression():
    mod=collector()
    stable=[{'topic':WORD,'arm':arm,'pass':ps,'bvid':str(i)}
            for arm in ('A','L') for ps in (1,2) for i in range(20)]
    unstable=[dict(r,bvid=('new'+r['bvid']) if r['arm']=='L' and r['pass']==2 else r['bvid']) for r in stable]
    with contextlib.redirect_stdout(io.StringIO()):
        assert mod.self_check(stable,[WORD]) is True
        assert mod.self_check(unstable,[WORD]) is False
    return {'stable_accepted':True,'unstable_rejected':True}

def main():
    # Persist plan BEFORE any network measurement, and never overwrite a completed run.
    OUT.mkdir(parents=True,exist_ok=True)
    plan_path=OUT/'fixed_plan.json'
    if plan_path.exists(): raise RuntimeError('Diagnostic already planned; do not repeat selectively')
    dump(plan_path,{'created_at':datetime.now().astimezone().isoformat(),'word':WORD,'arms':PLAN,
                    'interval_seconds':3,'reason':'First locked keyword; investigate within-state variability',
                    'stopping_rule':'Exactly 8 requests, stop on API failure; no p-value or desired-conclusion stopping',
                    'scope':'Reliability only. Not an information-cocoon test. All returns retained.',
                    'regression':regression()})
    mod=collector(); env=mod.load_env(mod.ENV_FILE)
    cookie=mod.build_cookie('P1',env,'L')
    nav=mod.http_json('https://api.bilibili.com/x/web-interface/nav',cookie,timeout=8)
    if not (nav.get('data') or {}).get('isLogin'): raise RuntimeError('P1 session invalid')
    counts=collections.Counter(); results=[]
    for step,arm in enumerate(PLAN,1):
        counts[arm]+=1
        url=mod.ENDPOINTS[0]+'?'+urllib.parse.urlencode({'search_type':'video','keyword':WORD,'order':'totalrank','page':'1','duration':'0','tids':'0'})
        body=mod.http_json(url,mod.build_cookie('P1',env,arm),timeout=8)
        data=body.get('data') or {}; items=data.get('result') or []
        path=OUT/'raw'/f'LIVE_{step}_{arm}{counts[arm]}.json'
        dump(path,{'data_origin':'LIVE','ts':datetime.now().astimezone().isoformat(),'api_code':body.get('code'),
                   'word':WORD,'order':'totalrank','page':1,'arm':arm,'repeat':counts[arm],
                   'seid':data.get('seid'),'result_count':len(items),'items':items[:20]})
        if body.get('code')!=0 or len(items)<20: raise RuntimeError('API failed; raw response saved')
        ids=[mod.item_to_row(it,'diagnostic','P1','DIAG',WORD,arm,counts[arm],i+1)['bvid'] for i,it in enumerate(items[:20])]
        results.append({'step':step,'arm':arm,'repeat':counts[arm],'ids':ids})
        print(f'{step}/8 {arm}{counts[arm]}: 20 records',flush=True)
        if step<len(PLAN): time.sleep(3)
    pairs=[]
    for a,b in itertools.combinations(results,2):
        pairs.append({'a':f'{a["arm"]}{a["repeat"]}','b':f'{b["arm"]}{b["repeat"]}',
                      'type':''.join(sorted([a['arm'],b['arm']])),'J20':jac(a['ids'],b['ids'])})
    stats={}
    for kind in ('AA','LL','AL'):
        vals=[p['J20'] for p in pairs if p['type']==kind]
        stats[kind]={'n_pairs':len(vals),'min':min(vals),'median':statistics.median(vals),'max':max(vals)}
    passed=stats['AA']['min']==1 and stats['LL']['min']>=.8
    summary={'data_origin':'LIVE','word':WORD,'records':160,'requests':8,'stats':stats,'all_pairs':pairs,
             'quality_passed':passed,'result':'测量稳定性通过' if passed else '测量稳定性未通过；停止自动扩采，先修订测量设计',
             'cocoon_result':'不可判定：尚无观点编码和跨日持续性证据',
             'note':'全部重复均报告；各对比共享同一批请求，不视为独立样本，不报告显著性检验。'}
    dump(OUT/'LIVE_diagnostic_summary.json',summary)
    print(json.dumps(summary,ensure_ascii=True,indent=2),flush=True)

if __name__=='__main__':main()
