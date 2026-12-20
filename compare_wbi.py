"""Prespecified signed/unsigned reliability comparison. All results kept."""
import sys
sys.dont_write_bytecode=True
import collections, itertools, json, statistics, time, urllib.parse
from datetime import datetime
from pathlib import Path
from run_p1_validation import collector, dump, jac

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_signed_comparison'

def main():
    plan=[]
    for repeat in range(1,5):
        methods=['unsigned','signed'] if repeat%2 else ['signed','unsigned']
        arms=['A','L'] if repeat in (1,4) else ['L','A']
        plan.extend({'repeat':repeat,'method':method,'arm':arm} for method in methods for arm in arms)
    if (OUT/'plan.json').exists(): raise RuntimeError('Already planned; refuse selective rerun')
    dump(OUT/'plan.json',{'ts':datetime.now().astimezone().isoformat(),'word':'新能源汽车','plan':plan,'interval_seconds':3,
                         'stopping_rule':'16 searches maximum, no retry on API failures, every result retained',
                         'unchanged':['P1','keyword','totalrank','page=1','original UA','A has no cookies','no device fingerprint supplementation'],
                         'scope':'Signed request validation, not hypothesis confirmation',
                         'reference':'https://github.com/realysy/bili-apis/blob/master/docs/misc/sign/wbi.md'})
    mod=collector(); env=mod.load_env(mod.ENV_FILE)
    nav=mod.http_json('https://api.bilibili.com/x/web-interface/nav',mod.build_cookie('P1',env,'L'),timeout=8)
    data=nav.get('data') or {}
    if not data.get('isLogin'): raise RuntimeError('Login expired; no searches started')
    expected=json.loads((ROOT/'outputs'/'login'/'P1_login_status.json').read_text(encoding='utf-8'))['mid']
    if data.get('mid')!=expected: raise RuntimeError('Account identity mismatch')
    wbi=data.get('wbi_img') or {}
    keys=[Path(urllib.parse.urlparse(wbi[k]).path).stem for k in ('img_url','sub_url')]
    results=[]; failure=None
    for step,p in enumerate(plan,1):
        params=dict(search_type='video',keyword='新能源汽车',order='totalrank',page='1',duration='0',tids='0')
        query=mod.wbi_query(params,*keys) if p['method']=='signed' else urllib.parse.urlencode(params)
        start=time.monotonic()
        try:
            response=mod.http_json(mod.ENDPOINTS[0]+'?'+query,mod.build_cookie('P1',env,p['arm']),timeout=8)
            payload=response.get('data') or {}; items=payload.get('result') or []
            dump(OUT/'raw'/f'{step:02d}_{p["method"]}_{p["arm"]}{p["repeat"]}.json',
                 {'data_origin':'LIVE','ts':datetime.now().astimezone().isoformat(),**p,
                  'api_code':response.get('code'),'elapsed_seconds':time.monotonic()-start,
                  'seid':payload.get('seid'),'v_voucher_present':bool(payload.get('v_voucher')),'items':items[:20]})
            if response.get('code')!=0 or len(items)<20: raise RuntimeError('API result validation failed')
            ids=[mod.item_to_row(it,'diag','P1','SIGNED','新能源汽车',p['arm'],p['repeat'],i+1)['bvid'] for i,it in enumerate(items[:20])]
            results.append({**p,'ids':ids})
            print(f'{step}/16 {p["method"]} {p["arm"]}{p["repeat"]}:20',flush=True)
        except Exception as exc:
            failure={'step':step,**p,'error_type':type(exc).__name__}
            if hasattr(exc,'code'): failure['http_status']=exc.code
            break
        if step<len(plan): time.sleep(3)
    stats={}
    for method in ('unsigned','signed'):
        samples=[r for r in results if r['method']==method]
        pairs=[{'type':''.join(sorted([a['arm'],b['arm']])),'J':jac(a['ids'],b['ids'])}
               for a,b in itertools.combinations(samples,2)]
        stats[method]={}
        for kind in ('AA','LL','AL'):
            vals=[p['J'] for p in pairs if p['type']==kind]
            stats[method][kind]={'n':len(vals),'min':min(vals) if vals else None,
                                 'median':statistics.median(vals) if vals else None,'max':max(vals) if vals else None}
    summary={'data_origin':'LIVE','complete':len(results)==16,'searches_completed':len(results),'records':20*len(results),
             'failure':failure,'stats':stats,'claim':'只评估请求与排序稳定性，尚不能判断观点收窄或信息茧房。'}
    dump(OUT/'comparison.json',summary)
    print(json.dumps(summary,ensure_ascii=True,indent=2),flush=True)

if __name__=='__main__': main()
