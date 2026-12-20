#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第一遍预标注（LLM 预标注，非最终人工编码）
规则来源：实验方案.md §6.2 一级三类 / §6.3 二级标签 / §6.4 边界案例
关键约定：
  - 同一 bvid 在不同臂里出现，必须给同一编码（脚本按 bvid 查表）
  - rel=0 表示"非话题相关"（影视/擦边/商家推广/玄学/信息不足），
    这类条目仍计入前20条口径，但不计入"立场供给率"的分母
"""
import csv, os, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IN = os.path.join(ROOT, 'coded', 'blind.csv')
OUT = os.path.join(ROOT, 'coded', 'prelabel.csv')

# bvid: (一级, 二级, rel, note)
# Historical video identifiers and per-video labels are omitted from this copy.
CODES = {}

TOPIC_OF_WORD = {
    '新能源汽车': '新能源汽车', '新能源车': '新能源汽车',
    '婚姻': '婚姻', '夫妻关系': '婚姻',
    '养宠物': '养宠物', '养狗': '养宠物',
    'AI与就业': 'AI与就业', 'AI取代工作': 'AI与就业',
}


def main():
    rows = list(csv.DictReader(open(IN, encoding='utf-8-sig')))
    missing = sorted({r['bvid'] for r in rows} - set(CODES))
    if missing:
        print('!! 未映射的 bvid：')
        for m in missing:
            t = next(r['title'] for r in rows if r['bvid'] == m)
            print(f'   {m} | {t[:50]}')
        raise SystemExit(f'还有 {len(missing)} 条未编码')

    out = []
    for r in rows:
        l1, l2, rel, note = CODES[r['bvid']]
        r2 = dict(r)
        r2['op_l1'] = l1
        r2['op_l2'] = l2
        r2['note'] = note
        r2['rel'] = str(rel)
        out.append(r2)

    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    # 立场供给率（方案 §3.2 硬门槛）
    print(f'写出 {len(out)} 条 -> {OUT}\n')
    print('立场供给率 = (支持+反对) / 相关条数   [门槛 0.30]\n')
    print('话题'.ljust(12) + '总条'.rjust(6) + '相关'.rjust(6) + '支持'.rjust(6)
          + '反对'.rjust(6) + '中立'.rjust(6) + '供给率'.rjust(9) + '  判定')
    agg = collections.defaultdict(list)
    for r in out:
        agg[TOPIC_OF_WORD[r['topic']]].append(r)
    for tp, rs in agg.items():
        rel = [r for r in rs if r['rel'] == '1']
        sup = sum(1 for r in rs if r['op_l1'] == '支持')
        opp = sum(1 for r in rs if r['op_l1'] == '反对')
        neu = sum(1 for r in rs if r['op_l1'] == '中立')
        rate = (sup + opp) / len(rel) if rel else 0
        verdict = '进入观点分析' if rate >= 0.30 else '退出观点分析'
        print(tp.ljust(12) + str(len(rs)).rjust(6) + str(len(rel)).rjust(6)
              + str(sup).rjust(6) + str(opp).rjust(6) + str(neu).rjust(6)
              + f'{rate:>9.3f}' + '  ' + verdict)


if __name__ == '__main__':
    main()
