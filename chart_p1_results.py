"""Publication-style charts from existing real P1 data; no simulated observations."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.runtime_plot'))
import csv, hashlib, html, json, statistics, zipfile, os
os.environ['MPLCONFIGDIR']=str(ROOT/'.plot_cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager
from run_p1_validation import read_csv, jac

OUT=ROOT/'outputs'/'P1_charts'
BLUE='#2869A8'; ORANGE='#C66B24'; GRAY='#6C7885'; INK='#243448'; GRID='#E1E7ED'

def read(path): return json.loads((ROOT/path).read_text(encoding='utf-8'))

def setup():
    fontManager.addfont('C:/Windows/Fonts/msyh.ttc')
    name=FontProperties(fname='C:/Windows/Fonts/msyh.ttc').get_name()
    plt.rcParams.update({'font.family':name,'font.size':11,'axes.unicode_minus':False,
                         'axes.spines.top':False,'axes.spines.right':False,
                         'axes.labelcolor':INK,'text.color':INK,'xtick.color':INK,'ytick.color':INK,
                         'axes.titleweight':'normal','savefig.facecolor':'white','svg.fonttype':'none'})

def style(ax):
    ax.grid(axis='x',color=GRID,lw=.8); ax.set_axisbelow(True)
    ax.spines['left'].set_visible(False); ax.spines['bottom'].set_color(GRID)
    ax.tick_params(axis='y',length=0)

def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=240,metadata={'Description':'P1 real observations only; no mock data'})
    fig.savefig(OUT/(name+'.svg'))
    plt.close(fig)

def chart1(units):
    fig,ax=plt.subplots(figsize=(10.7,6.7))
    fig.subplots_adjust(left=.18,right=.96,bottom=.22,top=.80)
    ys=list(range(len(units)))
    for i,u in enumerate(units):
        ax.plot([u['J_LA_top20'],u['J_L_repeat']],[i,i],color=GRID,lw=3,zorder=1)
    ax.scatter([u['J_LA_top20'] for u in units],ys,color=ORANGE,s=65,marker='s',label='登录 vs 匿名',zorder=3)
    ax.scatter([u['J_L_repeat'] for u in units],ys,color=BLUE,s=70,label='登录自身复测',zorder=3)
    for i,u in enumerate(units):
        ax.annotate(f'{u["J_LA_top20"]:.3f}',(u['J_LA_top20'],i),xytext=(0,-17),textcoords='offset points',ha='center',fontsize=9,color=INK)
        ax.annotate(f'{u["J_L_repeat"]:.3f}',(u['J_L_repeat'],i),xytext=(0,9),textcoords='offset points',ha='center',fontsize=9,color=INK)
    ax.axvline(.8,color=GRAY,lw=1.2,ls='--')
    ax.text(.8,-.77,'登录复测门槛 0.80',ha='center',fontsize=9,color=GRAY)
    ax.axvline(1,color=GRAY,lw=1.2)
    ax.text(1,-.77,'匿名复测 1.00',ha='center',fontsize=9,color=GRAY)
    ax.set(yticks=ys,yticklabels=[u['word'] for u in units],xlim=(0,1.09),ylim=(-.6,7.6),xlabel='前20条结果的 Jaccard 重合度（0 = 无重合，1 = 集合相同）')
    ax.invert_yaxis(); style(ax)
    ax.legend(loc='upper left',bbox_to_anchor=(0,-.12),frameon=False,ncol=2)
    fig.suptitle('登录与匿名结果差异明显，登录结果自身也在波动',x=.05,y=.96,ha='left',fontsize=17)
    fig.text(.05,.90,'P1 单日真实采集 · 8个词 × 双臂 × 两遍 · 32次请求，640条结果位记录',fontsize=11,color=GRAY)
    fig.text(.05,.035,'8个词的匿名复测均为1.000；登录复测均低于0.80。低重合度不等同于观点单一。',fontsize=10,color=GRAY)
    save(fig,'01_搜索差异与复测稳定性')

def chart2(comparison):
    fig,ax=plt.subplots(figsize=(10.7,5.6))
    fig.subplots_adjust(left=.22,right=.96,bottom=.25,top=.78)
    kinds=['AA','LL','AL']; labels=['匿名自身复测','登录自身复测','登录 vs 匿名']
    for method,color,offset,marker,label in [('unsigned',BLUE,-.12,'o','原请求'),('signed',ORANGE,.12,'s','签名请求')]:
        vals=comparison['stats'][method]
        for i,kind in enumerate(kinds):
            v=vals[kind]; y=i+offset
            ax.hlines(y,v['min'],v['max'],color=color,lw=2.5)
            ax.scatter([v['median']],[y],s=75,marker=marker,color=color,label=label if i==0 else None,zorder=3)
            ax.annotate(f'{v["median"]:.3f}',(v['median'],y),xytext=(8,0),textcoords='offset points',va='center',fontsize=10,
                        bbox={'facecolor':'white','edgecolor':'none','pad':1.5})
    ax.axvline(.8,ls='--',color=GRAY,lw=1.2)
    ax.text(.8,-.52,'复测门槛 0.80',ha='center',fontsize=9,color=GRAY)
    ax.set(yticks=range(3),yticklabels=labels,xlim=(0,1.12),ylim=(-.4,2.4),xlabel='前20条结果的 Jaccard 重合度')
    ax.invert_yaxis(); style(ax)
    ax.legend(loc='upper left',bbox_to_anchor=(0,-.18),frameon=False,ncol=2)
    fig.suptitle('补充请求签名后，登录排序仍未达到稳定性门槛',x=.05,y=.96,ha='left',fontsize=17)
    fig.text(.05,.89,'新能源汽车 · 固定16次交错请求 · 每种请求方式、每种登录状态各重复4次',fontsize=11,color=GRAY)
    fig.text(.05,.055,'点为两两重合度的中位数；横线为最小—最大值，并非置信区间。',fontsize=10,color=GRAY)
    fig.text(.05,.017,'每种方式含6个匿名复测对、6个登录复测对及16个跨状态对；这些对共享请求，不是独立被试。',fontsize=9,color=GRAY)
    save(fig,'02_签名请求对照')

def chart3(units):
    fig,ax=plt.subplots(figsize=(10.7,6.4))
    fig.subplots_adjust(left=.18,right=.95,bottom=.20,top=.79)
    for i,u in enumerate(units):
        ax.plot([u['HHI_A'],u['HHI_L']],[i,i],color=GRAY,lw=1.5,alpha=.55)
    ax.scatter([u['HHI_A'] for u in units],range(8),s=70,facecolors='white',edgecolors=BLUE,lw=1.7,label='匿名',zorder=3)
    ax.scatter([u['HHI_L'] for u in units],range(8),s=65,color=ORANGE,marker='s',label='登录',zorder=4)
    ax.set(yticks=range(8),yticklabels=[u['word'] for u in units],xlim=(0,.09),xlabel='作者来源集中度 HHI（越大越集中；横轴从0起）')
    ax.invert_yaxis(); style(ax)
    ax.legend(loc='upper left',bbox_to_anchor=(0,-.12),frameon=False,ncol=2)
    fig.suptitle('来源集中度有升有降，未呈现一致变化方向',x=.05,y=.96,ha='left',fontsize=17)
    fig.text(.05,.89,'同一批P1单日数据 · 每词第一遍、每臂前20条 · 仅作描述性比较',fontsize=11,color=GRAY)
    fig.text(.05,.035,'包含推广位，按作者mid汇总；来源集中度不代表观点多样性。',fontsize=10,color=GRAY)
    save(fig,'03_作者来源集中度')

def main():
    OUT.mkdir(parents=True,exist_ok=True); setup()
    source_paths=['outputs/P1_live_2026-12-11/LIVE_summary.json','outputs/P1_signed_comparison/comparison.json',
                  'outputs/P1_reliability_diagnostic/LIVE_diagnostic_summary.json','outputs/P1_improvement_review/review.json']
    live,comparison,diagnostic,review=[read(p) for p in source_paths]
    assert live['data_origin']==comparison['data_origin']==diagnostic['data_origin']=='LIVE'
    units=live['units']
    rows=read_csv(ROOT/'outputs/P1_live_2026-12-11/data/2026-12-11_P1_D1_dual.csv')
    # Recompute chart values independently from the saved CSV before drawing.
    for u in units:
        cells={(a,p):[r for r in rows if r['topic']==u['word'] and r['arm']==a and r['pass']==str(p)] for a in ('A','L') for p in (1,2)}
        ids=lambda key:[r['bvid'] for r in cells[key]]
        assert abs(jac(ids(('L',1)),ids(('L',2)))-u['J_L_repeat'])<1e-12
        assert abs(jac(ids(('A',1)),ids(('L',1)))-u['J_LA_top20'])<1e-12
        for arm in ('A','L'):
            from collections import Counter
            counts=Counter(r['mid'] for r in cells[arm,1]); n=len(cells[arm,1])
            assert abs(sum((v/n)**2 for v in counts.values())-u['HHI_'+arm])<1e-12
    chart1(units); chart2(comparison); chart3(units)
    increased=sum(u['HHI_L']>u['HHI_A']+1e-10 for u in units)
    decreased=sum(u['HHI_L']<u['HHI_A']-1e-10 for u in units)
    summary={'source':'current_real_P1_only','date':'2026-12-11','primary':{'requests':32,'records':640,'words':8},
             'diagnostic':{'requests':8,'records':160},'signed_comparison':{'requests':16,'records':320},
             'total_requests':56,'total_result_positions':1120,'independent_participants':1,'days':1,
             'live_J_LA_range':[min(u['J_LA_top20'] for u in units),max(u['J_LA_top20'] for u in units)],
             'live_J_L_repeat_range':[min(u['J_L_repeat'] for u in units),max(u['J_L_repeat'] for u in units)],
             'HHI_increased_words':increased,'HHI_decreased_words':decreased,'HHI_unchanged_words':8-increased-decreased,
             'formal_quality_passed_words':sum(u['status']=='passed' for u in units),
             'stance_coding_completed':348-review['coding_status']['incomplete'],
             'conclusion':'观测到登录状态相关的结果差异及登录态排序波动；信息茧房尚不可判定。',
             'sources':[{ 'path':p,'sha256':hashlib.sha256((ROOT/p).read_bytes()).hexdigest()} for p in source_paths]}
    (OUT/'chart_data.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    with (OUT/'逐词实测指标.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(units[0])); writer.writeheader(); writer.writerows(units)
    table='<table><thead><tr><th>搜索词</th><th>匿名复测J</th><th>登录复测J</th><th>登录/匿名J</th><th>重合条数/20</th><th>质量门槛</th></tr></thead><tbody>'
    for u in units:
        table+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [u['word'],f'{u["J_A_repeat"]:.3f}',f'{u["J_L_repeat"]:.3f}',f'{u["J_LA_top20"]:.3f}',u['overlap20'],'未通过'])+'</tr>'
    table+='</tbody></table>'
    body='<h1>同词搜索差异：P1实测图表与结论</h1><p class="meta">2026-12-11 · 一个账号、一天 · 本报告仅展示真实采集，不混入模拟数据或旧模型预标注。</p>'
    body+='<p class="lead">已观察到登录状态相关的搜索结果差异，但尚不能判定存在信息茧房。</p>'
    body+='<h2>数据范围</h2><table><tr><th>阶段</th><th>请求数</th><th>结果位记录</th><th>用途</th></tr><tr><td>8词双臂采集</td><td>32</td><td>640</td><td>主要描述数据</td></tr><tr><td>固定词交错复测</td><td>8</td><td>160</td><td>诊断状态内波动</td></tr><tr><td>签名／原请求对照</td><td>16</td><td>320</td><td>排查签名实现影响</td></tr><tr><td>合计</td><td>56</td><td>1120</td><td>包括重复采集，不是1120个独立样本</td></tr></table>'
    body+='<h2>1．结果有差异，复测也有波动</h2><img src="01_搜索差异与复测稳定性.png" alt="8个词登录与匿名重合度较低，登录自身复测均低于0.80">'
    body+='<p>主采集的登录／匿名J为0.053–0.176，前20条共有2–6条重合；匿名两遍的集合完全一致。登录两遍J为0.212–0.739，8个词全部低于方案0.80门槛。数据可保留作描述和诊断，不应包装成通过质量检查的验证性实验。</p>'+table
    body+='<h2>2．签名并未消除波动</h2><img src="02_签名请求对照.png" alt="补签名前后匿名复测均为1，登录复测中位数分别为0.430和0.484">'
    body+='<p>登录复测J中位数从0.430变为0.484，仍明显低于0.80；在这轮固定对照中，未见签名解决排序稳定性。横线表示最小到最大范围，不是95%置信区间；各两两对比共享请求。</p>'
    body+='<h2>3．来源集中度没有一致方向</h2><img src="03_作者来源集中度.png" alt="逐词作者集中度对比，各词变化方向不一致">'
    body+=f'<p>8个词中，来源HHI有{increased}个升高、{decreased}个降低、{8-increased-decreased}个基本不变。该指标描述作者来源，不能替代观点多样性；此处不作显著性或人群推断。</p>'
    body+='<h2>结论可以写到哪一步</h2><table><tr><th>判断</th><th>当前证据</th></tr><tr><td>登录与匿名的结果集合不同</td><td>支持：同词配对结果重合较低</td></tr><tr><td>差异完全由账号历史引起</td><td>不能确认：内容池、实验分组等因素尚未排除</td></tr><tr><td>登录后观点更单一</td><td>尚未检验：348个编码单元仍未完成内容立场编码</td></tr><tr><td>观点偏向连续多日持续</td><td>尚未检验：只有一天数据</td></tr><tr><td>不同人趋同或对立</td><td>不能检验：只有一个账号</td></tr><tr><td>信息茧房存在或不存在</td><td>均不可据此判定</td></tr></table>'
    body+='<h2>可直接用于汇报的结论</h2><blockquote>本研究对一个B站账号进行了同词搜索的登录／匿名配对观察及重复测量。结果显示，登录状态与搜索结果集合存在明显关联，但登录态排序自身也有较大波动，补充请求签名未使其达到预设稳定性标准。来源集中度的变化方向不一致。由于真实内容的观点编码和跨日观察尚未完成，现阶段只能报告搜索结果差异与排序波动，不能将其直接解释为信息茧房，也不能据此否定信息茧房。</blockquote>'
    body+='<h2>后续证据</h2><p>先完成固定40条独立双编试测及一致性检验，再评价重复采样中的观点分布，而非只看视频ID是否相同；跨日记录需在不同日期完成。原来的0.80视频集合稳定性门槛若需修订，应另立探索性版本并说明理由，不能事后把未通过写成通过。</p>'
    body+='<details><summary>来源与使用说明</summary><p>来源：P1单日LIVE_summary.json；固定诊断LIVE_diagnostic_summary.json；签名对照comparison.json；改进自测review.json。精确路径与校验值见chart_data.json。图表中的合计不包含先前单词冒烟的80条记录，也不包含旧数据或MOCK。PNG适合直接插入文档，SVG可缩放。15项自测通过只说明所覆盖实现检查通过，不代表研究假设成立。</p></details>'
    css='body{font-family:Microsoft YaHei,Arial,sans-serif;color:#243448;max-width:1120px;margin:40px auto;padding:0 24px;line-height:1.75}h1{font-size:30px;line-height:1.35}h2{font-size:23px;margin:36px 0 12px}.meta{color:#647487}.lead{font-size:20px;font-weight:600}img{width:100%;height:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:10px 12px;border-bottom:1px solid #dce4ec}th{background:#eef3f8}blockquote{margin:20px 0;padding:18px 22px;background:#f1f5f9;border-left:3px solid #2869a8}details{margin-top:30px} @media(max-width:650px){body{padding:0 12px;margin:22px auto}table{font-size:12px}th,td{padding:6px}h1{font-size:24px}} @media print{body{max-width:none;margin:0}h2{break-after:avoid}img,table,blockquote{break-inside:avoid}}'
    (OUT/'图表与结论.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P1实测图表与结论</title><style>'+css+'</style><body>'+body+'</body></html>',encoding='utf-8')
    (OUT/'结论摘要.txt').write_text('当前结论：登录状态相关的搜索结果差异明显，但信息茧房尚不可判定。\n主要数据：单账号单日，8个词，32次请求、640条结果位记录。登录与匿名J=0.053–0.176；登录复测J=0.212–0.739，8词均未通过0.80门槛。\n补充诊断：8次请求160条；签名对照：16次请求320条。三组共56次请求、1120条结果位记录，并非1120个独立样本。\n签名对照：登录复测J中位数原请求0.430、签名0.484，未解决稳定性问题。\n来源HHI：4词升高、2词降低、2词不变，没有一致方向。\n局限：无完成的观点编码，无跨日持续性证据，只有一个账号；不能判定茧房存在或不存在。\n本包不包含模拟数据，也未将旧模型预标注作为当前账号的实测观点结果。\n',encoding='utf-8-sig')
    # Package after visual inspection in a separate call, so fixes cannot leave an old ZIP.
    print(json.dumps(summary,ensure_ascii=True,indent=2))

if __name__=='__main__':main()
