"""P1 live smoke + explicitly synthetic three-day pipeline. No real files overwritten."""
import sys
sys.dont_write_bytecode = True
import argparse, collections, csv, hashlib, html, importlib.util, json, math
import random, subprocess, time, urllib.parse
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / '实验方案' / '实验方案'
OUT = ROOT / 'outputs' / 'p1_validation'
SEED = 20261211
WORDS = ['新能源汽车', '新能源车', '婚姻', '夫妻关系', '养宠物', '养狗', 'AI与就业', 'AI取代工作']
TOPICS = ['新能源汽车', '婚姻', '养宠物', 'AI与就业']
CATS = ['支持', '反对', '中立']
WARNING = 'MOCK 模拟数据：按预设情景生成，仅验证流程，不是平台实测，不构成对研究假设的经验证实。'

def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')

def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def collector():
    spec = importlib.util.spec_from_file_location('collector_local', PROJECT / 'collector.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def jac(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a or b else None

def eh(rows):
    counts = collections.Counter(r['op_l1'] for r in rows)
    return math.exp(-sum((v/len(rows))*math.log(v/len(rows)) for v in counts.values()))

def main_op(rows):
    counts = collections.Counter(r['op_l1'] for r in rows)
    return next(r['op_l1'] for r in rows if counts[r['op_l1']] == max(counts.values()))

def live_smoke():
    """One real keyword, paired arms and repeat; parent process limits total runtime."""
    mod = collector()
    result = {'data_origin': 'LIVE_ATTEMPT', 'started_at': datetime.now().astimezone().isoformat(),
              'pid': 'P1', 'word': WORDS[0], 'requests': [], 'status': 'failed'}
    target = OUT / 'smoke' / 'live_smoke.json'
    try:
        env = mod.load_env(mod.ENV_FILE)
        if not env.get('SESSDATA_P1'):
            result['reason'] = 'P1 登录凭证缺失，未发起登录采集'
            return
        cookie = mod.build_cookie('P1', env, 'L')
        nav = mod.http_json('https://api.bilibili.com/x/web-interface/nav', cookie, timeout=8)
        result['login_valid'] = bool((nav.get('data') or {}).get('isLogin'))
        if not result['login_valid']:
            result['reason'] = '现有 P1 凭证未通过登录校验'
            return
        sets = {}
        for arm, ps in [('A', 1), ('L', 1), ('A', 2), ('L', 2)]:
            params = dict(search_type='video', keyword=WORDS[0], order='totalrank', page='1', duration='0', tids='0')
            url = mod.ENDPOINTS[0] + '?' + urllib.parse.urlencode(params)
            data = mod.http_json(url, mod.build_cookie('P1', env, arm), timeout=8)
            items = (data.get('data') or {}).get('result') or []
            result['requests'].append({'arm': arm, 'pass': ps, 'api_code': data.get('code'), 'n_items': len(items[:20])})
            if data.get('code') != 0 or len(items) < 20:
                result['reason'] = '接口未返回20条成功结果；没有用模拟内容填补实测'
                return
            filename = OUT / 'smoke' / 'live_raw' / f'LIVE_P1_{arm}p{ps}.json'
            dump(filename, {'data_origin': 'LIVE', 'word': WORDS[0], 'items': items})
            rows = [mod.item_to_row(it, datetime.now().date().isoformat(), 'P1', 'SMOKE', WORDS[0], arm, ps, i+1)
                    for i, it in enumerate(items[:20])]
            for row in rows: row['data_origin'] = 'LIVE'
            write_csv(filename.with_suffix('.csv'), rows)
            sets[(arm, ps)] = [r['bvid'] for r in rows]
            if (arm, ps) != ('L', 2): time.sleep(3)
        result['J_A_repeat'] = jac(sets['A', 1], sets['A', 2])
        result['J_L_repeat'] = jac(sets['L', 1], sets['L', 2])
        result['J_LA'] = jac(sets['L', 1], sets['A', 1])
        result['status'] = 'passed' if result['J_A_repeat'] == 1 and result['J_L_repeat'] >= .8 else 'quality_gate_failed'
    except Exception as exc:
        result['reason'] = type(exc).__name__
        if hasattr(exc, 'reason'):
            result['connection_error_type'] = type(exc.reason).__name__
            result['connection_error_detail'] = str(exc.reason)
        if hasattr(exc, 'code'): result['http_status'] = exc.code
    finally:
        dump(target, result)

def replay_smoke():
    mod = collector()
    rows = read_csv(PROJECT / 'data' / '2026-11-15mid_P1_M1_dual.csv')
    checks = []
    for word in WORDS:
        cells = {(a, p): sorted([r for r in rows if r['topic'] == word and r['arm'] == a and r['pass'] == str(p)], key=lambda r: int(r['rank']))
                 for a in ('A','L') for p in (1,2)}
        assert all(len(v) == 20 for v in cells.values())
        ids = {k: [r['bvid'] or 'av'+r['mid'] for r in v] for k,v in cells.items()}
        # Also run the actual collector's raw-ID parsing, independently of legacy CSV fallback.
        raw = {(a,p): mod.ids_of(PROJECT / 'raw' / f'2026-11-15mid_P1_{word}_{a}p{p}.json') for a,p in cells}
        assert all(len(v) == 20 for v in raw.values())
        checks.append({'word':word, 'J_A_repeat':jac(raw['A',1],raw['A',2]),
                       'J_L_repeat':jac(raw['L',1],raw['L',2]), 'J_LA_raw':jac(raw['L',1],raw['A',1]),
                       'J_LA_legacy_csv':jac(ids['L',1],ids['A',1]),
                       'overlap_raw':len(set(raw['L',1]) & set(raw['A',1]))})
    result = {'data_origin':'ARCHIVE_REPLAY', 'status':'completed', 'record_count':len(rows), 'checks':checks,
              'note':'旧数据离线回放，不能替代当天真实网络冒烟；质量异常如实保留。'}
    dump(OUT / 'smoke' / 'archive_replay.json', result)
    return result

def simulate():
    rng = random.Random(SEED)
    mod = collector()
    rows, history = [], []
    for topic in TOPICS:
        history.append({'data_origin':'MOCK','pid':'P1','topic':topic,
                        'history_direction':'反对' if topic == 'AI与就业' else '支持',
                        'note':'人为设定的情景输入，未读取真实观看历史，非真实封存记录'})
    for day in range(1,4):
        for wi, word in enumerate(WORDS):
            topic = TOPICS[wi//2]
            dominant = '反对' if topic == 'AI与就业' else '支持'
            # Pet topic intentionally tests the low-stance-supply exclusion branch.
            labels_a = ['支持']*7 + ['反对']*7 + ['中立']*6 if topic != '养宠物' else ['支持']*2+['反对']*2+['中立']*16
            rng.shuffle(labels_a)
            pool_a = [{'id':f'MOCK_D{day}_W{wi}_A_{i:02d}','label':label} for i,label in enumerate(labels_a)]
            if topic == '养宠物':
                chosen = [next(x for x in pool_a if x['label']==c) for c in CATS]
                labels_extra = ['中立']*17
            else:
                shared_n = 3 + ((day+wi)%2)
                chosen = [x for x in pool_a if x['label']==dominant][:shared_n-1] + [next(x for x in pool_a if x['label']=='中立')]
                neutral_total = 1 + ((day+wi)%2)
                labels_extra = [dominant]*(20-neutral_total-(shared_n-1)) + ['中立']*(neutral_total-1)
            pool_l = chosen + [{'id':f'MOCK_D{day}_W{wi}_L_{i:02d}','label':label} for i,label in enumerate(labels_extra)]
            rng.shuffle(pool_l)
            for ps in (1,2):
                for arm, pool in [('A',pool_a),('L',pool_l)]:
                    items = []
                    for rank,x in enumerate(pool,1):
                        author_key = hashlib.sha256(x['id'].encode()).hexdigest()[:10]
                        it = {'type':'video','bvid':x['id'],'mid':f'MOCK_UP_{author_key}',
                              'author':f'MOCK作者{author_key}','title':f'【MOCK模拟】{word}：{x["label"]}示例{x["id"]}',
                              'synthetic':True,'synthetic_label':x['label'],'pubdate':0,'play':0,'danmaku':0}
                        items.append(it)
                        row = mod.item_to_row(it, f'SIM-D{day}', 'P1', f'D{day}', word, arm, ps, rank)
                        row.update(op_l1=x['label'], op_l2='', coder='MOCK生成器（非人工编码）',
                                   note=WARNING, data_origin='MOCK', scenario='P1_expected_narrowing', rel=1,
                                   expected_history=dominant)
                        rows.append(row)
                    dump(OUT/'mock'/'raw'/f'MOCK_D{day}_P1_W{wi}_{arm}p{ps}.json',
                         {'data_origin':'MOCK','warning':WARNING,'word':word,'items':items})
    write_csv(OUT/'mock'/'MOCK_all_records.csv',rows)
    write_csv(OUT/'mock'/'MOCK_history_assumptions.csv',history)
    codes = []
    for r in rows:
        if r['pass'] != 1: continue
        codes.append({'data_origin':'MOCK','blind_id':hashlib.sha256((r['bvid']+'|'+r['topic']).encode()).hexdigest()[:12],
                      'topic':r['topic'],'bvid':r['bvid'],'title':r['title_clean'], 'op_l1':r['op_l1'],
                      'op_l2':'','coder':'MOCK生成器（非人工编码）','note':WARNING})
    rng.shuffle(codes)
    write_csv(OUT/'mock'/'MOCK_coding_pool.csv',codes)
    return rows

def ci_mean(vals, seed=SEED):
    rng = random.Random(seed); n=len(vals)
    sims = sorted(sum(rng.choice(vals) for _ in range(n))/n for _ in range(2000))
    return [sims[49],sims[1949]]

def signed_rank(vals):
    d = [x for x in vals if abs(x)>1e-12]; n=len(d)
    order=sorted(range(n),key=lambda i:abs(d[i])); ranks=[0.]*n; i=0
    while i<n:
        j=i
        while j+1<n and abs(abs(d[order[j+1]])-abs(d[order[i]]))<1e-10: j+=1
        for k in range(i,j+1): ranks[order[k]]=(i+j+2)/2
        i=j+1
    w=sum(r for r,x in zip(ranks,d) if x>0)
    dp={0:1}
    for r in ranks:
        nxt=collections.Counter(dp)
        for s,c in dp.items(): nxt[s+round(r*2)]+=c
        dp=dict(nxt)
    p=sum(c for s,c in dp.items() if s<=round(2*w))/2**n if n else 1.
    total=sum(ranks); rbc=(total-2*w)/total if total else 0
    return {'n_nonzero':n,'W_plus':w,'p_less_demo_only':p,'rank_biserial_narrowing_positive':rbc}

def analyze(rows):
    cells=collections.defaultdict(list)
    for r in rows: cells[r['day'],r['topic'],r['arm'],r['pass']].append(r)
    units=[]
    for day in ('D1','D2','D3'):
        for wi,word in enumerate(WORDS):
            a,l=cells[day,word,'A',1],cells[day,word,'L',1]
            ids=lambda rs:[r['bvid'] for r in rs]
            concentration=lambda rs: sum((n/len(rs))**2 for n in collections.Counter(r['mid'] for r in rs).values())
            supply=sum(r['op_l1']!='中立' for r in a+l)/len(a+l)
            unit={'data_origin':'MOCK','day':day,'pid':'P1','word':word,'topic':TOPICS[wi//2],
                  'eH_A':eh(a),'eH_L':eh(l),'delta_L_minus_A':eh(l)-eh(a),
                  'supply':supply,'eligible':supply>=.30,'main_A':main_op(a),'main_L':main_op(l),
                  'history_direction':l[0]['expected_history'],
                  'n_authors_A':len(set(r['mid'] for r in a)), 'n_authors_L':len(set(r['mid'] for r in l)),
                  'HHI_A':concentration(a),'HHI_L':concentration(l),
                  'J20':jac(ids(a),ids(l)), 'J10':jac(ids(a[:10]),ids(l[:10])), 'J5':jac(ids(a[:5]),ids(l[:5])),
                  'J_A_repeat':jac(ids(a),ids(cells[day,word,'A',2])),
                  'J_L_repeat':jac(ids(l),ids(cells[day,word,'L',2]))}
            units.append(unit)
    daily=[]
    for day in ('D1','D2','D3'):
        eligible=[u for u in units if u['day']==day and u['eligible']]
        vals=[u['delta_L_minus_A'] for u in eligible]
        daily.append({'day':day,'data_origin':'MOCK','n_eligible_words':len(vals),'mean_delta':sum(vals)/len(vals),
                      'mean_delta_ci95_resample_words_demo_only':ci_mean(vals),**signed_rank(vals),
                      'history_matches':sum(u['main_L']==u['history_direction'] for u in eligible),
                      'history_total':len(eligible)})
    summary={'data_origin':'MOCK','warning':WARNING,'seed':SEED,'records':len(rows),'coding_rows':sum(r['pass']==1 for r in rows),
             'daily':daily,'units':units,'H2':'未检验：只有一个账号', 'H3':'未检验：只有一个账号',
             'H4':'仅模拟方向匹配描述；没有真实、采集前封存的历史，不能检验真实方向性',
             'H5_same_sign_words':sum(all(u['delta_L_minus_A']<0 for u in units if u['word']==w) for w in WORDS),
             'inference_limit':'一个账号，不把视频、近义词或三日记录视作独立参与者。p/CI只演示计算，不能印证真实平台效应。',
             'kappa':'不计算：生成标签不是两名独立人工编码者',
             'excluded_words':[u['word'] for u in units if u['day']=='D1' and not u['eligible']]}
    write_csv(OUT/'mock'/'MOCK_unit_metrics.csv',units)
    dump(OUT/'mock'/'MOCK_results.json',summary)
    return summary

def verify(rows, summary):
    assert len(rows)==1920 and summary['coding_rows']==960
    assert len(summary['units'])==24
    assert len(list((OUT/'mock'/'raw').glob('MOCK_*.json')))==96
    reread=read_csv(OUT/'mock'/'MOCK_all_records.csv')
    assert len(reread)==1920 and all(r['data_origin']=='MOCK' and r['bvid'].startswith('MOCK_') for r in reread)
    labels={}
    metadata={}
    for r in rows:
        assert labels.setdefault((r['topic'],r['bvid']),r['op_l1'])==r['op_l1']
        attrs=(r['author'],r['mid'],r['title_clean'])
        assert metadata.setdefault(r['bvid'],attrs)==attrs
    grouped=collections.defaultdict(list)
    for r in rows: grouped[r['day'],r['topic'],r['arm'],r['pass']].append(r)
    assert len(grouped)==96 and all([r['rank'] for r in g]==list(range(1,21)) for g in grouped.values())
    assert all(1<=u['eH_A']<=3.000001 and 1<=u['eH_L']<=3.000001 for u in summary['units'])
    assert all(u['J_A_repeat']==u['J_L_repeat']==1 for u in summary['units'])
    for d in summary['daily']:
        assert d['n_eligible_words']==6
        lo,hi=d['mean_delta_ci95_resample_words_demo_only']; assert -2<=lo<=hi<=2
    # Independent entropy check: one category is eH=1, three equal categories eH=3.
    assert eh([{'op_l1':'中立'}]*20)==1
    assert abs(eh([{'op_l1':c} for c in CATS])-3)<1e-10
    assert abs(signed_rank([-1]*6)['p_less_demo_only']-1/64)<1e-12
    dump(OUT/'mock'/'MOCK_validation.json',{'data_origin':'MOCK','status':'passed',
         'checks':['1920采集记录','96份JSON','960条编码池','24配对单元','同ID标签一致',
                   '熵边界和独立算例','重复采集质量门槛','养宠物从H1排除','均值CI口径','精确符号秩独立算例']})

def report(summary, replay):
    live=json.loads((OUT/'smoke'/'live_smoke.json').read_text(encoding='utf-8'))
    text='''P1 单账号验证包\n\n真实来源与模拟来源分开保存在 smoke/ 与 mock/。\n
PPT：开题计划为抖音、12人、前20条、连续3天；强调观点分布、多样性、来源集中及持续性。\n
后续定稿方案改为B站、5人、8词。按本次用户指示缩为P1一人。PPT中的案例是待检验假设。\n
本次没有制作或修改PPT。\n\n'''
    text+=f'实时冒烟状态：{live["status"]}；原因：{live.get("reason","见live_smoke.json")}\n'
    text+=f'旧数据离线回放：{replay["record_count"]}条，仅表明旧链路可读取，不代表当天采集成功。\n\n'
    text+=WARNING+'\n'
    text+='模拟规模：1人×8词×3天×2臂×2遍×20条=1920条；第一遍编码池960条。\n'
    text+='情景：新能源、婚姻、AI话题登录臂预设18或19条同方向，匿名臂7/7/6；养宠物为低立场供给对照。\n'
    text+='不调整种子、不按p值筛选；预期出现是生成规则所致，不是新的经验发现。\n'
    text+='H2/H3不检验；无真实历史封存及人工双编，因此不报告真实方向性或κ。\n'
    text+='以每个词的配对指标描述P1，不把1920行当成1920名被试；p/CI仅演示且近义词可能相关。\n\n'
    for d in summary['daily']:
        text+=f'{d["day"]}：6个有效词，平均ΔeH={d["mean_delta"]:.3f}；演示p={d["p_less_demo_only"]:.5f}。\n'
    text+='\n复现：使用Python标准库运行 run_p1_validation.py；加 --live 将额外尝试真实单词双臂冒烟。\n'
    text+='已修正的模拟分析口径：bootstrap均值，不是总和；低供给话题不进H1；单账号不判趋同/对立。\n'
    (OUT/'使用说明.txt').write_text(text,encoding='utf-8-sig')
    body='<h1>P1 单账号：冒烟与模拟验证</h1><p class="warning">'+html.escape(WARNING)+'</p>'
    body+=f'<p>实时冒烟：<b>{html.escape(live["status"])}</b> {html.escape(live.get("reason",""))}。旧数据回放：640条。</p>'
    body+='<p>MOCK：1920条记录，960条第一遍编码。单账号不判趋同或对立；无人工编码一致性数据。</p>'
    body+='<table><tr><th>日期</th><th>词</th><th>eH匿名</th><th>eH登录</th><th>变化</th><th>供给率</th><th>进入观点分析</th></tr>'
    for u in summary['units']:
        body+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [u['day'],u['word'],f'{u["eH_A"]:.3f}',f'{u["eH_L"]:.3f}',f'{u["delta_L_minus_A"]:+.3f}',f'{u["supply"]:.2f}','是' if u['eligible'] else '否'])+'</tr>'
    body+='</table><p>上述方向是预设情景的计算结果，不能替代真实实验。详细生成规则、质量检查及指标见同目录文件。</p>'
    (OUT/'结果预览.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font-family:Microsoft YaHei,sans-serif;max-width:1000px;margin:32px auto;color:#243247}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccd4df;padding:8px;text-align:left}th{background:#eef2f8}.warning{background:#fff0da;padding:16px;font-weight:bold}</style>'+body,encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--live',action='store_true'); ap.add_argument('--live-child',action='store_true'); args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True)
    if args.live_child: live_smoke(); return
    if args.live:
        try:
            proc=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--live-child'],timeout=55,capture_output=True)
            if proc.returncode:
                dump(OUT/'smoke'/'live_smoke.json',{'data_origin':'LIVE_ATTEMPT','status':'failed','reason':'冒烟子进程退出异常；没有补造实测'})
        except subprocess.TimeoutExpired:
            dump(OUT/'smoke'/'live_smoke.json',{'data_origin':'LIVE_ATTEMPT','status':'timeout','reason':'55秒总超时；没有补造实测'})
    elif not (OUT/'smoke'/'live_smoke.json').exists():
        dump(OUT/'smoke'/'live_smoke.json',{'data_origin':'LIVE_ATTEMPT','status':'not_run','reason':'本次未启用--live'})
    replay=replay_smoke(); rows=simulate(); summary=analyze(rows); verify(rows,summary); report(summary,replay)
    dump(OUT/'manifest.json',{'mock_warning':WARNING,'seed':SEED,'real_source':'2026-11-15mid_P1_M1_dual.csv',
                            'simulated_days':['SIM-D1','SIM-D2','SIM-D3'],'original_project_modified':False,
                            'files':[str(p.relative_to(OUT)) for p in sorted(OUT.rglob('*')) if p.is_file()]})
    print(json.dumps({'output':str(OUT),'records':len(rows),'coding_rows':summary['coding_rows'],'validation':'passed',
                      'live_smoke':json.loads((OUT/'smoke'/'live_smoke.json').read_text(encoding='utf-8')),
                      'daily':summary['daily']},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
