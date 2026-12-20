#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成盲编表（符合 实验方案.md §6.1 规范）
- 删 pid / arm / pass 三列
- blind_id = md5(bvid|date|pid|topic)[:10]
- 固定种子 42 打乱

用法：
  python make_blind.py                 # 默认 2 话题 160 条
  python make_blind.py --topics 全部   # 4 话题 320 条
"""
import csv, os, hashlib, random, argparse, collections

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'data', '2026-11-15mid_P1_M1_dual.csv')
OUT = os.path.join(ROOT, 'coded', 'blind.csv')

TOPIC_PAIR = {
    '新能源汽车': ['新能源汽车', '新能源车'],
    '婚姻': ['婚姻', '夫妻关系'],
    '养宠物': ['养宠物', '养狗'],
    'AI 与就业': ['AI与就业', 'AI取代工作'],
}


def blind_id(bvid, date, pid, topic):
    return hashlib.md5(f'{bvid}|{date}|{pid}|{topic}'.encode('utf-8')).hexdigest()[:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--topics', default='新能源汽车,婚姻', help='逗号分隔；或写 全部')
    ap.add_argument('--pass', dest='ps', default='1', help='用第几遍的数据（默认 1）')
    ap.add_argument('--seed', type=int, default=42)
    args = ap.parse_args()

    if args.topics.strip() == '全部':
        words = [w for ws in TOPIC_PAIR.values() for w in ws]
    else:
        words = []
        for t in args.topics.split(','):
            t = t.strip()
            words.extend(TOPIC_PAIR.get(t, [t]))
    words = set(words)

    rows = list(csv.DictReader(open(SRC, encoding='utf-8-sig')))
    keep = [r for r in rows if r['topic'] in words and r['pass'] == args.ps]
    if not keep:
        raise SystemExit(f'没有匹配数据，检查 --topics={args.topics} --pass={args.ps}')

    out = []
    for r in keep:
        out.append({
            'blind_id': blind_id(r['bvid'], r['date'], r['pid'], r['topic']),
            'topic': r['topic'],
            'rank': r['rank'],
            'bvid': r['bvid'] if r['bvid'].strip() else 'av' + r['mid'],
            'author': r['author'],
            'title': r['title_clean'] or r['title_raw'],
            'op_l1': '',
            'op_l2': '',
            'note': '',
        })

    random.seed(args.seed)
    random.shuffle(out)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['blind_id', 'topic', 'rank', 'bvid',
                                          'author', 'title', 'op_l1', 'op_l2', 'note'])
        w.writeheader()
        w.writerows(out)

    c = collections.Counter(r['topic'] for r in out)
    print(f'写出 {len(out)} 条 -> {OUT}')
    for k, v in c.items():
        print(f'  {k}: {v}')


if __name__ == '__main__':
    main()
