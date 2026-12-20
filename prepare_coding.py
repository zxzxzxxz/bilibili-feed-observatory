"""Prepare actual P1 data for independent coding; never prefill stance labels."""
import sys
sys.dont_write_bytecode=True
import collections, hashlib, json, random
from pathlib import Path
from run_p1_validation import collector, read_csv, write_csv, dump

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'outputs'/'P1_live_2026-12-11'
OUT=ROOT/'outputs'/'P1_analysis_ready'
CATS={'支持','反对','中立'}

def evaluate_coders(a,b):
    def index(rows):
        result={}
        for r in rows:
            if r['blind_id'] in result: raise ValueError('Duplicate coding ID')
            result[r['blind_id']]=r
        return result
    ai,bi=index(a),index(b)
    if set(ai)!=set(bi): raise ValueError('Coder files have different ID coverage')
    incomplete=[]; disagreements=[]; paired=[]; coders=[set(),set()]
    for key in ai:
        ra,rb=ai[key],bi[key]
        for i,r in enumerate((ra,rb)):
            if r.get('coder','').strip(): coders[i].add(r['coder'].strip())
        valid=lambda r:r.get('rel') in ('0','1') and bool(r.get('coder','').strip()) and bool(r.get('evidence','').strip()) and (r['rel']=='0' or r.get('op_l1') in CATS)
        if not all(valid(r) for r in (ra,rb)):
            incomplete.append(key); continue
        if ra['rel']!=rb['rel'] or (ra['rel']=='1' and ra['op_l1']!=rb['op_l1']): disagreements.append(key)
        if ra['rel']==rb['rel']=='1': paired.append((ra['op_l1'],rb['op_l1']))
    distinct=len(coders[0])==len(coders[1])==1 and coders[0].isdisjoint(coders[1])
    kappa=None
    if distinct and len(paired)>=40:
        n=len(paired); po=sum(x==y for x,y in paired)/n
        ca,cb=collections.Counter(x for x,y in paired),collections.Counter(y for x,y in paired)
        pe=sum(ca[c]*cb[c]/n**2 for c in CATS)
        kappa=(po-pe)/(1-pe) if pe<1 else None
    return {'status':'pending_coding' if incomplete else ('needs_adjudication' if disagreements else ('reliability_not_established' if kappa is None or kappa<.7 or not distinct else 'coding_gate_passed')),
            'items':len(ai),'incomplete':len(incomplete),'disagreements':len(disagreements),
            'distinct_independent_coders_declared':distinct,'paired_related':len(paired),'kappa':kappa,
            'note':'编码通过仍不覆盖采集稳定性、跨日或因果识别门槛；编码者独立性需实际执行，不能只靠填写不同姓名。'}

def main():
    mod=collector(); source=SOURCE/'data'/'2026-12-11_P1_D1_dual.csv'
    observations=read_csv(source); assert len(observations)==640
    # Bind metadata through raw position, and verify against the corresponding CSV ID.
    metadata={}
    for r in observations:
        key=(r['topic'],r['bvid'])
        path=SOURCE/'raw'/f'{r["date"]}_{r["pid"]}_{r["topic"]}_{r["arm"]}p{r["pass"]}.json'
        items=json.loads(path.read_text(encoding='utf-8')); item=items[int(r['rank'])-1]
        reconstructed=mod.item_to_row(item,r['date'],r['pid'],r['day'],r['topic'],r['arm'],int(r['pass']),int(r['rank']))
        if reconstructed['bvid']!=r['bvid']: raise ValueError('Raw/CSV mismatch')
        metadata.setdefault(key,{'item':item,'row':r})
    pool=[]; lookup={}
    for key,meta in metadata.items():
        word,bvid=key; item,r=meta['item'],meta['row']
        blind=hashlib.sha256(('P1-D1|'+word+'|'+bvid).encode()).hexdigest()[:16]
        lookup[key]=blind
        url=item.get('arcurl') or item.get('url') or ('https://www.bilibili.com/video/'+bvid if bvid.startswith('BV') else '')
        pool.append({'data_origin':'LIVE','blind_id':blind,'topic':word,'title':r['title_clean'],
                     'description':item.get('description',''),'tags':item.get('tag',''),'review_url':url,
                     'content_type_raw':item.get('type',''),'rel':'','op_l1':'','content_type':'',
                     'confidence':'','evidence':'','coder':'','note':''})
    random.Random(42).shuffle(pool)
    OUT.mkdir(parents=True,exist_ok=True)
    # Refuse to overwrite annotations if someone has already started reviewing.
    for name in ('coder_A.csv','coder_B.csv','pilot40_A.csv','pilot40_B.csv'):
        path=OUT/name
        if path.exists() and any(any(r.get(c,'') for c in ('coder','op_l1','rel','evidence')) for r in read_csv(path)):
            raise RuntimeError('Existing human annotations must not be overwritten')
    write_csv(OUT/'coder_A.csv',pool); write_csv(OUT/'coder_B.csv',pool)
    write_csv(OUT/'pilot40_A.csv',pool[:40]); write_csv(OUT/'pilot40_B.csv',pool[:40])
    mapping=[dict(r,data_origin='LIVE',blind_id=lookup[r['topic'],r['bvid']]) for r in observations]
    write_csv(OUT/'PRIVATE_observation_mapping.csv',mapping)
    pending=evaluate_coders(pool,pool)
    dump(OUT/'coding_gate.json',pending)
    dump(OUT/'schema.json',{'version':'P1_review_v2_proposed','stance_values':sorted(CATS),
                          'source_records':640,'unique_word_video_units':len(pool),'pilot_items':40,
                          'blind_columns_removed':['pid','arm','pass','rank'],
                          'review_rules':['先判断相关性rel：0不相关，1相关；信息不足暂留空待核',
                                          '支持/反对以整条内容的表达为准，不依据标题关键词机械判定',
                                          '正反并陈且无侧重记中立并在note标mixed；教程资讯无评价可记中立',
                                          '写evidence说明依据来自标题、简介或实际观看；不得把未知填成中立',
                                          '两名编码者独立完成pilot40，核查分歧并计算κ；不生成虚构第二编码者',
                                          '此为改进后的待审核编码流程；不回写旧预标注或将其称为预注册实测'],
                          'formal_analysis_gates':['采集稳定性','编码完整性','独立双编κ≥0.7','相关内容立场供给率≥0.30','跨日持续性'],
                          'known_blockers':['现有8词登录复测未通过原0.80门槛','仅单账号单日','当前无人工立场编码'],
                          'unsafe_conclusion':'不得以结果集低重合直接判信息茧房。'})
    print(json.dumps({'observations':len(mapping),'coding_units':len(pool),'status':pending['status']},ensure_ascii=True))

if __name__=='__main__': main()
