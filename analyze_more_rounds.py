"""Prepare blind new-text coding and analyze all four fixed repeats without selection."""
import sys
sys.dont_write_bytecode=True
import argparse, collections, hashlib, itertools, json, random
from pathlib import Path
from run_p1_validation import collector, read_csv, write_csv, dump, WORDS
from screen_v2 import cell_metrics, single_side, tv

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_more_rounds_01'

def evidence_key(r):
    evidence={k:r[k] for k in ('topic','title','description','tags','content_type_raw')}
    return hashlib.sha256(json.dumps(evidence,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def assess_many(a,l):
    if len(a)!=4 or len(l)!=4:raise ValueError('Four complete rounds required')
    valid=[m['valid'] for m in l]; flags=[single_side(m) for m in l]
    distances=[tv(x,y) for x,y in itertools.combinations(l,2)]
    max_tv=max(distances) if all(d is not None for d in distances) else None
    directions=[m['direction'] for m in l]
    same=len(set(directions))==1 and directions[0] is not None
    repeated=all(valid) and all(flags) and same and max_tv is not None and max_tv<=.15
    gaps=[]
    if repeated and all(m['valid'] for m in a):
        d=directions[0]
        for am,lm in zip(a,l):
            c=am['counts']; gaps.append(lm['robust_direction_lower']-(c[d]+c['U'])/(c['P']+c['N']+c['U']))
    if not all(valid):status='至少一轮资料不足'
    elif repeated:status='本批四轮重复单侧标题线索'
    elif any(flags):status='部分轮次单侧或构成不稳'
    else:status='未见四轮重复单侧线索'
    return {'status':status,'n_valid_L_rounds':sum(valid),'n_single_side_L_rounds':sum(flags),
            'single_side_each':flags,'dominant_direction_each':directions,'max_pairwise_L_TV':max_tv,
            'repeated_signal':repeated,'more_one_sided_than_anon':bool(repeated and len(gaps)==4 and min(gaps)>=.2),
            'conservative_gaps':gaps,'all_pairwise_L_TV':distances}

def prepare():
    if (OUT/'blind_new_texts.json').exists():raise RuntimeError('Blind snapshot already frozen')
    status=json.loads((OUT/'collection_status.json').read_text(encoding='utf-8'))
    if status['status']!='completed' or status['records']!=1280:raise RuntimeError('Collection incomplete')
    known=read_csv(ROOT/'outputs'/'P1_screen_v2'/'MODEL_prelabels_348.csv')
    lookup={}
    for r in known:
        key=evidence_key(r)
        if key in lookup and lookup[key]['prelabel']!=r['prelabel']:raise RuntimeError('Conflicting prior labels')
        lookup[key]=r
    mod=collector(); rows=read_csv(OUT/'LIVE_observations.csv')
    raw={}; texts={}; mapped=[]
    for r in rows:
        step=int(r['request_step'])
        if step not in raw:
            candidates=list((OUT/'raw').glob(f'{step:02d}_*.json'))
            assert len(candidates)==1
            raw[step]=json.loads(candidates[0].read_text(encoding='utf-8'))
        item=raw[step]['items'][int(r['rank'])-1]
        rebuilt=mod.item_to_row(item,r['date'],'P1',r['day'],r['topic'],r['arm'],int(r['round']),int(r['rank']))
        assert rebuilt['bvid']==r['bvid']
        text={'topic':r['topic'],'title':r['title_clean'],'description':item.get('description',''),
              'tags':item.get('tag',''),'content_type_raw':item.get('type','')}
        key=evidence_key(text)
        texts.setdefault(key,text)
        mapped.append(dict(r,label_key=key))
    reused=[]; new=[]
    for key,text in texts.items():
        if key in lookup:
            old=lookup[key]
            reused.append(dict(text,label_key=key,prelabel=old['prelabel'],reason=old['reason'],
                               label_origin='MODEL_PRELABEL_REUSED_EXACT_EVIDENCE',human_reviewed=False))
        else:new.append(dict(text,label_key=key))
    random.Random(2026121104).shuffle(new)
    new=[dict(index=i,**r) for i,r in enumerate(new)]
    dump(OUT/'blind_new_texts.json',new)
    write_csv(OUT/'PRIVATE_observation_mapping.csv',mapped)
    if reused:write_csv(OUT/'reused_model_labels.csv',reused)
    dump(OUT/'freeze.json',{'n_records':len(mapped),'n_unique_evidence':len(texts),'n_reused':len(reused),'n_new':len(new),
                           'snapshot_sha256':hashlib.sha256((OUT/'blind_new_texts.json').read_bytes()).hexdigest(),
                           'old_label_sha256':hashlib.sha256((ROOT/'outputs'/'P1_screen_v2'/'MODEL_prelabels_348.csv').read_bytes()).hexdigest(),
                           'evidence_key_fields':['topic','title','description','tags','content_type_raw'],
                           'allocation_fields_hidden':True,'label_origin':'SINGLE_MODEL_PRELABEL_NOT_HUMAN_VALIDATED'})
    print(json.dumps({'records':len(mapped),'unique_text_evidence':len(texts),'reused':len(reused),'new_to_prelabel':len(new)},ensure_ascii=False))

def analyze():
    freeze=json.loads((OUT/'freeze.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((OUT/'blind_new_texts.json').read_bytes()).hexdigest()==freeze['snapshot_sha256']
    assert hashlib.sha256((ROOT/'outputs'/'P1_screen_v2'/'MODEL_prelabels_348.csv').read_bytes()).hexdigest()==freeze['old_label_sha256']
    labels={r['label_key']:r for r in read_csv(OUT/'reused_model_labels.csv')}
    snapshot=json.loads((OUT/'blind_new_texts.json').read_text(encoding='utf-8'))
    decisions={}
    for line in (OUT/'new_decisions.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip():continue
        index,code,reason=line.split('|',2); index=int(index)
        assert index not in decisions and code in ('P','N','M','U','X','F') and reason
        decisions[index]=(code,reason)
    assert set(decisions)==set(range(len(snapshot))), 'Every new text must be prelabelled'
    for r in snapshot:
        code,reason=decisions[r['index']]
        labels[r['label_key']]=dict(r,prelabel=code,reason=reason,label_origin='MODEL_PRELABEL_NEW',human_reviewed=False)
    assert len(labels)==freeze['n_unique_evidence']
    seen={}
    for r in labels.values():
        key=evidence_key(r)
        assert seen.setdefault(key,r['prelabel'])==r['prelabel'],('Inconsistent identical text',r.get('index'),r['title'])
    mapped=read_csv(OUT/'PRIVATE_observation_mapping.csv')
    groups=collections.defaultdict(list)
    for r in mapped:
        assert r['observation_origin']=='LIVE' and not r['bvid'].startswith('MOCK')
        groups[r['topic'],int(r['round']),r['arm']].append(r)
    results={}; flat=[]
    for word in WORDS:
        rounds=[]
        for rnd in range(1,5):
            cells={}
            for arm in ('A','L'):
                observations=groups[word,rnd,arm]; assert len(observations)==20
                counts=collections.Counter(); excluded=collections.Counter()
                for obs in observations:
                    code=labels[obs['label_key']]['prelabel']
                    if obs['is_ad']=='1':excluded['promotion']+=1
                    elif code in ('X','F'):excluded[code]+=1
                    else:counts[code]+=1
                m=cell_metrics(counts); m['excluded']=dict(excluded)
                assert m['n']+sum(excluded.values())==20
                cells[arm]=m
                flat.append({'word':word,'round':rnd,'arm':arm,'observation_origin':'LIVE','label_origin':'MODEL_PRELABEL',
                             **m['counts'],'n':m['n'],'valid':m['valid'],'unknown_rate':m['unknown_rate'],
                             'directional_n':m['directional_n'],'single_side':single_side(m),
                             'excluded':json.dumps(m['excluded'],ensure_ascii=False)})
            a,l=cells['A'],cells['L']
            neg_a=a['counts']['N']/a['n'] if a['n'] else None
            neg_l=l['counts']['N']/l['n'] if l['n'] else None
            rounds.append({'round':rnd,'A':a,'L':l,'negative_share_A':neg_a,'negative_share_L':neg_l,
                           'negative_gap':neg_l-neg_a if neg_a is not None and neg_l is not None else None,
                           'both_cells_valid':a['valid'] and l['valid']})
        assessment=assess_many([r['A'] for r in rounds],[r['L'] for r in rounds])
        results[word]={'rounds':rounds,**assessment}
    sensitivity=[]
    # Preserve complete four-round criterion; report parameter combinations without selecting one.
    for threshold in (.7,.8,.9):
        for tv_t in (.1,.15,.2):
            flagged=[]
            for word,r in results.items():
                ms=[x['L'] for x in r['rounds']]
                if all(m['valid'] and single_side(m,threshold) for m in ms) and len({m['direction'] for m in ms})==1 and r['max_pairwise_L_TV']<=tv_t:flagged.append(word)
            sensitivity.append({'dominance':threshold,'TV':tv_t,'n_flagged':len(flagged),'words':flagged})
    # Consistent columns for source replay and new labels; retain text evidence in the export.
    columns=['label_key','topic','title','description','tags','content_type_raw','prelabel','reason','label_origin','human_reviewed']
    export=[{k:r.get(k,'') for k in columns} for r in labels.values()]
    write_csv(OUT/'MODEL_all_evidence_labels.csv',export); write_csv(OUT/'cell_metrics_64.csv',flat)
    summary={'version':'v2.1_same_day_four_rounds','records':len(mapped),'requests':64,'rounds':4,
             'observation_origin':'LIVE','label_origin':'MODEL_PRELABEL','n_unique_evidence':len(labels),
             'n_reused_exact_evidence':freeze['n_reused'],'n_new_prelabels':len(snapshot),
             'n_distinct_dates':len({r['date'] for r in mapped}),'n_participants':1,'human_double_coded':False,'kappa':None,
             'results':results,'status_counts':dict(collections.Counter(r['status'] for r in results.values())),
             'sensitivity':sensitivity,'note':'新四轮独立汇总；未与前批两遍合并挑选。标题/简介初筛，不代表长期信息茧房。'}
    dump(OUT/'four_round_results.json',summary)
    for word,r in results.items():
        shares=[f'{x["negative_share_L"]:.1%}/{x["negative_share_A"]:.1%}' for x in r['rounds']]
        print(word+' | '+r['status']+f' | 有效{r["n_valid_L_rounds"]}/4 单侧{r["n_single_side_L_rounds"]}/4 | L/A负向 '+', '.join(shares))
    print(json.dumps(summary['status_counts'],ensure_ascii=False))

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--prepare',action='store_true'); args=ap.parse_args()
    prepare() if args.prepare else analyze()
