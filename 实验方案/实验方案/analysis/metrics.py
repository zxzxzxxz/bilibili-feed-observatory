#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
指标计算（对应 实验方案.md §7 指标 / §8 统计与判定）
纯标准库实现：Jaccard 分段、香农熵取指数 e^H、主观点、Wilcoxon 符号秩精确检验、bootstrap CI

用法：
  python metrics.py                # 主对比 pass=1，输出表格
  python metrics.py --pass 2       # 第二遍（确定性自检用）
"""
import csv, os, math, random, collections, argparse, json, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'data', '2026-11-15mid_P1_M1_dual.csv')
CODE = os.path.join(ROOT, 'coded', 'prelabel.csv')

CATS = ['支持', '反对', '中立']
TOPIC_OF_WORD = {
    '新能源汽车': '新能源汽车', '新能源车': '新能源汽车',
    '婚姻': '婚姻', '夫妻关系': '婚姻',
    '养宠物': '养宠物', '养狗': '养宠物',
    'AI与就业': 'AI与就业', 'AI取代工作': 'AI与就业',
}
WORDS = ['新能源汽车', '新能源车', '婚姻', '夫妻关系',
         '养宠物', '养狗', 'AI与就业', 'AI取代工作']


def load():
    with open(DATA, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    with open(CODE, encoding='utf-8-sig', newline='') as f:
        codes = list(csv.DictReader(f))
    pre = {}
    for r in codes:
        key = (r['bvid'],r['topic'])
        if key in pre and (pre[key]['op_l1'],pre[key]['rel']) != (r['op_l1'],r['rel']):
            raise ValueError('同一视频和搜索词存在冲突编码，需裁决后分析')
        pre[key] = r
    for r in rows:
        if not r['bvid'].strip():
            raise ValueError('数据存在空视频ID；请从原始JSON重建，不能以作者ID代替视频ID')
        k = r['bvid']
        r['key'] = k
        p = pre.get((k,r['topic']))
        r['l1'] = p['op_l1'] if p else ''
        r['rel'] = p['rel'] if p else '1'
    return rows


def supply_rate(rs):
    """立场供给率 =(支持+反对)/相关条数（方案 §3.2）"""
    rel = [r for r in rs if r['rel'] == '1']
    if not rel:
        return 0.0
    return sum(1 for r in rel if r['l1'] in ('支持', '反对')) / len(rel)


def cell(rows, word, arm, ps):
    """某词的某个臂某一遍：按 rank 排序的 20 条"""
    rs = [r for r in rows if r['topic'] == word and r['arm'] == arm and r['pass'] == ps]
    rs.sort(key=lambda r: int(r['rank']))
    return rs


def eH(rs):
    """exp(香农熵)，k=3 类。缺编码返回 None"""
    if not rs or any(r['l1'] not in CATS for r in rs):
        return None
    n = len(rs)
    c = collections.Counter(r['l1'] for r in rs)
    H = -sum((v / n) * math.log(v / n) for v in c.values())
    return math.exp(H)


def main_opinion(rs):
    """主观点：占比最高；并列取首次出现名次更靠前者"""
    if not rs:
        return None
    c = collections.Counter(r['l1'] for r in rs)
    best = max(c.values())
    cands = [k for k, v in c.items() if v == best]
    if len(cands) == 1:
        return cands[0]
    for r in rs:
        if r['l1'] in cands:
            return r['l1']
    return cands[0]


def jaccard(a, b):
    A, B = set(a), set(b)
    u = A | B
    return len(A & B) / len(u) if u else float('nan')


def seg_j(a_ids, b_ids, k):
    return jaccard(a_ids[:k], b_ids[:k])


def wilcoxon_exact(deltas):
    """单侧精确 Wilcoxon 符号秩（H1 预期 delta<0）。
    返回 (W+, p_one_sided_less, n_effective)"""
    d = [x for x in deltas if abs(x) > 1e-12]
    n = len(d)
    if n == 0:
        return 0, 1.0, 0
    # 秩（并列取平均）
    order = sorted(range(n), key=lambda i: abs(d[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(abs(d[order[j + 1]]) - abs(d[order[i]])) < 1e-12:
            j += 1
        avg = (i + j) / 2 + 1
        for t in range(i, j + 1):
            ranks[order[t]] = avg
        i = j + 1
    w_plus = sum(ranks[i] for i in range(n) if d[i] > 0)
    # Integer half-rank dynamic programming; exact with ties, practical at n=40.
    distribution = {0: 1}
    for rank in ranks:
        shift = round(2 * rank)
        next_distribution = collections.Counter(distribution)
        for total_rank, count in distribution.items():
            next_distribution[total_rank + shift] += count
        distribution = dict(next_distribution)
    cnt = sum(count for total_rank, count in distribution.items() if total_rank <= round(2*w_plus))
    total = 1 << n
    return w_plus, cnt / total, n


def bootstrap_ci(vals, stat=statistics.mean, B=1000, seed=42):
    if not vals:
        return (float('nan'), float('nan'))
    rng = random.Random(seed)
    n = len(vals)
    bs = []
    for _ in range(B):
        s = [vals[rng.randrange(n)] for _ in range(n)]
        bs.append(stat(s))
    bs.sort()
    return bs[int(0.025 * B)], bs[int(0.975 * B) - 1]


def main():
    global DATA, CODE
    ap = argparse.ArgumentParser()
    ap.add_argument('--pass', dest='ps', default='1')
    ap.add_argument('--json', default='')
    ap.add_argument('--data', default=DATA)
    ap.add_argument('--codes', default=CODE)
    args = ap.parse_args()
    ps = args.ps
    DATA, CODE = args.data, args.codes

    rows = load()
    out = {'pass': ps, 'words': {}, 'by_topic': {},
           'data_source':os.path.abspath(DATA),'code_source':os.path.abspath(CODE),
           'inference_status':'exploratory_only_not_confirmatory'}

    # 话题级立场供给率（方案 §3.2 硬门槛，用该话题全部编码算，不分臂）
    with open(CODE, encoding='utf-8-sig', newline='') as f:
        pre = list(csv.DictReader(f))
    grp = collections.defaultdict(list)
    for r in pre:
        grp[TOPIC_OF_WORD[r['topic']]].append(r)
    topic_supply = {}
    for tp, rs in grp.items():
        rel = [r for r in rs if r['rel'] == '1']
        topic_supply[tp] = (sum(1 for r in rel if r['op_l1'] in ('支持', '反对')) / len(rel)
                            if rel else 0.0)

    print(f'=== 主对比（pass={ps}）===')
    print('词'.ljust(9) + 'eH(A)'.rjust(8) + 'eH(L)'.rjust(8) + 'Δ(L-A)'.rjust(9)
          + '主观点A'.rjust(8) + '主观点L'.rjust(8) + 'J全20'.rjust(8)
          + 'J前10'.rjust(8) + 'J前5'.rjust(8))
    deltas = []
    for w in WORDS:
        A = cell(rows, w, 'A', ps)
        L = cell(rows, w, 'L', ps)
        ea, el = eH(A), eH(L)
        if ea is None or el is None:
            print(w.ljust(9) + '  [未编码]')
            continue
        aid = [r['key'] for r in A]
        lid = [r['key'] for r in L]
        d = el - ea
        eligible = topic_supply.get(TOPIC_OF_WORD[w], 0) >= .30
        if eligible:
            deltas.append((w, d))
        mo_a, mo_l = main_opinion(A), main_opinion(L)
        out['words'][w] = {
            'eH_A': round(ea, 4), 'eH_L': round(el, 4), 'delta': round(d, 4),
            'main_A': mo_a, 'main_L': mo_l,
            'eligible_H1': eligible,
            'J20': round(seg_j(lid, aid, 20), 4),
            'J10': round(seg_j(lid, aid, 10), 4),
            'J5': round(seg_j(lid, aid, 5), 4),
        }
        print(w.ljust(9) + f'{ea:>8.3f}{el:>8.3f}{d:>+9.3f}'
              + f'{mo_a:>8}{mo_l:>8}'
              + f'{seg_j(lid, aid, 20):>8.3f}{seg_j(lid, aid, 10):>8.3f}{seg_j(lid, aid, 5):>8.3f}')

    # ---- 按话题汇总（同话题两词合并成 40 条单元）----
    print('\n=== 按话题汇总（两词合并 40 条/臂）===')
    print('话题'.ljust(12) + 'eH(A)'.rjust(8) + 'eH(L)'.rjust(8) + 'Δ'.rjust(9)
          + '主观点A'.rjust(8) + '主观点L'.rjust(8) + '方向'.rjust(7) + '落位'.rjust(9))
    for tp in ['新能源汽车', '婚姻', '养宠物', 'AI与就业']:
        ws = [w for w in WORDS if TOPIC_OF_WORD[w] == tp]
        A = [r for w in ws for r in cell(rows, w, 'A', ps)]
        L = [r for w in ws for r in cell(rows, w, 'L', ps)]
        ea, el = eH(A), eH(L)
        if ea is None or el is None:
            print(tp.ljust(12) + '  [该遍未编码]')
            continue
        mo_a, mo_l = main_opinion(A), main_opinion(L)
        rate = topic_supply[tp]
        # 方案 §8.2 判定第 0 步：供给率 <0.30 直接判不可判定，不落格
        if rate < 0.30:
            zone = f'不可判定(供给率{rate:.2f})'
        elif el < 1.5:
            zone = '低多样性；跨账号形态未检验'
        elif el >= 2.0:
            zone = '较高多样性；跨账号形态未检验'
        else:
            zone = '过渡区'
        out['by_topic'][tp] = {'eH_A': round(ea, 4), 'eH_L': round(el, 4),
                               'supply': round(rate, 3),
                               'main_A': mo_a, 'main_L': mo_l, 'zone': zone}
        print(tp.ljust(12) + f'{ea:>8.3f}{el:>8.3f}{el-ea:>+9.3f}'
              + f'{mo_a:>8}{mo_l:>8}'
              + ('一致' if mo_a == mo_l else '不一致').rjust(7) + zone.rjust(9))

    # ---- H1 检验 ----
    dv = [d for _, d in deltas]
    if not dv:
        out['H1'] = {'status':'not_testable','reason':'无通过立场供给率门槛且完整编码的单元'}
        if args.json:
            with open(args.json,'w',encoding='utf-8') as f: json.dump(out,f,ensure_ascii=False,indent=2)
        print('无有效观点分析单元，H1不计算。')
        return
    w_plus, p, n = wilcoxon_exact(dv)
    print(f'\n=== H1 收窄（Wilcoxon 符号秩，单侧）===')
    print(f'  有效词数 n={n}，Δ 均值={sum(dv)/len(dv):+.3f}，Δ<0 的词数={sum(1 for x in dv if x < 0)}/{len(dv)}')
    print(f'  W+={w_plus:.1f}，探索性精确 p={p:.4f}；单账号词级比较不作为人群推断，也不据此确认信息茧房。')
    lo, hi = bootstrap_ci(dv)
    print(f'  Δ 的 bootstrap 95%CI = [{lo:+.3f}, {hi:+.3f}]（1000 次）')
    out['H1'] = {'n': n, 'mean_delta': round(sum(dv) / len(dv), 4),
                 'neg': sum(1 for x in dv if x < 0), 'W_plus': w_plus,
                 'p_exact': round(p, 4), 'ci': [round(lo, 4), round(hi, 4)]}
    out['scope'] = '单账号探索性预标注；词并非独立被试；p/CI不作为人群推断，未验证跨日持续性或编码一致性。'

    if args.json:
        json.dump(out, open(args.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print(f'\n结果已写入 {args.json}')


if __name__ == '__main__':
    main()
