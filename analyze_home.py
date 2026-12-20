"""Analyse completed snapshots only. The presentation data uses an explicit allowlist."""
import json, re, hashlib, math, statistics, os
from collections import Counter
from datetime import datetime
from pathlib import Path
from observe_home import DIR,PLAN,ROOT,TZ

SITE=ROOT/'sites/feed-observatory/dist'
SHARE=ROOT/'outputs/茧房观察室'
FAST=DIR.parent/'P1_home_v3_fast'
SEARCH=ROOT/'outputs/P1_more_rounds_01/four_round_results.json'
def read(f):
    return json.loads(f.read_text(encoding='utf8'))
def videos(slots):
    return [x for x in slots if x['kind']=='video']
def jaccard(s,t):
    return len(s&t)/len(s|t) if s|t else None
def grams(rows):
    return {s[k:k+2] for x in rows for s in re.findall(r'[\u3400-\u9fff]+|[a-z0-9]+',x['title'].lower()) for k in range(len(s)-1)}
def repeat(now,prev,key):
    old={v[key] for v in prev}
    return sum(v[key] in old for v in now)/len(now)
def compare(now,prev):
    a,b=now[:10],prev[:10]
    return dict(author=repeat(a,b,'owner'),video=repeat(a,b,'bv'),allAuthor=repeat(now,prev,'owner'),
                words=jaccard(grams(a),grams(b)),sameList=[x['bv'] for x in now]==[x['bv'] for x in prev])
def analyse_rounds(raw):
    result=[]; prev=None; pool={'A':[],'L':[]}
    for r in raw:
        assert r['origin']=='LIVE_HOME' and r['seq']==len(result)+1
        slots={g:r['arms'].get(g,{}).get('slots',[]) for g in 'LA'}
        vs={g:videos(slots[g]) for g in 'LA'}
        for g in 'LA':
            assert len(slots[g])<=20 and all(x['rank']==i and x['kind'] in {'video','ad','other','missing'} for i,x in enumerate(slots[g],1))
            assert all(x['bv'] and x['owner'] for x in vs[g])
        gap=abs((datetime.fromisoformat(r['arms']['A']['time'])-datetime.fromisoformat(r['arms']['L']['time'])).total_seconds()) if all(slots.values()) else None
        good=bool(r['verified'] and not r.get('error') and gap is not None and gap<=60 and min(map(len,vs.values()))>=10)
        reason=('错过采样窗口' if r.get('error')=='missed' else '网络请求失败' if r.get('error') in ('URLError','TimeoutError') else '校验或请求未完成' if not r['verified'] or r.get('error') else '请求相隔过久' if gap is None or gap>60 else '可用视频不足') if not good else ''
        item={'seq':r['seq'],'time':r['scheduled'][11:16],'gap':gap,'valid':good,'reason':reason}
        sets={g:{v['bv'] for v in vs[g][:10]} for g in 'LA'}
        shared=sets['L']&sets['A'] if good else set()
        item.update(common=len(shared) if good else None,jaccard=jaccard(*sets.values()) if good else None)
        for g in 'LA':
            if good:pool[g].extend(vs[g])
            top=vs[g][:10]
            allowed={x['rank'] for x in top}
            prior={x['owner'] for x in prev[g][:10]} if prev and good else set()
            symbols=[]
            for x in slots[g]:
                if x['kind']!='video': s='a' if x['kind']=='ad' else 'x'
                elif not good or x['rank'] not in allowed:s='v'
                elif x['bv'] in shared:s='b' if x['owner'] in prior else 'c'
                else:s='r' if x['owner'] in prior else 't'
                symbols.append(s)
            item[g]=dict(grid=''.join(symbols),n=len(vs[g]),unique=len({x['owner'] for x in vs[g]}),
                         at=r['arms'].get(g,{}).get('time','')[11:19],ads=symbols.count('a'),other=symbols.count('x'),
                         metrics=compare(vs[g],prev[g]) if prev and good else None)
        result.append(item)
        prev=vs if good else None
    sums={}
    for g in 'LA':
        sums[g]={'n':len(pool[g]),'authors':len({x['owner'] for x in pool[g]}),'videos':len({x['bv'] for x in pool[g]}),
             'identical':sum(int(i[g]['metrics']['sameList']) for i in result if i[g]['metrics'])}
    return result,sums

def history():
    d=read(SEARCH)
    assert d['observation_origin']=='LIVE' and d['label_origin']=='MODEL_PRELABEL' and d['records']==1280
    data=[]
    for name,word in d['results'].items():
        pairs=[]
        for rnd in word['rounds']:
            pair={}
            for arm in 'LA':
                r=rnd[arm]
                assert sum(r['counts'].values())==r['n'] and sum(r['excluded'].values())+r['n']==20
                pair[arm]={**{k:r['counts'][k] for k in 'PNMU'},'n':r['n'],'ok':r['valid'],'why':'、'.join(r['invalid_reasons'])}
            pairs.append(pair)
        assert len(pairs)==4
        data.append({'name':name,'pairs':pairs,'hits':word['n_single_side_L_rounds'],'signal':word['repeated_signal']})
    assert len(data)==8
    return data

def snapshot():
    plan=read(DIR/'plan.json');state=read(DIR/'status.json')
    assert plan['plan_sha256']==hashlib.sha256(PLAN.read_bytes()).hexdigest() and plan['origin']=='LIVE_HOME'
    raw=[read(DIR/('round_%02d.json'%i)) for i in range(1,state['attempts']+1)]
    assert all(r['scheduled']==plan['times'][i] for i,r in enumerate(raw))
    rounds,totals=analyse_rounds(raw)
    d=dict(format='feed3',start=plan['start'],end=plan['end'],updated=state.get('updated',plan['start']),status=state['status'],
           times=[t[11:16] for t in plan['times']],rounds=rounds,totals=totals,search=history())
    if not (FAST/'status.json').exists():return d
    aux=read(FAST/'plan.json');status=read(FAST/'status.json')
    assert aux['plan_sha256']==hashlib.sha256((PLAN.parent/'短间隔加测_v3_1.md').read_bytes()).hexdigest()
    new=[read(FAST/('round_%02d.json'%i)) for i in range(1,status['attempts']+1)]
    assert all(r['scheduled']==aux['times'][i] for i,r in enumerate(new))
    times=sorted(plan['times'][3:]+aux['times'])
    assert len(times)==40 and all((datetime.fromisoformat(b)-datetime.fromisoformat(a)).total_seconds()==300 for a,b in zip(times,times[1:]))
    frames={r['scheduled']:r for r in raw[3:]+new}
    serial=[]
    for i,at in enumerate(times):
        if not frames or at>max(frames):break
        r=frames.get(at,dict(scheduled=at,arms={},verified=False,error='missed',origin='LIVE_HOME'))
        serial.append(dict(r,seq=i+1))
    fast,totals5=analyse_rounds(serial)
    latest=max(state.get('updated',plan['start']),status.get('updated',plan['start']))
    d['fast']=dict(format='feed3',start=times[0],end=times[-1],updated=latest,
                   status='stopped' if 'stopped' in (status['status'],state['status']) else state['status'],
                   times=[t[11:16] for t in times],rounds=fast,totals=totals5)
    d['overall']=dict(n=len(raw)+len(new),slots=sum(len(a['slots']) for r in raw+new for a in r['arms'].values()),
                      updated=latest,extra=len(new))
    all_valid=[r for r,obs in zip(raw[:3]+serial,rounds[:3]+fast) if obs['valid']]
    for g in 'LA':
        pool=[v for r in all_valid for v in videos(r['arms'][g]['slots'])]
        d['overall'][g]={'n':len(pool),'unique':len({v['bv'] for v in pool}),'authors':len({v['owner'] for v in pool})}
    return d
def write(f,body):
    f.parent.mkdir(exist_ok=True,parents=True)
    tmp=f.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(body,encoding='utf8');tmp.replace(f)
def build(hosted=False):
    data=snapshot()
    js=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    write(SHARE/'实验数据.json',js)
    if hosted:write(SITE/'data.js','window.FEED='+js+';')
    if (SITE/'index.html').exists() and (SITE/'app.js').exists() and (SITE/'style.css').exists():
        html=(SITE/'index.html').read_text(encoding='utf8')
        html=html.replace('<link rel="stylesheet" href="style.css">','<style>'+(SITE/'style.css').read_text(encoding='utf8')+'</style>')
        html=html.replace('<script src="data.js"></script>','<script>window.FEED='+js+';</script>')
        html=html.replace('<script src="app.js"></script>','<script>'+(SITE/'app.js').read_text(encoding='utf8')+'</script>')
        write(SHARE/'信息茧房观察室.html',html)
    return data
if __name__=='__main__':
    import sys
    data=build('--hosted' in sys.argv)
    print(len(data['rounds']),data['totals'],data['status'])

