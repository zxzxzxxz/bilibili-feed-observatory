"""Report all four added rounds, without merging/selecting earlier observations."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.runtime_plot'))
import html, io, json, shutil, unittest, zipfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from chart_p1_results import setup, style
from report_screen_v2 import COLORS, CN
from run_p1_validation import write_csv
import test_more_rounds
OUT=ROOT/'outputs'/'P1_more_rounds_01'

def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=220,metadata={'Description':'Four fixed same-day real repeats; single-model visible-text prelabels; all rounds retained'})
    fig.savefig(OUT/(name+'.svg')); plt.close(fig)

def charts(d):
    setup(); fig,axes=plt.subplots(4,2,figsize=(12,12),sharex=True,sharey=True)
    fig.subplots_adjust(left=.08,right=.97,top=.87,bottom=.13,hspace=.52,wspace=.18)
    for ax,(word,result) in zip(axes.flat,d['results'].items()):
        for arm,color,marker in [('A','#2869A8','o'),('L','#B75B49','s')]:
            ys=[r['negative_share_'+arm] for r in result['rounds']]
            ax.plot([1,2,3,4],ys,color=color,lw=1.7,alpha=.8)
            for r,y in zip(result['rounds'],ys):
                valid=r[arm]['valid']
                ax.scatter(r['round'],y,s=40,marker=marker,facecolors=color if valid else 'white',edgecolors=color,lw=1.4,zorder=3)
        ax.set_title(word+f'（L有效{result["n_valid_L_rounds"]}/4）',loc='left',fontsize=12,pad=9)
        ax.set(ylim=(-.03,1.03),xlim=(.8,4.2),xticks=[1,2,3,4],yticks=[0,.25,.5,.75,1])
        ax.set_yticklabels(['0%','25%','50%','75%','100%']); ax.grid(axis='y',color='#E1E7ED',lw=.7)
        ax.spines['left'].set_color('#D6DEE7'); ax.spines['bottom'].set_color('#D6DEE7')
    fig.suptitle('追加4轮：逐词负向文本占比（单模型预标注）',x=.045,y=.97,ha='left',fontsize=18)
    fig.text(.045,.925,'分母为相关非推广文本，包含未知U；同日重复结果集，不是独立参与者。',color='#617184',fontsize=11)
    fig.legend(handles=[Line2D([],[],color='#2869A8',marker='o',label='匿名A'),Line2D([],[],color='#B75B49',marker='s',label='登录L'),
                        Line2D([],[],color='#617184',marker='o',markerfacecolor='white',linestyle='none',label='空心：该轮资料不足，仅描述')],
               loc='lower left',bbox_to_anchor=(.07,.055),ncol=3,frameon=False)
    fig.text(.045,.025,'横轴为本批轮次1–4；原批两遍不合并到这些曲线。比例差不等同观点收窄或算法因果效应。',color='#617184',fontsize=10)
    save(fig,'01_四轮负向占比')
    fig,ax=plt.subplots(figsize=(12,14.5)); fig.subplots_adjust(left=.20,right=.97,top=.88,bottom=.10)
    rows=[(w,r) for w,result in d['results'].items() for r in result['rounds']]
    for i,(word,r) in enumerate(rows):
        m=r['L']; left=0
        for code in ('P','N','M','U','excluded'):
            n=m['counts'][code] if code!='excluded' else 20-m['n']
            if n:
                ax.barh(i,n,left=left,color=COLORS[code],height=.65,hatch='///' if code=='U' else None,edgecolor='white',lw=.3)
                if n>=2:ax.text(left+n/2,i,str(n),ha='center',va='center',fontsize=9,color='white' if code in ('P','N','M') else '#243448')
            left+=n
        assert left==20
        ax.text(20.3,i,'n='+str(m['n']),va='center',fontsize=8.5,color='#617184')
    ax.set(yticks=range(32),yticklabels=[(w if r['round']==1 else '')+f' R{r["round"]}' for w,r in rows],
           xlim=(0,22),xticks=[0,5,10,15,20],xlabel='原前20个结果位；n为扣除灰色排除项后的文本数')
    ax.invert_yaxis(); style(ax); ax.tick_params(axis='y',labelsize=10)
    ax.legend(handles=[Patch(facecolor=COLORS[c],label=CN[c],hatch='///' if c=='U' else None) for c in ('P','N','M','U','excluded')],
              frameon=False,ncol=5,loc='upper left',bbox_to_anchor=(-.02,-.045),fontsize=10)
    fig.suptitle('登录态4轮全部构成：正向、负向、中立、未知与排除项',x=.045,y=.97,ha='left',fontsize=17)
    fig.text(.045,.93,'真实结果位＋单模型标题/简介预标注；没有填补模拟数据或虚构人工双编。',color='#617184',fontsize=11)
    fig.text(.045,.02,'本批4轮单独汇总。单侧判定仍需资料门槛、未知稳健下界、同向占比及所有轮次构成复现共同满足。',color='#617184',fontsize=10)
    save(fig,'02_登录态四轮全部构成')

def main():
    d=json.loads((OUT/'four_round_results.json').read_text(encoding='utf-8'))
    assert d['records']==1280 and d['rounds']==4
    log=io.StringIO(); tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_more_rounds))
    assert tests.wasSuccessful(); (OUT/'test_log.txt').write_text(log.getvalue(),encoding='utf-8')
    charts(d)
    rows=[]
    for word,r in d['results'].items():
        vals=[f'{q["negative_share_L"]:.1%}' for q in r['rounds']]
        rows.append({'搜索词':word,'L有效轮数':r['n_valid_L_rounds'],'L单轮单侧次数':r['n_single_side_L_rounds'],
                     '第1轮L负向占比':vals[0],'第2轮L负向占比':vals[1],'第3轮L负向占比':vals[2],'第4轮L负向占比':vals[3],
                     'L最大构成TV':r['max_pairwise_L_TV'],'结果':r['status'],'较匿名更单侧':r['more_one_sided_than_anon']})
    write_csv(OUT/'逐词四轮结果.csv',rows)
    header='<tr>'+''.join('<th>'+html.escape(k)+'</th>' for k in rows[0])+'</tr>'
    table='<table>'+header+''.join('<tr>'+''.join('<td>'+html.escape(f'{v:.3f}' if isinstance(v,float) else str(v))+'</td>' for v in r.values())+'</tr>' for r in rows)+'</table>'
    flags=[w for w,r in d['results'].items() if r['repeated_signal']]
    body='<h1>P1追加4轮复测：全部结果与初筛结论</h1>'
    body+='<p class="meta">64次搜索、1280条真实结果位 · 8词×4轮×A/L双臂 · 同日复测，单模型可见文本预标注</p>'
    body+=f'<p class="lead">本批达到四轮重复单侧条件：{len(flags)}个词。全部轮次及资料不足情况如下。</p>'
    body+='<p>本次先固定4轮计划再采集，奇数轮A→L、偶数轮L→A；未换词、补指纹、挑轮次或按阳性延长。原批两遍未并入新4轮。各状态每轮20条；n排除推广、影视和无关项，但保留未知U。</p>'
    body+='<h2>逐词四轮汇总</h2><div class="scroll">'+table+'</div><p>“L有效”同时要求相关文本≥10、可判定率≥70%、方向性文本≥6。四轮均有效、均同向稳健单侧且最大TV≤0.15，才标重复单侧；材料不足不当阴性。</p>'
    body+='<h2>与同时段匿名结果比较</h2><img src="01_四轮负向占比.png" alt="8词四轮登录匿名负向占比变化">'
    body+='<h2>AI与就业：复核前批的负向偏移线索</h2><table><tr><th>本批轮次</th><th>匿名负向/n</th><th>登录负向/n</th><th>L−A</th><th>A/L资料均有效</th></tr>'
    ai=d['results']['AI与就业']
    for q in ai['rounds']:
        body+='<tr><td>'+str(q['round'])+'</td>'+''.join('<td>'+str(q[k]['counts']['N'])+'/'+str(q[k]['n'])+f'（{q["negative_share_"+k]:.1%}）</td>' for k in ('A','L'))+f'<td>{q["negative_gap"]*100:+.1f}个百分点</td><td>{"是" if q["both_cells_valid"] else "否，仅描述"}</td></tr>'
    body+='</table><p>这张表报告四轮全部比例，不选择最高一轮。负向占比差只描述可见文本；不直接证明观点闭合，也不能排除模型误标或标题与正文不一致。</p>'
    other=d['results']['AI取代工作']
    body+='<h2>AI取代工作：新批的负向偏移</h2><table><tr><th>本批轮次</th><th>匿名负向/n</th><th>登录负向/n</th><th>L−A</th><th>A/L资料均有效</th></tr>'
    for q in other['rounds']:
        body+='<tr><td>'+str(q['round'])+'</td>'+''.join('<td>'+str(q[k]['counts']['N'])+'/'+str(q[k]['n'])+f'（{q["negative_share_"+k]:.1%}）</td>' for k in ('A','L'))+f'<td>{q["negative_gap"]*100:+.1f}个百分点</td><td>{"是" if q["both_cells_valid"] else "否，仅描述"}</td></tr>'
    body+='</table>'
    pet=d['results']['养宠物']
    body+='<h2>养宠物：正向单侧是否重复</h2><table><tr><th>本批轮次</th><th>登录正向/n</th><th>负向/n</th><th>未知数</th><th>单轮单侧条件</th></tr>'
    for q in pet['rounds']:
        m=q['L']; c=m['counts']; flag=pet['single_side_each'][q['round']-1]
        body+=f'<tr><td>{q["round"]}</td><td>{c["P"]}/{m["n"]}（{c["P"]/m["n"]:.1%}）</td><td>{c["N"]}/{m["n"]}</td><td>{c["U"]}</td><td>{"达到" if flag else "未达到"}</td></tr>'
    body+='</table><p>报告所有4轮。只有部分轮次达到条件，不能删去其余轮次后称持续单侧；匿名样本若资料不足，也不能作账号特异性归因。</p>'
    body+='<h2>登录态完整构成</h2><img src="02_登录态四轮全部构成.png" alt="登录四轮每词全部20个位置构成">'
    body+='<h2>主结论与剩余边界</h2><ul>'
    for status,n in d['status_counts'].items():body+='<li>'+html.escape(status)+'：'+str(n)+'词。</li>'
    body+='</ul><p>本批只提供同日复现证据。尚无不同日期的持续性，也没有独立人工双编、完整视频编码或采集前观看历史。即便某词出现重复单侧，也只能作为当天标题曝光风险线索；未见线索不能排除信息茧房。</p>'
    old=json.loads((ROOT/'outputs'/'P1_screen_v2'/'screen_results.json').read_text(encoding='utf-8'))
    old_ai=old['results']['AI与就业']['cells']; old_gaps=[]
    for ps in ('1','2'):
        a,l=old_ai['A'+ps],old_ai['L'+ps]
        old_gaps.append(l['counts']['N']/l['n']-a['counts']['N']/a['n'])
    gaps=[q['negative_gap'] for q in ai['rounds']]; other_gaps=[q['negative_gap'] for q in other['rounds']]
    body+=f'<h2>本轮可写入汇报的结论</h2><blockquote>追加的4轮同日复测均保留。“AI与就业”登录相对匿名的负向文本占比差为{min(gaps)*100:.1f}–{max(gaps)*100:.1f}个百分点，方向仍为正，但弱于前批的{min(old_gaps)*100:.1f}–{max(old_gaps)*100:.1f}个百分点，说明偏移幅度并非固定。“AI取代工作”本批四轮均出现负向占比增加，差值为{min(other_gaps)*100:.1f}–{max(other_gaps)*100:.1f}个百分点。养宠物只有{pet["n_single_side_L_rounds"]}/4轮达到正向单侧条件。整体有可重复的话题方向偏移，但尚没有词满足本批四轮同向稳健单侧曝光标准，不能据此确认长期信息茧房。</blockquote>'
    body+='<h2>全部阈值敏感性</h2><table><tr><th>稳健单侧下界</th><th>最大TV≤0.10</th><th>最大TV≤0.15</th><th>最大TV≤0.20</th></tr>'
    for threshold in (.7,.8,.9):
        body+='<tr><td>'+str(threshold)+'</td>'+''.join('<td>'+str(x['n_flagged'])+'词</td>' for x in d['sensitivity'] if x['dominance']==threshold)+'</tr>'
    body+='</table><p>仍要求四轮有效、同向、每轮该方向占有效文本≥50%。主结论使用0.80/0.15，不选阳性较多的组合。</p>'
    body+='<h2>数据与标注追溯</h2>'
    body+=f'<p>{d["n_unique_evidence"]}份去重文本证据中，{d["n_reused_exact_evidence"]}份按完全一致的词、标题、简介、标签和类型复用旧模型编码；{d["n_new_prelabels"]}份新文本另行预标注。真实观测与模型标签分开记录，κ未计算。</p>'
    body+='<p>原始返回见raw/；64个结果集计数见cell_metrics_64.csv；所有新旧文本编码见MODEL_all_evidence_labels.csv；新文本的逐条理由见new_decisions.txt；计划、快照、来源校验值保留在plan.json及freeze.json。</p>'
    css='body{font-family:Microsoft YaHei,Arial,sans-serif;max-width:1250px;margin:36px auto;padding:0 24px;line-height:1.8;color:#243448}h1{font-size:29px}h2{font-size:23px;margin-top:32px}.meta{color:#617184}.lead{font-size:20px;font-weight:600}img{width:100%;height:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px;border-bottom:1px solid #dce4ec;text-align:left;vertical-align:top}th{background:#eef3f8}.scroll{overflow-x:auto}@media(max-width:650px){body{padding:0 12px}.scroll table{min-width:1050px}}'
    (OUT/'四轮复测结果.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P1四轮复测</title><style>'+css+'</style><body>'+body+'</body></html>',encoding='utf-8')
    source_plan=ROOT/'实验方案'/'实验方案'/'单账号扩展复测计划_v2_1.md'; shutil.copyfile(source_plan,OUT/source_plan.name)
    summary={'tests_passed':tests.testsRun,'requests':64,'records':1280,'same_day_only':d['n_distinct_dates']==1,
             'status_counts':d['status_counts'],'n_four_round_signals':len(flags),'AI_negative_shares':[{k:q[k] for k in ('round','negative_share_A','negative_share_L','negative_gap','both_cells_valid')} for q in ai['rounds']]}
    (OUT/'report_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
