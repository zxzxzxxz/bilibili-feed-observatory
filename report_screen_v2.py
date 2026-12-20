"""Charts and report for provisional single-account visible-text screening."""
import sys
sys.dont_write_bytecode=True
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.runtime_plot'))
import contextlib, hashlib, html, io, json, shutil, unittest, zipfile
from run_p1_validation import write_csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from chart_p1_results import setup, style
import test_screen_v2

OUT=ROOT/'outputs'/'P1_screen_v2'
COLORS={'P':'#2D8061','N':'#B75B49','M':'#8191A2','U':'#D4A443','excluded':'#E6EAF0'}
CN={'P':'正向','N':'负向','M':'中立/混合','U':'无法判断','excluded':'推广/无关/影视'}

def save(fig,name):
    fig.savefig(OUT/(name+'.png'),dpi=230,metadata={'Description':'REAL observations with single-model visible-text PRELABELS; not full-video or human-validated coding'})
    fig.savefig(OUT/(name+'.svg')); plt.close(fig)

def compositions(results,arm,name):
    fig,ax=plt.subplots(figsize=(12,9.5)); fig.subplots_adjust(left=.19,right=.97,top=.83,bottom=.15)
    rows=[(word,p,r['cells'][arm+str(p)]) for word,r in results.items() for p in (1,2)]
    for i,(word,p,m) in enumerate(rows):
        left=0
        for code in ('P','N','M','U','excluded'):
            count=m['counts'][code] if code!='excluded' else 20-m['n']
            if count:
                ax.barh(i,count,left=left,color=COLORS[code],height=.62,hatch='///' if code=='U' else None,edgecolor='white',linewidth=.3)
                if count>=2:ax.text(left+count/2,i,str(count),ha='center',va='center',fontsize=10,color='white' if code in ('P','N','M') else '#243448')
            left+=count
        assert left==20
        ax.text(20.35,i,f'n={m["n"]}',va='center',fontsize=9,color='#566779')
    ax.set(yticks=range(16),yticklabels=[(word if p==1 else '')+f'  第{p}遍' for word,p,m in rows],
           xlim=(0,22),xticks=[0,5,10,15,20],xlabel='原前20个结果位（数字为条数；n为扣除灰色项目后的有效文本数）')
    ax.invert_yaxis(); style(ax)
    ax.legend(handles=[Patch(facecolor=COLORS[c],label=CN[c],hatch='///' if c=='U' else None) for c in ('P','N','M','U','excluded')],
              loc='upper left',bbox_to_anchor=(-.02,-.09),ncol=5,frameon=False,fontsize=10)
    title='登录态：两轮可见文本的观点构成' if arm=='L' else '匿名态：两轮可见文本的观点构成'
    fig.suptitle(title+'（单模型预标注）',x=.045,y=.97,ha='left',fontsize=18)
    fig.text(.045,.92,'P1 · 单日 · 每词每轮原20条结果全部保留；推广、无关和影视单独列为灰色',color='#617184',fontsize=11)
    fig.text(.045,.875,'不确定内容单列，不强行归中立；此图不代表完整视频立场或人工双编结论。',color='#617184',fontsize=10)
    fig.text(.045,.025,'输入为可见标题、简介及类型标签；新闻、教程与萌宠日常不机械视为正向或负向。',color='#617184',fontsize=10)
    save(fig,name)

def uncertainty(results):
    fig,ax=plt.subplots(figsize=(11.5,7)); fig.subplots_adjust(left=.20,right=.96,top=.79,bottom=.19)
    for i,(word,r) in enumerate(results.items()):
        for p,(lo,hi) in enumerate(r['delta_eH_intervals']):
            if lo is None:continue
            y=i+(-.12 if p==0 else .12); color='#2869A8' if p==0 else '#C66B24'
            ax.hlines(y,lo,hi,lw=3,color=color,label=f'第{p+1}遍' if i==0 else None)
            ax.scatter([lo,hi],[y,y],s=22,color=color)
    ax.axvline(0,color='#657487',ls='--',lw=1)
    ax.set(yticks=range(8),yticklabels=list(results),xlim=(-2.1,2.1),xlabel='ΔeH = 登录 − 匿名（负值表示更单一，正值表示更多样）')
    ax.invert_yaxis(); style(ax); ax.legend(frameon=False,ncol=2,loc='upper left',bbox_to_anchor=(0,-.11))
    fig.suptitle('把未知文本考虑进去后，多样性变化仍有不确定性',x=.045,y=.96,ha='left',fontsize=17)
    fig.text(.045,.89,'区间为将U分配到正向/负向/中立后得到的精确可行范围，不是统计置信区间。',fontsize=11,color='#617184')
    fig.text(.045,.835,'所有词都展示；资料不足的词只作描述，不能据此作阳性或阴性判定。',fontsize=10,color='#617184')
    fig.text(.045,.025,'基于单模型预标注的可见文本测量；未知范围不涵盖模型误标和标题与视频正文不一致的误差。',fontsize=10,color='#617184')
    save(fig,'03_观点多样性不确定范围')

def main():
    setup(); d=json.loads((OUT/'screen_results.json').read_text(encoding='utf-8')); results=d['results']
    log=io.StringIO(); tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_screen_v2))
    assert tests.wasSuccessful(); (OUT/'screen_test_log.txt').write_text(log.getvalue(),encoding='utf-8')
    compositions(results,'L','01_登录态标题构成'); compositions(results,'A','02_匿名态标题构成'); uncertainty(results)
    decision_rows=''
    for word,r in results.items():
        rounds=[]; reasons=[]
        for k in ('L1','L2'):
            m=r['cells'][k]; c=m['counts']
            rounds.append(f'正{c["P"]}/负{c["N"]}/中{c["M"]}/未知{c["U"]}（n={m["n"]}）')
            if m['invalid_reasons']:reasons.append(k+'：'+'；'.join(m['invalid_reasons']))
        reason='；'.join(reasons) if reasons else ('仅第二遍达到单轮阈值' if word=='养宠物' else '构成有偏向，但未达到两轮稳健单侧阈值')
        decision_rows+='<tr>'+''.join('<td>'+html.escape(str(v))+'</td>' for v in [word,rounds[0],rounds[1],f'{r["L_TV"]:.3f}',r['status'],reason])+'</tr>'
    countstable=sum(r['L_TV']<=.15 for r in results.values())
    negative_rows=[]
    for word,r in results.items():
        for p in ('1','2'):
            a,l=r['cells']['A'+p],r['cells']['L'+p]
            negative_rows.append({'word':word,'pass':p,'label_origin':'MODEL_PRELABEL',
                                  'A_N':a['counts']['N'],'A_n':a['n'],'L_N':l['counts']['N'],'L_n':l['n'],
                                  'negative_share_A':a['counts']['N']/a['n'] if a['n'] else None,
                                  'negative_share_L':l['counts']['N']/l['n'] if l['n'] else None,
                                  'both_cells_valid':a['valid'] and l['valid']})
    write_csv(OUT/'negative_share_comparison.csv',negative_rows)
    body='<h1>P1单账号：信息茧房风险探索性初筛 v2</h1>'
    body+='<p class="meta">真实结果位＋单模型可见文本预标注 · 一天、一个账号 · 348个单元全部标注、640条观测全部回填</p>'
    body+='<p class="lead">初步判断：有话题性方向偏向；尚未发现达到本版稳健条件的重复单侧曝光线索。</p>'
    body+='<p>本版将目标从“视频是否相同”调整为“视频变化时，可见文本观点是否仍单侧”。原v1中8词未通过0.80视频复测门槛的结论保留。本版是观察数据后制定的探索性修订，不称预注册，也未降低原实验的通过标准。</p>'
    body+='<h2>逐词初筛结论</h2><div class="scroll"><table><tr><th>搜索词</th><th>登录第1遍</th><th>登录第2遍</th><th>构成TV</th><th>初筛类别</th><th>解释</th></tr>'+decision_rows+'</table></div>'
    body+='<p>表中n排除了推广、无关、影视内容；“中”为中立/混合。“资料不足”不能当作阴性。主判定需要每轮n≥10、可判定率≥70%、至少6条方向性文本，且两轮同向单侧、TV≤0.15。</p>'
    body+='<h2>登录态标题构成</h2><img src="01_登录态标题构成.png" alt="8个搜索词登录两轮的正向负向中立未知及排除数量">'
    body+='<h2>匿名对照</h2><img src="02_匿名态标题构成.png" alt="匿名两轮可见文本构成；部分话题存在大量未知或影视推广">'
    body+='<h2>有足够材料的配对词：负向标题是否增加</h2><table><tr><th>搜索词</th><th>匿名负向占比（两遍相同）</th><th>登录第1遍</th><th>登录第2遍</th><th>描述性变化</th></tr>'
    for word in ('新能源汽车','新能源车','AI与就业'):
        rs=[r for r in negative_rows if r['word']==word]
        a=rs[0]['negative_share_A']; l1,l2=[r['negative_share_L'] for r in rs]
        body+='<tr><td>'+word+'</td>'+''.join(f'<td>{x:.1%}</td>' for x in (a,l1,l2))+f'<td>{(l1-a)*100:+.1f} / {(l2-a)*100:+.1f} 个百分点</td></tr>'
    body+='</table><p>分母为相关非推广文本，包含U；以上三词的A/L两遍均达到资料门槛。“AI与就业”呈现较明显的重复负向占比差异；“新能源车”登录态反而略低。因此不能概括为所有话题都被推向同一侧，也不能仅由该占比差异断言观点收窄或账号历史的因果作用。</p>'
    body+='<h2>不确定性有多大</h2><img src="03_观点多样性不确定范围.png" alt="把无法判断的文本分配到三类后，多样性差值的可行范围">'
    body+='<p>这些范围不是95%置信区间，不能声称统计显著。它们仅展示U标签带来的可行变化；人工复核前仍有模型误标风险。标题和简介也不必然等于完整视频立场。</p>'
    body+='<h2>可以给出的粗判</h2><ol><li><b>新能源汽车、新能源车、AI与就业：</b>登录两轮负向标题多于正向，构成相近，但未达到两轮稳健单侧条件。可称“负向偏向”，不能称已形成茧房。</li><li><b>养宠物：</b>第1遍正向5/14，第2遍7/14（分母为相关非推广文本）；第2遍达到单轮线索，第1遍没有，不能判持续单侧。匿名对照未知较多，不能归因为账号历史。</li><li><b>婚姻、夫妻关系、养狗、AI取代工作：</b>至少一轮方向性文本不足或未知过多，暂不可判定。“AI取代工作”第二遍未知5/16，超过30%门槛，不能用已知标题中的高负向比例代替完整曝光判断。</li></ol>'
    body+=f'<p>视频集合不稳定与文本构成稳定可以同时出现：8词中有{countstable}词的四类构成TV≤0.15；但TV达标本身并不说明单侧。主筛查共3词未见重复单侧、1词只有单轮线索、4词材料不足，0词达到重复单侧条件。</p>'
    body+='<h2>阈值敏感性：全部九种组合</h2><table><tr><th>稳健单侧阈值</th><th>TV≤0.10</th><th>TV≤0.15（主阈值）</th><th>TV≤0.20</th></tr>'
    for threshold in (.7,.8,.9):
        vals=[str(s['n_flagged'])+'词' for s in d['sensitivity'] if s['dominance']==threshold]
        body+='<tr><td>'+str(threshold)+'</td>'+''.join('<td>'+v+'</td>' for v in vals)+'</tr>'
    body+='</table><p>同时保留有效文本数、未知率、至少6条方向性文本及同向占有效文本≥50%的条件；没有选择阳性最多的组合。阈值为当前工作规则，未经外部验证。</p>'
    body+='<h2>可直接用于汇报的结论</h2><blockquote>在单账号单日的同词搜索观察中，视频结果虽有较大变化，可见标题与简介的观点构成在多数词上仍较接近。其中“AI与就业”的负向文本占比在登录两遍中为50.0%和47.1%，高于匿名的26.7%，呈现重复负向偏移线索；但没有词达到两轮稳健单侧曝光的预设探索性条件。“新能源车”的负向占比登录态反而略低，养宠物只有单轮较强正向线索。部分话题受教程、影视、推广及信息不足影响，暂无法判定。结果提示存在话题性信息偏向，尚不足以确认长期信息茧房，也不能据此排除其存在。</blockquote>'
    body+='<h2>使用边界与下一步</h2><p>本次是单模型预标注，不是独立人工双编；κ不计算。没有观看完整视频，也没有跨日持续性和采集前历史倾向证据。后续优先复核所有P/N/U和类型排除标记，再完成固定40条人工双编及不同日期的复测。不能把标签文件中的不同名字当作独立编码，也不能把同日请求当三天。</p>'
    body+='<p>文件：MODEL_prelabels_348.csv含每条可见证据和理由；cell_metrics_32.csv含32个结果集的计数和多样性范围；screen_results.json含全部判定；decisions.txt为逐条模型预标注；freeze.json记录标注前方案与快照校验值。原始结果、v1质量失败记录、MOCK均独立保留。</p>'
    css='body{font-family:Microsoft YaHei,Arial,sans-serif;max-width:1220px;margin:36px auto;padding:0 24px;line-height:1.8;color:#243448}h1{font-size:29px;line-height:1.4}h2{font-size:23px;margin-top:32px}.meta{color:#617184}.lead{font-size:20px;font-weight:600}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 11px;border-bottom:1px solid #dce4ec;text-align:left;vertical-align:top}th{background:#eef3f8}.scroll{overflow-x:auto}img{width:100%;height:auto}blockquote{background:#f1f5f9;border-left:3px solid #2869A8;padding:18px 22px;margin:20px 0}@media(max-width:650px){body{padding:0 12px}h1{font-size:24px}table{min-width:850px}}@media print{img{break-inside:avoid}h2{break-after:avoid}}'
    (OUT/'单账号初筛结果_v2.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P1探索性初筛v2</title><style>'+css+'</style><body>'+body+'</body></html>',encoding='utf-8')
    plan=ROOT/'实验方案'/'实验方案'/'单账号探索性筛查方案_v2.md'
    shutil.copyfile(plan,OUT/plan.name)
    (OUT/'结论摘要.txt').write_text('单账号可见文本探索性初筛v2\n真实观测640条，单模型预标注348个词×视频单元。\n3词未见重复单侧标题线索，1词仅单轮线索，4词资料或方向性标题不足，0词满足重复稳健单侧条件。\n汽车和AI就业有负向偏向；养宠物第二遍出现正向单轮线索。偏向不能直接等同信息茧房。\n未独立人工双编、未观看完整视频、未跨日；κ不计算。原v1视频复测失败记录保留。\n',encoding='utf-8-sig')
    manifest={'prelabel_tests_passed':tests.testsRun,'label_hash':d['label_sha256'],'observation_origin':'LIVE',
              'labels':'MODEL_PRELABEL_NOT_HUMAN_VALIDATED','source_observations':640,'labels_complete':348,'kappa':None,
              'results':d['status_counts'],'n_repeated_signal':sum(r['repeated_signal'] for r in results.values())}
    (OUT/'validation.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(manifest,ensure_ascii=True,indent=2))

if __name__=='__main__': main()
