"""Exploratory visible-text screen. Single-model prelabels, not human validation."""
import sys
sys.dont_write_bytecode=True
import collections, csv, hashlib, json, math
from pathlib import Path
from run_p1_validation import read_csv, write_csv, dump, WORDS

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_screen_v2'
CLASSES=('P','N','M','U')

def entropy(counts):
    n=sum(counts)
    return math.exp(-sum(v/n*math.log(v/n) for v in counts if v)) if n else None

def entropy_interval(c):
    n=sum(c[k] for k in CLASSES)
    if n==0:return [None,None]
    u=c['U']; values=[]
    for p in range(u+1):
        for q in range(u-p+1):values.append(entropy([c['P']+p,c['N']+q,c['M']+u-p-q]))
    return [min(values),max(values)]

def cell_metrics(c):
    c={k:int(c.get(k,0)) for k in CLASSES}; n=sum(c.values()); directional=c['P']+c['N']
    d='P' if c['P']>c['N'] else ('N' if c['N']>c['P'] else None)
    known=(n-c['U'])/n if n else 0
    reasons=[]
    if n<10:reasons.append('相关非推广文本不足10条')
    if known<.7:reasons.append('可判定率不足70%')
    if directional<6:reasons.append('方向性文本不足6条')
    return {'counts':c,'n':n,'directional_n':directional,'known_rate':known,'unknown_rate':c['U']/n if n else None,
            'valid':not reasons,'invalid_reasons':reasons,'direction':d,
            'known_direction_share':c[d]/directional if d and directional else None,
            'robust_direction_lower':c[d]/(directional+c['U']) if d else None,
            'direction_share_all':c[d]/n if d and n else None,
            'eH_known':entropy([c['P'],c['N'],c['M']]),'eH_interval':entropy_interval(c)}

def tv(a,b):
    if not a['n'] or not b['n']:return None
    return .5*sum(abs(a['counts'][k]/a['n']-b['counts'][k]/b['n']) for k in CLASSES)

def single_side(m,threshold=.8):
    return bool(m['valid'] and m['direction'] and m['robust_direction_lower']>=threshold and m['direction_share_all']>=.5)

def assess(cells,threshold=.8,tv_threshold=.15):
    a1,a2,l1,l2=[cells[k] for k in ('A1','A2','L1','L2')]
    variation=tv(l1,l2)
    sides=[single_side(m,threshold) for m in (l1,l2)]
    repeated=all(sides) and l1['direction']==l2['direction'] and variation is not None and variation<=tv_threshold
    if not l1['valid'] or not l2['valid']:
        status='资料或观点性标题不足'
    elif repeated:status='重复单侧标题线索'
    elif any(sides):status='单轮线索或复测不稳'
    else:status='未见重复单侧标题线索'
    gaps=[]
    if repeated and all(a['valid'] for a in (a1,a2)):
        d=l1['direction']
        for a,l in ((a1,l1),(a2,l2)):
            ac=a['counts']; den=ac['P']+ac['N']+ac['U']
            gaps.append(l['robust_direction_lower']-(ac[d]+ac['U'])/den)
    specific=repeated and len(gaps)==2 and min(gaps)>=.2
    return {'status':status,'repeated_signal':repeated,'direction':l1['direction'] if repeated else None,
            'L_TV':variation,'single_side_L1':sides[0],'single_side_L2':sides[1],
            'more_one_sided_than_anon':specific,'conservative_gaps':gaps,
            'scope':'单模型可见标题/简介的当日筛查，未经独立双编和跨日验证'}

def load_labels():
    snapshot=json.loads((OUT/'blind_snapshot.json').read_text(encoding='utf-8'))
    freeze=json.loads((OUT/'freeze.json').read_text(encoding='utf-8'))
    plan=ROOT/'实验方案'/'实验方案'/'单账号探索性筛查方案_v2.md'
    assert hashlib.sha256(plan.read_bytes()).hexdigest()==freeze['plan_sha256'],'Plan changed after freeze'
    labels={}
    for line in (OUT/'decisions.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip():continue
        index,code,reason=line.split('|',2); index=int(index)
        assert index not in labels and code in ('P','N','M','U','X','F') and reason
        labels[index]=(code,reason)
    assert set(labels)==set(range(len(snapshot))) and len(snapshot)==348
    result=[]
    for s in snapshot:
        code,reason=labels[s['index']]
        result.append(dict(s,prelabel=code,reason=reason,coder='single_LLM_visible_text_prelabel',
                           label_origin='MODEL_PRELABEL',observation_origin='LIVE',human_reviewed=False))
    # Identical visible evidence within the same topic must receive consistent codes.
    seen={}
    for r in result:
        key=(r['topic'],r['title'],r['description'])
        assert seen.setdefault(key,r['prelabel'])==r['prelabel'],('Inconsistent identical text',r['index'])
    return result

def main():
    labels=load_labels(); by_id={r['blind_id']:r for r in labels}
    mapping=read_csv(ROOT/'outputs'/'P1_analysis_ready'/'PRIVATE_observation_mapping.csv')
    assert len(mapping)==640 and len(by_id)==348
    groups=collections.defaultdict(list)
    for r in mapping:
        assert r['data_origin']=='LIVE' and r['bvid'] and not r['bvid'].startswith('MOCK')
        label=by_id[r['blind_id']]
        assert label['topic']==r['topic']
        groups[r['topic'],r['arm']+r['pass']].append((r,label))
    results={}; flat=[]
    for word in WORDS:
        cells={}
        for key in ('A1','A2','L1','L2'):
            items=groups[word,key]; assert len(items)==20
            c=collections.Counter(); exclusions=collections.Counter()
            for r,label in items:
                if r['is_ad']=='1':exclusions['promotion']+=1
                elif label['prelabel'] in ('X','F'):exclusions[label['prelabel']]+=1
                else:c[label['prelabel']]+=1
            metrics=cell_metrics(c); metrics['excluded']=dict(exclusions)
            assert metrics['n']+sum(exclusions.values())==20
            cells[key]=metrics
            flat.append({'observation_origin':'LIVE','label_origin':'MODEL_PRELABEL','word':word,'cell':key,
                         'P':metrics['counts']['P'],'N':metrics['counts']['N'],'M':metrics['counts']['M'],'U':metrics['counts']['U'],
                         'n':metrics['n'],'directional_n':metrics['directional_n'],'known_rate':metrics['known_rate'],
                         'valid':metrics['valid'],'eH_min':metrics['eH_interval'][0],'eH_max':metrics['eH_interval'][1],
                         'excluded':json.dumps(metrics['excluded'],ensure_ascii=False)})
        assessment=assess(cells)
        delta_intervals=[]
        for ps in ('1','2'):
            a,l=cells['A'+ps]['eH_interval'],cells['L'+ps]['eH_interval']
            delta_intervals.append([l[0]-a[1],l[1]-a[0]] if None not in a+l else [None,None])
        results[word]={'cells':cells,**assessment,'delta_eH_intervals':delta_intervals}
    sensitivity=[]
    for threshold in (.7,.8,.9):
        for tv_t in (.1,.15,.2):
            flags=[w for w,r in results.items() if assess(r['cells'],threshold,tv_t)['repeated_signal']]
            sensitivity.append({'dominance':threshold,'TV':tv_t,'n_flagged':len(flags),'words':flags})
    # Broader descriptive version: retain promotion/fiction text; these labels stay separate exclusions
    # for fiction. It never replaces the frozen primary decision.
    all_positions=[]
    for word in WORDS:
        for key in ('A1','A2','L1','L2'):
            counts=collections.Counter(label['prelabel'] for row,label in groups[word,key])
            all_positions.append({'word':word,'cell':key,**{k:counts[k] for k in ('P','N','M','U','X','F')}})
    summary={'version':'exploratory_v2','observation_origin':'LIVE','label_origin':'MODEL_PRELABEL',
             'n_observations':640,'n_coding_units':348,'n_participants':1,'n_days':1,
             'formal_v1_quality':'8/8词登录复测未通过；该历史记录不变',
             'primary_thresholds':{'dominance':.8,'TV':.15,'known_rate':.7,'min_relevant_n':10,'min_directional_n':6,'anon_gap':.2},
             'results':results,'status_counts':dict(collections.Counter(r['status'] for r in results.values())),
             'sensitivity':sensitivity,'kappa':None,'human_double_coding':False,
             'interpretation':'粗筛当前可见文本中的单侧曝光线索，不代表完整视频立场或长期信息茧房；阴性与资料不足不能排除茧房。',
             'label_sha256':hashlib.sha256((OUT/'decisions.txt').read_bytes()).hexdigest()}
    write_csv(OUT/'MODEL_prelabels_348.csv',labels)
    write_csv(OUT/'cell_metrics_32.csv',flat)
    write_csv(OUT/'all_positions_sensitivity.csv',all_positions)
    dump(OUT/'screen_results.json',summary)
    for w,r in results.items():
        details='; '.join(k+':'+str(r['cells'][k]['counts']) for k in ('A1','A2','L1','L2'))
        print(w+' | '+r['status']+' | TV='+str(r['L_TV'])+' | '+details)
    print(json.dumps(summary['status_counts'],ensure_ascii=False))

if __name__=='__main__':main()
