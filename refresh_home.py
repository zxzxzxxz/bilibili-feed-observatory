"""Refresh the shareable offline report as each new round closes, then exit."""
from analyze_home import *
from statistics import mean
import time, traceback, zipfile, csv, io
def table(d):
    out=io.StringIO(newline='')
    w=csv.writer(out)
    w.writerow(['计划时间','是否有效','无效原因','组别','实际请求时间','原始位','广告','其他排除','可用','前10共同视频','15分钟作者重现率','15分钟视频重现率','5分钟作者重现率','5分钟视频重现率'])
    main={r['time']:r for r in d['rounds']}
    fast={r['time']:r for r in d['fast']['rounds']}
    for t in sorted(main.keys()|fast.keys()):
        r=main.get(t) or fast[t]
        for g in 'LA':
            a=r[g]
            indices=[((s[t][g]['metrics'] or {}).get(k) if t in s else None) for s in (main,fast) for k in ('author','video')]
            w.writerow([t,'是' if r['valid'] else '否',r['reason'],'登录' if g=='L' else '匿名',a['at'],len(a['grid']),a['ads'],a['other'],a['n'],r['common'],*indices])
    return '\ufeff'+out.getvalue().replace('\r\n','\n')
def summary(d):
    if 'fast' in d:
        total=d['overall']
        both=d['rounds'][:3]+d['fast']['rounds']
        ok=sum(r['valid'] for r in both)
        missing='、'.join(r['time']+' '+r['reason'] for r in both if not r['valid']) or '无'
        intro=f"茧房观察室　已执行 {total['n']}/43 轮，有效配对 {ok} 轮，共 {total['slots']} 个位置，按采样时间去重。\n无效时间点　{missing}\n两序列共用 13:45 及以后的原计划点，请勿把样本量相加。"
        for g,label in [('L','登录'),('A','匿名')]:
            t=total[g]
            intro+=f"\n{label}组　{t['n']} 个可用视频位，{t['unique']} 条不同视频，来自 {t['authors']} 位作者。"
        intro+='\n\n同一视频出现较少，只能说明视频更新较快。不同作者可能表达相似观点，本次观察不足以判断是否存在长期信息茧房。'
        return intro+"\n\n【15 分钟原计划】\n"+summary({k:v for k,v in d.items() if k!='fast'})+"\n\n【5 分钟加测】\n"+summary(d['fast'])
    valid=[r for r in d['rounds'] if r['valid']]
    pairs=[r for r in valid if r['L']['metrics'] and r['A']['metrics']]
    n=sum(len(r[g]['grid']) for r in d['rounds'] for g in 'LA')
    heading='窗口观察' if d['status']=='finished' and len(valid)>=14 and len(pairs)>=12 else '阶段观察'
    lines=[f'B 站首页推荐实验｜{heading}',f'记录截至 {d["updated"]}，计划结束 {d["end"]}。',
           f'共记录 {len(d["rounds"])}/{len(d["times"])} 轮，{n} 个原始位置，{len(valid)} 个有效配对，{len(pairs)} 次连续比较。']
    for key,title in [('author','作者重现率'),('video','视频重现率'),('allAuthor','全部可用位作者重现率'),('words','标题相似度')]:
        subset=[r for r in pairs if all(r[g]['metrics'][key] is not None for g in 'LA')]
        if subset:
            l,a=[mean(r[g]['metrics'][key] for r in subset) for g in 'LA']
            lines.append(f'{title}　登录 {l:.1%}，匿名 {a:.1%}，登录减匿名 {(l-a)*100:+.1f} 个百分点。')
    if pairs:
        gaps=[r['L']['metrics']['author']-r['A']['metrics']['author'] for r in pairs]
        lines.append(f'登录组作者重现率较高 {sum(v>0 for v in gaps)} 次，较低 {sum(v<0 for v in gaps)} 次，持平 {gaps.count(0)} 次。')
        q=[r for r in pairs if not any(r[g]['metrics']['sameList'] for g in 'LA')]
        lines.append(f"同序整份视频列表重复　登录 {d['totals']['L']['identical']} 次，匿名 {d['totals']['A']['identical']} 次。")
        if q:
            l,a=[mean(r[g]['metrics']['author'] for r in q) for g in 'LA']
            lines.append(f"事后检查　排除任一组整份重复，剩余 {len(q)} 次比较，作者重现率为登录 {l:.1%}、匿名 {a:.1%}。")
    lines.extend(['','这些结果来自一名用户的短时配对，热门内容、缓存和刷新都可能造成重复。不能据此判定长期观点收窄。','搜索对照是 2026 年 12 月 11 日的另一批独立样本，使用标题和简介的模型预标注。','打开同目录的信息茧房观察室.html 即可离线演示，图表和导出功能已内置。'])
    return '\n'.join(lines)
def publish():
    d=build()
    write(SHARE/'本次发现.txt',summary(d))
    write(SHARE/'全部时间点.csv',table(d))
    target=SHARE.parent/'茧房观察室_分享包.zip'
    tmp=target.with_suffix('.part')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
        for name in ['信息茧房观察室.html','本次发现.txt','实验数据.json','全部时间点.csv']:
            z.write(SHARE/name,name)
    with zipfile.ZipFile(tmp) as z:
        assert not z.testzip()
    tmp.replace(target)
    return d
def follow():
    end=datetime.fromisoformat(read(DIR/'plan.json')['end']).timestamp()+300
    last=None
    while time.time()<end:
        try:
            state=read(DIR/'status.json')
            rev=(state['attempts'],state['status'],*(p.stat().st_mtime_ns for p in [SITE/'index.html',SITE/'app.js',SITE/'style.css',FAST/'status.json']))
            if rev!=last:
                d=publish()
                write(FAST/'report_status.json',json.dumps({'attempts':d['overall']['n'],'status':d['status'],'time':datetime.now(TZ).isoformat()}))
                last=rev
                if d['status']!='running':return
        except Exception:
            write(FAST/'refresh_error.txt',traceback.format_exc())
        time.sleep(12)
if __name__=='__main__':
    import sys
    if '--follow' in sys.argv:follow()
    else:print(summary(publish()))

