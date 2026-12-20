"""One finite, read-only, four-hour P1 observation. No scheduled task or credential export."""
import json, os, time, hashlib, urllib.request, urllib.error, sys, subprocess
from datetime import datetime,timezone,timedelta
from run_p1_validation import ROOT,PROJECT,collector
from pathlib import Path

DIR=ROOT/'outputs'/'P1_home_v3'
PLAN=PROJECT/'首页推荐配对观察_v3.md'
TZ=timezone(timedelta(hours=8))
ENDPOINT='wbi/index/top/feed/rcmd?fresh_type=3&ps=20&fresh_idx=1&fresh_idx_1h=1&feed_version=V8'
def stamp(sec=None):
    return datetime.fromtimestamp(sec if sec is not None else time.time(),TZ).isoformat(timespec='seconds')
def save(path,data):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    tmp.replace(path)
class Stop(Exception):pass

def fetch(m,route,cookie):
    headers={'User-Agent':m.UA,'Referer':'https://www.bilibili.com/','Accept':'application/json'}
    if cookie: headers['Cookie']=cookie
    req=urllib.request.Request('https://api.bilibili.com/x/web-interface/'+route,headers=headers)
    with urllib.request.urlopen(req,timeout=12) as resp:
        data=json.load(resp)
    if data.get('code')!=0:
        raise Stop('API '+str(data.get('code')))
    return data.get('data') or {}

def slot(i,v):
    owner=v.get('owner') or {}
    if v.get('goto')=='ad' or v.get('business_info') or v.get('is_ad'): kind='ad'
    elif v.get('goto')!='av':kind='other'
    elif not v.get('bvid') or not owner.get('mid'):kind='missing'
    else:kind='video'
    row={'rank':i,'kind':kind}
    if kind=='video':
        row.update(bv=v['bvid'],owner=str(owner['mid']),title=v.get('title') or '')
    return row
def wait_for(target):
    while target>time.time():
        time.sleep(min(15,max(0,target-time.time())))
def run(extra=False):
    target_dir=DIR.parent/'P1_home_v3_fast' if extra else DIR
    plan_file=PROJECT/'短间隔加测_v3_1.md' if extra else PLAN
    if extra:
        base=json.loads((DIR/'plan.json').read_text(encoding='utf8'))
        schedule=[datetime.fromisoformat(s).timestamp()+delta for s in base['times'][3:-1] for delta in (300,600)]
        assert len(schedule)==26 and time.time()<schedule[0]+120
    else:
        start=time.time()
        schedule=[start+900*i for i in range(17)]
    m=collector()
    cookie=m.build_cookie('P1',m.load_env(m.ENV_FILE),'L')
    identity=json.loads((ROOT/'outputs/login/P1_login_status.json').read_text(encoding='utf8'))['mid']
    def verify():
        nav=fetch(m,'nav',cookie)
        if not nav.get('isLogin') or str(nav.get('mid'))!=str(identity):
            raise Stop('login_changed')
    target_dir.mkdir(parents=True,exist_ok=True)
    with (target_dir/'plan.json').open('x',encoding='utf8') as f:
        plan={'version':3,'origin':'LIVE_HOME','plan_sha256':hashlib.sha256(plan_file.read_bytes()).hexdigest(),
          'route':ENDPOINT,'start':stamp(schedule[0]),'end':stamp(schedule[-1]),'times':[stamp(x) for x in schedule]}
        json.dump(plan,f,ensure_ascii=False,indent=2)
    st={'status':'running','pid':os.getpid(),'start':plan['start'],'end':plan['end'],'attempts':0}
    save(target_dir/'status.json',st)
    for i,at in enumerate(plan['times']):
        target=schedule[i]
        wait_for(target)
        step=i if not extra else 3*(i//2)+i%2
        r={'seq':i+1,'scheduled':at,'origin':'LIVE_HOME','arms':{},'verified':False,'order':'AL' if step%2==0 else 'LA'}
        file=target_dir/('round_%02d.json'%(i+1))
        fatal=False
        try:
            if extra and json.loads((DIR/'status.json').read_text(encoding='utf8'))['status']=='stopped':
                raise Stop('main_batch_stopped')
            if time.time()-target>120:
                r['error']='missed'
            else:
                verify()
                for ix,arm in enumerate(r['order']):
                    if ix: time.sleep(4)
                    start=time.time()
                    items=fetch(m,ENDPOINT,cookie if arm=='L' else '').get('item') or []
                    r['arms'][arm]={'time':stamp(start),'slots':[slot(k,v) for k,v in enumerate(items[:20],1)]}
                    save(file,r)
                    if not items:raise Stop('empty_feed')
                verify()
                r['verified']=True
        except Stop as exc:
            r['error']=str(exc);fatal=True
        except urllib.error.HTTPError as exc:
            r['error']='HTTP '+str(exc.code);fatal=exc.code in (401,403,412,429)
        except Exception as exc:
            r['error']=type(exc).__name__
        save(file,r)
        st.update(attempts=i+1,updated=stamp(),status='stopped' if fatal else ('finished' if i==len(schedule)-1 else 'running'))
        if fatal:st['reason']=r['error']
        save(target_dir/'status.json',st)
        if fatal:break
if __name__=='__main__':run('--extra' in sys.argv)

