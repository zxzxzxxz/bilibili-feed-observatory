"""Four fixed full rounds for P1. Isolated output, no selection by result."""
import sys
sys.dont_write_bytecode=True
import hashlib, json, random, time, urllib.parse
from datetime import datetime
from pathlib import Path
from run_p1_validation import collector, dump, write_csv, WORDS

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_more_rounds_01'

def make_plan():
    rng=random.Random(2026121104); requests=[]
    for round_no in range(1,5):
        for wi,word in enumerate(WORDS):
            for arm in (('A','L') if round_no%2 else ('L','A')):
                requests.append({'step':len(requests)+1,'round':round_no,'word_index':wi,'word':word,'arm':arm,
                                 'delay_after':rng.uniform(3,5)})
    return requests

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'plan.json').exists():raise RuntimeError('This batch already planned; refuse overwrite/selective rerun')
    plan_path=ROOT/'实验方案'/'实验方案'/'单账号扩展复测计划_v2_1.md'
    plan=make_plan()
    dump(OUT/'plan.json',{'created_at':datetime.now().astimezone().isoformat(),'pid':'P1','plan':plan,
                          'rounds':4,'search_requests':64,'max_result_positions':1280,'method':'original_unsigned_wbi',
                          'plan_document_sha256':hashlib.sha256(plan_path.read_bytes()).hexdigest(),
                          'stop_rule':'64 fixed searches; stop on HTTP/API/login failure; retain all returns',
                          'same_day_only':True})
    mod=collector(); env=mod.load_env(mod.ENV_FILE)
    expected=json.loads((ROOT/'outputs'/'login'/'P1_login_status.json').read_text(encoding='utf-8'))['mid']
    def verify_login():
        nav=mod.http_json('https://api.bilibili.com/x/web-interface/nav',mod.build_cookie('P1',env,'L'),timeout=8)
        info=nav.get('data') or {}
        return bool(info.get('isLogin')) and info.get('mid')==expected
    rows=[]; completed=[]; failure=None; started=datetime.now().astimezone().isoformat()
    try:
        if not verify_login():raise RuntimeError('P1_login_invalid_or_identity_changed')
        for p in plan:
            params=dict(search_type='video',keyword=p['word'],order='totalrank',page='1',duration='0',tids='0')
            url=mod.ENDPOINTS[0]+'?'+urllib.parse.urlencode(params)
            started_request=time.monotonic(); ts=datetime.now().astimezone().isoformat()
            response=mod.http_json(url,mod.build_cookie('P1',env,p['arm']),timeout=8)
            payload=response.get('data') or {}; items=payload.get('result') or []
            dump(OUT/'raw'/f'{p["step"]:02d}_R{p["round"]}_W{p["word_index"]}_{p["arm"]}.json',
                 {'observation_origin':'LIVE','ts':ts,'round':p['round'],'word':p['word'],'arm':p['arm'],
                  'search_type':'video','order':'totalrank','page':1,'method':'original_unsigned_wbi',
                  'api_code':response.get('code'),'elapsed_seconds':time.monotonic()-started_request,
                  'seid':payload.get('seid'),'result_count':len(items),'items':items[:20]})
            if response.get('code')!=0 or len(items)<20:raise RuntimeError('API_response_invalid_or_short')
            for i,it in enumerate(items[:20],1):
                row=mod.item_to_row(it,ts[:10],'P1','SAME_DAY_REPEAT',p['word'],p['arm'],p['round'],i)
                row.update(observation_origin='LIVE',round=p['round'],request_step=p['step'],ts=ts)
                rows.append(row)
            completed.append({k:p[k] for k in ('step','round','word','arm')})
            write_csv(OUT/'LIVE_observations.csv',rows)
            dump(OUT/'progress.json',{'status':'running','requests_completed':len(completed),'records':len(rows),'last':completed[-1]})
            print(f'{p["step"]}/64 R{p["round"]} {p["word"]} {p["arm"]}:20',flush=True)
            if p['step']%16==0:
                if not verify_login():raise RuntimeError('P1_login_invalid_or_identity_changed_after_round')
                if p['step']<64:time.sleep(30)
            elif p['step']<64:time.sleep(p['delay_after'])
    except Exception as exc:
        failure={'error_type':type(exc).__name__,'at_next_step':len(completed)+1}
        if isinstance(exc,RuntimeError):failure['reason']=str(exc)
        if hasattr(exc,'code'):failure['http_status']=exc.code
    final={'status':'completed' if len(completed)==64 and failure is None else 'stopped',
           'started_at':started,'finished_at':datetime.now().astimezone().isoformat(),
           'requests_completed':len(completed),'records':len(rows),'expected_records':1280,'failure':failure,
           'same_day_only':True,'method':'original_unsigned_wbi','credentials_printed':False}
    dump(OUT/'collection_status.json',final); dump(OUT/'progress.json',final)
    print(json.dumps(final,ensure_ascii=False,indent=2),flush=True)

if __name__=='__main__':main()
