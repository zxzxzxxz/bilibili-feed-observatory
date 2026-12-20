"""Offline self-tests and a reproducible report, with real/mock/legacy provenance separate."""
import sys
sys.dont_write_bytecode=True
import contextlib, hashlib, html, importlib.util, io, json, unittest, zipfile
from datetime import datetime
from pathlib import Path
import test_pipeline
from run_p1_validation import dump

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'/'P1_improvement_review'

def main():
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(test_pipeline))
    if not result.wasSuccessful(): raise RuntimeError(stream.getvalue())
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'test_log.txt').write_text(stream.getvalue(),encoding='utf-8')
    metrics=test_pipeline.metrics
    source=ROOT/'实验方案'/'实验方案'/'data'/'2026-11-15mid_P1_M1_dual.csv'
    codes=ROOT/'实验方案'/'实验方案'/'coded'/'prelabel.csv'
    target=OUT/'LEGACY_prelabel_reanalysis.json'
    args=sys.argv[:]
    try:
        sys.argv=['metrics','--data',str(source),'--codes',str(codes),'--json',str(target)]
        with contextlib.redirect_stdout(io.StringIO()): metrics.main()
    finally: sys.argv=args
    old=json.loads(target.read_text(encoding='utf-8'))
    old['data_origin']='LEGACY_2026_11_15_LLM_PRELABEL_REANALYSIS'
    old['warning']='不是当前用户账号的新实测观点结果；旧模型预标注未替代人工编码。'
    dump(target,old)
    signed=json.loads((ROOT/'outputs'/'P1_signed_comparison'/'comparison.json').read_text(encoding='utf-8'))
    coding=json.loads((ROOT/'outputs'/'P1_analysis_ready'/'coding_gate.json').read_text(encoding='utf-8'))
    codepaths=['实验方案/实验方案/collector.py','实验方案/实验方案/analysis/metrics.py',
               'test_pipeline.py','compare_wbi.py','prepare_coding.py','build_improvement_report.py',
               'run_p1_validation.py','run_live_p1.py','diagnose_p1.py']
    summary={'ts':datetime.now().astimezone().isoformat(),'self_tests':{'run':result.testsRun,'passed':result.testsRun,'failed':0},
             'iterations':['质量检查阻止低稳定性、短结果和意外覆盖','签名算法以独立公开算例校验并完成真实对照',
                           '均值CI、低供给排除、跨人形态、精确检验和冲突编码校验修复',
                           '从640条真实记录生成348个去重盲编单元及40条双编试测'],
             'network_experiment':signed,'coding_status':coding,
             'legacy_reanalysis':{'data_origin':old['data_origin'],'H1':old['H1']},
             'current_conclusion':'采集和分析实现已通过自测；签名未解决登录排序不稳定；信息茧房仍不可判定。',
             'next_required_evidence':['真实内容立场编码及独立双编一致性','观点分布在重复采样中的稳定性','跨日观察；不能用同日循环替代三天'],
             'code_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in codepaths}}
    dump(OUT/'review.json',summary)
    body=f'<h1>P1 改进与自测</h1><p>{result.testsRun}项回归测试通过。真实签名对照完成16次请求、320条记录。</p>'
    body+='<p><b>当前结论：实现质量已有改进，信息茧房仍不可判定。</b>没有依据结果好坏修改关键词、门槛或样本。</p>'
    body+='<table><tr><th>请求方式</th><th>匿名重复J中位数</th><th>登录重复J中位数</th><th>登录/匿名J中位数</th></tr>'
    for method in ('unsigned','signed'):
        stats=signed['stats'][method]
        body+='<tr><td>'+('原请求' if method=='unsigned' else '签名请求')+'</td>'+''.join(f'<td>{stats[k]["median"]:.3f}</td>' for k in ('AA','LL','AL'))+'</tr>'
    body+='</table><p>登录与匿名差异较大，但登录结果自身也有波动。补签名没有使其达到原0.80稳定性门槛。</p>'
    body+='<h2>真实数据编码入口</h2><p>640条记录按搜索词和视频ID去重为348个编码单元；提供两份独立编码表及固定40条试测表。立场栏保留空白，没有强行把未知当中立，也没有虚构第二名编码者。</p>'
    body+='<h2>旧预标注重新计算</h2>'
    body+=f'<p>仅针对2026-11-15旧数据的模型预标注：排除低供给话题、改用均值置信区间后，探索性p={old["H1"]["p_exact"]:.4f}，均值变化={old["H1"]["mean_delta"]:+.4f}。此数值不能作为当前账号的实测观点结论。旧Word报告中的相关数字和跨人形态解释尚未更新，不宜直接沿用。</p>'
    body+='<h2>尚缺证据</h2><p>需要内容立场编码、独立双编检验，以及观点分布的重复和跨日稳定性。不能仅用视频集合重合度判断信息茧房，也不能把同日反复请求充当三天观察。</p>'
    body+='<p>请求签名依据：<a href="https://github.com/realysy/bili-apis/blob/master/docs/misc/sign/wbi.md">WBI协议资料</a>。</p>'
    (OUT/'改进与自测结果.html').write_text('<!doctype html><meta charset="utf-8"><style>body{font-family:Microsoft YaHei,sans-serif;max-width:980px;margin:32px auto;line-height:1.65;color:#263548}table{border-collapse:collapse;width:100%}td,th{border:1px solid #b8c8d7;padding:10px;text-align:left}th{background:#edf3f8}h2{font-size:20px;margin-top:26px}</style>'+body,encoding='utf-8')
    package=ROOT/'outputs'/'P1_改进与自测.zip'
    (OUT/'复现说明.txt').write_text('在原项目根目录运行 Python test_pipeline.py 可离线验证。\n运行 prepare_coding.py 生成真实数据盲编表；已填写的编码不会被覆盖。\ncompare_wbi.py 是一次性固定对照；已有计划时拒绝重复，避免选择性重跑。\n代码和结果来源分开打包，不含登录凭证。真实账号重新采集需使用原项目本地 env/.env。\n原始P1单日640条数据在此前的 P1_真实采集.zip；本包只包含本轮对照和编码映射。\n',encoding='utf-8-sig')
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
        for folder in [OUT,ROOT/'outputs'/'P1_signed_comparison',ROOT/'outputs'/'P1_analysis_ready']:
            for p in sorted(folder.rglob('*')):
                if p.is_file(): z.write(p,str(p.relative_to(ROOT/'outputs')))
        for p in codepaths: z.write(ROOT/p,'source/'+p)
    # Verify saved archive does not include credentials or a live login artifact.
    with zipfile.ZipFile(package) as z:
        assert z.testzip() is None
        assert not any('/env/' in name or 'login_qr' in name or name.endswith('.env') for name in z.namelist())
    print(json.dumps({'tests_passed':result.testsRun,'coding_units':coding['items'],'package':str(package),'legacy_p_exploratory':old['H1']['p_exact']},ensure_ascii=True))

if __name__=='__main__':main()
