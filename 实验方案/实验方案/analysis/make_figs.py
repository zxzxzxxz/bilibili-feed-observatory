#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中期报告配图（4 张），对应 实验方案.md §7 指标
输出到 fig/，300dpi，适合插入 Word
"""
import csv, os, math, collections, json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, 'fig')
DATA = os.path.join(ROOT, 'data', '2026-11-15mid_P1_M1_dual.csv')
CODE = os.path.join(ROOT, 'coded', 'prelabel.csv')
os.makedirs(FIG, exist_ok=True)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 300
plt.rcParams['savefig.dpi'] = 300

C_A = '#7BA7C7'   # 匿名
C_L = '#D98850'   # 登录
C_GRID = '#DDDDDD'
C_TXT = '#333333'
C_RED = '#C0392B'

WORDS = ['新能源汽车', '新能源车', '婚姻', '夫妻关系',
         '养宠物', '养狗', 'AI与就业', 'AI取代工作']
TOPIC_OF_WORD = {'新能源汽车': '新能源汽车', '新能源车': '新能源汽车',
                 '婚姻': '婚姻', '夫妻关系': '婚姻',
                 '养宠物': '养宠物', '养狗': '养宠物',
                 'AI与就业': 'AI与就业', 'AI取代工作': 'AI与就业'}
CATS = ['支持', '反对', '中立']


def load():
    rows = list(csv.DictReader(open(DATA, encoding='utf-8-sig')))
    codes = {r['bvid']: r['op_l1'] for r in csv.DictReader(open(CODE, encoding='utf-8-sig'))}
    for r in rows:
        r['key'] = r['bvid'] if r['bvid'].strip() else 'av' + r['mid']
        r['l1'] = codes.get(r['key'], '')
    return rows


def cell(rows, w, arm, ps='1'):
    rs = [r for r in rows if r['topic'] == w and r['arm'] == arm and r['pass'] == ps]
    return sorted(rs, key=lambda r: int(r['rank']))


def jac(a, b):
    A, B = set(a), set(b)
    return len(A & B) / len(A | B) if (A | B) else float('nan')


def eH(rs):
    if not rs or any(r['l1'] not in CATS for r in rs):
        return None
    n = len(rs)
    c = collections.Counter(r['l1'] for r in rs)
    return math.exp(-sum((v / n) * math.log(v / n) for v in c.values()))


def style(ax):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#999999')
    ax.spines['bottom'].set_color('#999999')
    ax.tick_params(colors=C_TXT, labelsize=9)
    ax.yaxis.grid(True, color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig1(rows):
    """图1：主对比的证据——结果集重合度"""
    la, aa = [], []
    for w in WORDS:
        A1 = [r['key'] for r in cell(rows, w, 'A', '1')]
        A2 = [r['key'] for r in cell(rows, w, 'A', '2')]
        L1 = [r['key'] for r in cell(rows, w, 'L', '1')]
        la.append(jac(L1, A1))
        aa.append(jac(A1, A2))

    x = range(len(WORDS))
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.bar([i - 0.2 for i in x], aa, width=0.38, color=C_A, label='匿名 × 匿名（自检）')
    ax.bar([i + 0.2 for i in x], la, width=0.38, color=C_L, label='登录 × 匿名（主对比）')
    ax.axhline(0.80, color=C_RED, linestyle='--', linewidth=1.2)
    ax.text(7.45, 0.83, '生死线 J=0.80', color=C_RED, fontsize=8, ha='right')
    ax.set_xticks(list(x))
    ax.set_xticklabels(WORDS, fontsize=8.5)
    ax.set_ylabel('结果集重合度 J', fontsize=10, color=C_TXT)
    ax.set_ylim(0, 1.15)
    ax.set_title('同一搜索词、同一时段：登录态与匿名态的结果集几乎不重合', fontsize=11, pad=10)
    ax.legend(frameon=False, fontsize=8.5, loc='upper left', ncol=2)
    style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig1_重合度.png'), bbox_inches='tight', facecolor='white')
    plt.close(fig)


def fig2(rows):
    """图2：e^H 哑铃图（横向，避免标签重叠）"""
    pairs = []
    for w in WORDS:
        a, l = eH(cell(rows, w, 'A', '1')), eH(cell(rows, w, 'L', '1'))
        if a and l:
            pairs.append((w, a, l))

    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    for i, (w, a, l) in enumerate(pairs):
        y = len(pairs) - 1 - i
        col = C_RED if l > a + 1e-9 else ('#2E7D5B' if l < a - 1e-9 else '#888888')
        ax.plot([a, l], [y, y], color=col, linewidth=2.0, alpha=0.75, zorder=1)
        ax.scatter([a], [y], s=60, color=C_A, zorder=3, edgecolor='white', linewidth=1.2)
        ax.scatter([l], [y], s=60, color=C_L, zorder=3, edgecolor='white', linewidth=1.2)
        ax.annotate(f'{l - a:+.2f}', xy=(max(a, l) + 0.09, y), fontsize=8,
                    va='center', color=col, fontweight='bold')

    ax.axvline(2.0, color='#AAAAAA', linestyle=':', linewidth=1)
    ax.axvline(1.5, color='#AAAAAA', linestyle=':', linewidth=1)
    ax.set_yticks(range(len(pairs)))
    ax.set_yticklabels([w for w, _, _ in pairs][::-1], fontsize=9)
    ax.set_xlabel('有效观点数 e^H（20 条）', fontsize=9.5, color=C_TXT)
    ax.set_xlim(1.0, 3.25)
    ax.set_ylim(-0.6, len(pairs) - 0.4)
    ax.xaxis.grid(True, color=C_GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.scatter([], [], s=60, color=C_A, label='匿名 A')
    ax.scatter([], [], s=60, color=C_L, label='登录 L')
    ax.legend(frameon=False, fontsize=8.5, ncol=1, loc='lower left')
    ax.set_title('8 个词的有效观点数：5 个下降、2 个上升、1 个持平', fontsize=10.5, pad=10)
    for s in ['top', 'right']:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=C_TXT, labelsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig2_有效观点数配对.png'), bbox_inches='tight', facecolor='white')
    plt.close(fig)


def fig3(rows):
    """图3：话题级 e^H 对比"""
    topics = ['新能源汽车', '婚姻', '养宠物', 'AI与就业']
    vals = []
    for tp in topics:
        ws = [w for w in WORDS if TOPIC_OF_WORD[w] == tp]
        a = eH([r for w in ws for r in cell(rows, w, 'A', '1')])
        l = eH([r for w in ws for r in cell(rows, w, 'L', '1')])
        vals.append((tp, a, l))

    fig, ax = plt.subplots(figsize=(6.8, 3.6))
    x = range(len(topics))
    ax.bar([i - 0.2 for i in x], [v[1] for v in vals], width=0.38, color=C_A, label='匿名 A')
    ax.bar([i + 0.2 for i in x], [v[2] for v in vals], width=0.38, color=C_L, label='登录 L')
    for i, (tp, a, l) in enumerate(vals):
        d = l - a
        ax.annotate(f'{d:+.2f}', xy=(i, max(a, l) + 0.12), ha='center', fontsize=8.5,
                    color=C_RED if d > 0 else '#2E7D5B', fontweight='bold')
    ax.set_xticks(list(x))
    ax.set_xticklabels([v[0] for v in vals], fontsize=9)
    ax.set_ylabel('有效观点数 e^H（40 条/臂）', fontsize=9.5, color=C_TXT)
    ax.set_ylim(0, 3.6)
    ax.axhline(2.0, color='#AAAAAA', linestyle=':', linewidth=1)
    ax.set_title('话题级 e^H：方向不一致（新能源收窄，婚姻发散）', fontsize=10.5, pad=10)
    ax.legend(frameon=False, fontsize=8.5, ncol=2)
    style(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig3_话题级eH.png'), bbox_inches='tight', facecolor='white')
    plt.close(fig)


def fig4():
    """图4：立场供给率 + 三类构成"""
    rows = list(csv.DictReader(open(CODE, encoding='utf-8-sig')))
    topics = ['新能源汽车', '婚姻', '养宠物', 'AI与就业']
    agg = collections.defaultdict(list)
    for r in rows:
        agg[TOPIC_OF_WORD[r['topic']]].append(r)

    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    colors = {'支持': '#3C7A5A', '反对': '#B85C4A', '中立': '#BBBBBB'}
    left = [0] * len(topics)
    for cat in ['支持', '反对', '中立']:
        vals = []
        for tp in topics:
            n = len(agg[tp])
            vals.append(sum(1 for r in agg[tp] if r['op_l1'] == cat) / n * 100)
        ax.barh(range(len(topics)), vals, left=left, color=colors[cat],
                label=cat, height=0.55)
        for i, v in enumerate(vals):
            if v > 6:
                ax.text(left[i] + v / 2, i, f'{v:.0f}%', ha='center', va='center',
                        fontsize=8.5, color='white')
        left = [l + v for l, v in zip(left, vals)]

    for i, tp in enumerate(topics):
        rel = [r for r in agg[tp] if r['rel'] == '1']
        rate = sum(1 for r in agg[tp] if r['op_l1'] in ('支持', '反对')) / len(rel)
        mark = f'  供给率 {rate:.2f}' + ('  ← 低于 0.30，退出' if rate < 0.30 else '')
        ax.text(101, i, mark, va='center', fontsize=8.5,
                color=C_RED if rate < 0.30 else '#2E7D5B')

    ax.set_yticks(range(len(topics)))
    ax.set_yticklabels(topics, fontsize=9)
    ax.set_xlim(0, 100)
    ax.set_xlabel('前 20 条中的占比（%）', fontsize=9)
    ax.invert_yaxis()
    ax.set_title('一级三类构成：多数搜索结果没有立场可供"收窄"', fontsize=10.5, pad=10)
    ax.legend(frameon=False, fontsize=8.5, ncol=3, loc='lower center',
              bbox_to_anchor=(0.5, -0.32))
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.tick_params(colors=C_TXT, labelsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig4_立场构成.png'), bbox_inches='tight', facecolor='white')
    plt.close(fig)


if __name__ == '__main__':
    rows = load()
    fig1(rows); print('fig1 ok')
    fig2(rows); print('fig2 ok')
    fig3(rows); print('fig3 ok')
    fig4();     print('fig4 ok')
