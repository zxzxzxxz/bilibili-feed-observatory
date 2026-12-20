"""Summarize real collection without inventing stance codes; package no credentials."""
import sys
sys.dont_write_bytecode = True
import csv, collections, json, html, zipfile
from datetime import date
from pathlib import Path
from run_p1_validation import collector, jac, read_csv, write_csv, dump, WORDS, OUT

ROOT=Path(__file__).resolve().parent
DEST=ROOT/'outputs'/f'P1_live_{date.today().isoformat()}'

def main():
    mod=collector()
    source=DEST/'data'/f'{date.today().isoformat()}_P1_D1_dual.csv'
    rows=read_csv(source)
    units=[]
    for w in WORDS:
        cells={(a,p):sorted([r for r in rows if r['topic']==w and r['arm']==a and r['pass']==str(p)],key=lambda r:int(r['rank']))
               for a in ('A','L') for p in (1,2)}
        ids={k:[r['bvid'] for r in v] for k,v in cells.items()}
        complete=all(len(v)==20 for v in cells.values())
        j_a=jac(ids['A',1],ids['A',2]); j_l=jac(ids['L',1],ids['L',2])
        status='complete' if complete else 'missing_records'
        if complete:
            status='passed' if j_a==1 and j_l>=.8 else ('anon_unstable' if j_a!=1 else 'L_unstable')
        u={'data_origin':'LIVE','pid':'P1','day':'D1','word':w,'n_rows':sum(map(len,cells.values())),
           'status':status,'J_A_repeat':j_a,'J_L_repeat':j_l}
        for n in (5,10,20): u[f'J_LA_top{n}']=jac(ids['A',1][:n],ids['L',1][:n])
        u['overlap20']=len(set(ids['A',1])&set(ids['L',1]))
        for arm in ('A','L'):
            cnt=collections.Counter(r['mid'] for r in cells[arm,1]); total=sum(cnt.values())
            u[f'authors_{arm}']=len(cnt); u[f'HHI_{arm}']=sum((n/total)**2 for n in cnt.values()) if total else None
        units.append(u)
    raw_count=len(list((DEST/'raw').glob('*_Ap*.json')))+len(list((DEST/'raw').glob('*_Lp*.json')))
    summary={'data_origin':'LIVE','collected_date':date.today().isoformat(),'pid':'P1','record_count':len(rows),
             'raw_files':raw_count,'quality_counts':dict(collections.Counter(u['status'] for u in units)), 'units':units,
             'stance_analysis':'尚未编码；没有据标题自动生成立场结论',
             'scope':'单账号单日。不能检验跨人趋同/对立或三日持续性。登录状态相关差异不等同账号历史因果效应。'}
    write_csv(DEST/'LIVE_quality_metrics.csv',units); dump(DEST/'LIVE_summary.json',summary)
    assert len(rows)==640 and raw_count==32
    assert all(u['n_rows']==80 for u in units)
    assert not any(r['op_l1'] for r in rows)
    body=f'<h1>P1 单日真实采集</h1><p>{date.today().isoformat()}：{len(rows)}条记录，{raw_count}份原始JSON。</p>'
    body+='<p>这是平台真实返回数据。观点尚未人工编码；不与 MOCK 模拟数据合并。</p>'
    body+='<table><tr><th>搜索词</th><th>匿名复测J</th><th>登录复测J</th><th>登录/匿名J20</th><th>重合条数</th><th>质量状态</th></tr>'
    for u in units:
        body+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [u['word'],f'{u["J_A_repeat"]:.3f}',f'{u["J_L_repeat"]:.3f}',f'{u["J_LA_top20"]:.3f}',u['overlap20'],u['status']])+'</tr>'
    body+='</table><p>passed：匿名复测J=1且登录复测J≥0.8；anon_unstable：匿名复测未通过；L_unstable：登录复测未通过。</p>'
    body+='<p>未通过质量门槛的单元保留原始证据，应重采或从正式分析中排除。单账号不能判断跨人趋同/对立。</p>'
    (DEST/'真实采集预览.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font-family:Microsoft YaHei,sans-serif;max-width:1000px;margin:32px auto}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;padding:10px;text-align:left}th{background:#eaf1f9}</style>'+body,encoding='utf-8')
    for folder,name in [(DEST,'P1_真实采集.zip'),(OUT,'P1_冒烟与模拟数据.zip')]:
        target=ROOT/'outputs'/name
        with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(folder.rglob('*')):
                if p.is_file(): z.write(p,str(p.relative_to(folder)))
    print(json.dumps(summary,ensure_ascii=True,indent=2))

if __name__=='__main__':main()
