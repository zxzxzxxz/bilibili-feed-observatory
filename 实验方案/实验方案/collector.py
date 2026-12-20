#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
B 站同词搜索采集器（双基线设计 / 纯标准库，零依赖）

配套文档：实验方案.md（唯一方案，本文档为其执行工具）
设计一句话：同一个人、同一个词，登录态(L) 与 同时段匿名(A) 各采一遍，
比较两者的结果集重合度与观点构成。

功能
----
1. 臂：A(纯匿名) / B(仅 buvid3) / C(完整登录) / L(同 C)
2. --protocol dual：每词 4 次请求（A1→L1 相邻，再 A2→L2 复测）
3. --protocol buvid3：A/B/C 三条件分解，剥离设备指纹混淆（D0 用）
4. 文件名带 pass，**默认拒绝覆盖已存在文件**（早期版本会静默覆盖，已修）
5. 跑完 dual 自动做确定性自检；--recheck 可对已落盘数据复核

用法
----
# 0) 登录态检查
python3 collector.py --pid P1 --whoami

# 1) 三条件分解（D0 前置，8 词 × 3 条件 = 24 次请求）
python3 collector.py --pid P1 --day D0 --protocol buvid3

# 2) 正式采集（每日 8 词 × 4 次 = 32 次请求，约 2.5 分钟）
python3 collector.py --pid P1 --day D1 --protocol dual

# 3) 每日复核（不请求，只读已落盘 JSON）
python3 collector.py --pid P1 --day D1 --date 2026-11-17 --recheck

# 4) 单次调试
python3 collector.py --pid P1 --arm C --word 婚姻 --day test

凭证
----
读取 env/.env 中 SESSDATA_<PID> / BILI_JCT_<PID> / BUVID3_<PID>。
臂 A 不带任何 cookie；臂 B 只带 buvid3；臂 C/L 带全部。
"""

import argparse
import csv
import hashlib
import json
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date as date_cls, datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
RAW_DIR = BASE / "raw"
DATA_DIR = BASE / "data"
ENV_FILE = BASE / "env" / ".env"

# 8 个锁定词（每话题 2 个），顺序固定，不得临时替换
WORDS_LOCKED = ["新能源汽车", "新能源车", "婚姻", "夫妻关系",
                "养宠物", "养狗", "AI与就业", "AI取代工作"]

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

ENDPOINTS = [
    "https://api.bilibili.com/x/web-interface/wbi/search/type",
    "https://api.bilibili.com/x/web-interface/search/type",
]

FIELDS = ["date", "pid", "day", "topic", "arm", "pass", "rank", "bvid", "mid",
          "author", "title_raw", "title_clean", "pubdate", "play", "danmaku",
          "is_ad", "op_l1", "op_l2", "coder", "note"]


# ---------------------------------------------------------------- 基础工具

def load_env(path: Path) -> dict:
    env = {}
    if not path.exists():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip()
    return env


def clean_title(t: str) -> str:
    t = re.sub(r"<[^>]+>", "", t or "")
    t = t.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"\s+", " ", t).strip()


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def wbi_query(params: dict, img_key: str, sub_key: str, timestamp=None) -> str:
    """Canonical WBI request signing. Does not mutate inputs or change cookies.

    Protocol reference and independent test vector:
    https://github.com/realysy/bili-apis/blob/master/docs/misc/sign/wbi.md
    """
    raw_key = img_key + sub_key
    if len(img_key) != 32 or len(sub_key) != 32:
        raise ValueError('WBI keys must each have 32 characters')
    positions = (46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,
                 27,43,5,49,33,9,42,19,29,28,14,39,12,38,41,13)
    mixin = ''.join(raw_key[i] for i in positions)
    clean = {k: ''.join(c for c in str(v) if c not in "!'()*")
             for k,v in params.items() if k not in ('w_rid', 'wts')}
    clean['wts'] = str(int(time.time()) if timestamp is None else int(timestamp))
    query = urllib.parse.urlencode(sorted(clean.items()), quote_via=urllib.parse.quote)
    digest = hashlib.md5((query + mixin).encode('utf-8')).hexdigest()
    return query + '&w_rid=' + digest


def overlap(a, b, n) -> str:
    return f"{len(set(a[:n]) & set(b[:n]))}/{n}"


def http_json(url: str, cookie: str = "", timeout: int = 15) -> dict:
    req = urllib.request.Request(url)
    req.add_header("User-Agent", UA)
    req.add_header("Referer", "https://search.bilibili.com/")
    req.add_header("Accept", "application/json, text/plain, */*")
    if cookie:
        req.add_header("Cookie", cookie)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------- 凭证与臂

def build_cookie(pid: str, env: dict, arm: str) -> str:
    """按臂组装 cookie。

    A = 空（纯匿名）
    B = 仅 buvid3（有设备指纹、无账号历史）—— 用于剥离设备混淆
    C / L = 完整登录态

    注意：绝不"自动补 buvid3"。实测单独携带与会话不匹配的 buvid3，
    B 站会返回 code=0 但 result 为空且无 seid（软风控），且不报错。
    """
    if arm == "A":
        return ""
    sess = env.get(f"SESSDATA_{pid}", "").strip()
    jct = env.get(f"BILI_JCT_{pid}", "").strip()
    buvid = env.get(f"BUVID3_{pid}", "").strip()

    parts = []
    if arm in ("C", "L"):
        if sess:
            parts.append(f"SESSDATA={sess}")
        if jct:
            parts.append(f"bili_jct={jct}")
    elif arm == "B":
        if not buvid:
            raise RuntimeError(f"臂 B 需要 BUVID3_{pid}，但 env/.env 中没有")
    else:
        raise ValueError(f"未知臂：{arm}")

    if buvid:
        parts.append(f"buvid3={buvid}")
    return "; ".join(parts)


# ---------------------------------------------------------------- 采集

def search_once(keyword: str, cookie: str, retries: int = 2) -> dict:
    params = {
        "search_type": "video",
        "keyword": keyword,
        "order": "totalrank",   # 锁定综合排序，任何情况下不得改动
        "page": "1",
        "duration": "0",
        "tids": "0",
    }
    last_err = None
    for attempt in range(retries + 1):
        for url in ENDPOINTS:
            try:
                full = f"{url}?{urllib.parse.urlencode(params)}"
                data = http_json(full, cookie)
                if data.get("code") == 0:
                    body = data.get("data") or {}
                    if not body.get("result") and not body.get("seid"):
                        last_err = ("code=0 但 result 为空且无 seid"
                                    "（软风控：cookie 与账号不匹配，或该臂被拦截）")
                        print(f"  ! {last_err}，8 秒后重试…", file=sys.stderr)
                        time.sleep(8)
                        continue
                    return data
                last_err = f"code={data.get('code')} msg={data.get('message')}"
            except urllib.error.HTTPError as e:
                last_err = f"HTTP {e.code}"
                if e.code == 412:
                    print("  ! 412 风控，退避 60 秒…", file=sys.stderr)
                    time.sleep(60)
            except Exception as e:
                last_err = f"{type(e).__name__}: {e}"
        if attempt < retries:
            time.sleep(5)
    raise RuntimeError(f"搜索失败：{last_err}")


def item_to_row(it: dict, d: str, pid: str, day: str, topic: str,
                arm: str, pas: int, rank: int) -> dict:
    """不丢弃非 video 类型（实测前 20 条里有 3–4 条 ketang 课程推广）。

    用户在前 20 条里确实看到了它们，删掉会破坏"前 20 条"口径，
    因此保留、标 is_ad=1、note 记类型，分析时做含/去推广双版本。
    """
    itype = it.get("type", "")
    is_ad = 1 if (it.get("is_union_video") or itype != "video") else 0
    note = f"type={itype}" if itype != "video" else ""

    bvid = (it.get("bvid") or "").strip()
    if not bvid:
        aid = it.get("aid") or it.get("id")
        bvid = (f"av{aid}" if aid else
                "h" + hashlib.md5(f"{it.get('author','')}|{it.get('title','')}".encode()).hexdigest()[:10])

    def as_int(v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return ""

    return {
        "date": d, "pid": pid, "day": day, "topic": topic,
        "arm": arm, "pass": pas, "rank": rank, "bvid": bvid,
        "mid": it.get("mid", ""), "author": it.get("author", ""),
        "title_raw": it.get("title", ""), "title_clean": clean_title(it.get("title", "")),
        "pubdate": as_int(it.get("pubdate")), "play": as_int(it.get("play")),
        "danmaku": as_int(it.get("danmaku", it.get("video_review", ""))),
        "is_ad": is_ad, "op_l1": "", "op_l2": "", "coder": "", "note": note,
    }


def whoami(cookie: str) -> dict:
    return http_json("https://api.bilibili.com/x/web-interface/nav", cookie)


# ---------------------------------------------------------------- 写盘

def write_json(path: Path, items: list, force: bool) -> None:
    if path.exists() and not force:
        raise RuntimeError(
            f"拒绝覆盖已存在文件：{path.name}\n"
            f"v1 的教训：同日重跑会静默覆盖。若确实要重采，先手动改名或加 --force。")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def append_reqlog(path: Path, row: dict) -> None:
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["ts", "arm", "pass", "word", "n_items", "note"])
        if new:
            w.writeheader()
        w.writerow(row)


# ---------------------------------------------------------------- 自检

def self_check(rows: list, words: list) -> bool:
    """dual 协议跑完后打印 A1 vs A2 / L1 vs L2 / L1 vs A1。"""
    def ids(word, arm, pas):
        return [r["bvid"] for r in rows
                if r["topic"] == word and r["arm"] == arm and r["pass"] == pas]

    print("\n" + "=" * 74)
    print("确定性自检（H6）与主效应量")
    print("=" * 74)
    print(f"{'词':<8}{'A1vsA2':>9}{'L1vsL2':>9}{'L1vsA1':>9}{'前5(L1,A1)':>12}  判定")
    ok = True
    for w in words:
        a1, a2 = ids(w, "A", 1), ids(w, "A", 2)
        l1, l2 = ids(w, "L", 1), ids(w, "L", 2)
        if any(len(ids_) != 20 for ids_ in (a1, a2, l1, l2)):
            print(f"{w:<8}  缺失或不足20条，未通过")
            ok = False
            continue
        ja, jl, jm = jaccard(a1, a2), jaccard(l1, l2), jaccard(l1, a1)
        verdict = "通过"
        if ja < 1.0:
            verdict = "!! A1≠A2，该单元作废重采"
            ok = False
        elif jl < 0.80:
            verdict = "! L 态不稳定，标 L_unstable"
            ok = False
        print(f"{w:<8}{ja:>9.3f}{jl:>9.3f}{jm:>9.3f}{overlap(l1, a1, 5):>12}  {verdict}")
    print("-" * 74)
    print("判读：A1vsA2 必须为 1.000；L1vsL2 ≥0.80；L1vsA1 是主效应量，"
          "越小说明登录态与匿名的差别越大")
    return ok


def ids_of(path: Path) -> list:
    """从原始 JSON 取 bvid 列表，兜底逻辑与 item_to_row 完全一致。"""
    if not path.exists():
        return []
    items = json.loads(path.read_text(encoding="utf-8"))[:20]
    out = []
    for it in items:
        b = (it.get("bvid") or "").strip()
        if not b:
            aid = it.get("aid") or it.get("id")
            b = (f"av{aid}" if aid else
                 "h" + hashlib.md5(f"{it.get('author','')}|{it.get('title','')}".encode()).hexdigest()[:10])
        out.append(b)
    return out


def recheck(date: str, pid: str, words: list) -> int:
    """不重新请求，只复核已落盘的原始 JSON。每日校验用。"""
    print(f"复核 {date} | {pid} | 词={len(words)}")
    print("=" * 78)
    print(f"{'词':<9}{'A1vsA2':>9}{'L1vsL2':>9}{'L1vsA1':>9}{'前5(L1,A1)':>11}{'前10':>8}  判定")
    bad, miss = [], []
    for w in words:
        a1 = ids_of(RAW_DIR / f"{date}_{pid}_{w}_Ap1.json")
        a2 = ids_of(RAW_DIR / f"{date}_{pid}_{w}_Ap2.json")
        l1 = ids_of(RAW_DIR / f"{date}_{pid}_{w}_Lp1.json")
        l2 = ids_of(RAW_DIR / f"{date}_{pid}_{w}_Lp2.json")
        if any(len(ids_) != 20 for ids_ in (a1, a2, l1, l2)):
            print(f"{w:<9}  文件缺失或不足20条")
            miss.append(w)
            continue
        ja, jl, jm = jaccard(a1, a2), jaccard(l1, l2), jaccard(l1, a1)
        verdict = "通过"
        if ja < 1.0:
            verdict = "!! A1≠A2 该单元作废"
            bad.append(w)
        elif jl < 0.80:
            verdict = "! L 不稳定"
            bad.append(w)
        print(f"{w:<9}{ja:>9.3f}{jl:>9.3f}{jm:>9.3f}{overlap(l1, a1, 5):>11}"
              f"{overlap(l1, a1, 10):>8}  {verdict}")
    print("=" * 78)
    if miss:
        print(f"缺文件：{', '.join(miss)}")
    if bad:
        print(f"需重采：{', '.join(bad)}")
        return 1
    print("全部单元通过确定性自检。" if not miss else "有缺失，无法判定全部通过。")
    return 0 if not miss else 1


# ---------------------------------------------------------------- 主流程

def main() -> int:
    ap = argparse.ArgumentParser(description="B站同词搜索采集器 v3（双基线）")
    ap.add_argument("--pid", default="P1", help="被试编号 P1..P5")
    ap.add_argument("--day", default="D1", help="D0/D1/D2/D3，写进文件名与数据列")
    ap.add_argument("--protocol", default="dual", choices=["dual", "buvid3", "single"],
                    help="dual=每词 A1L1A2L2；buvid3=A/B/C 三条件；single=单次")
    ap.add_argument("--word", default="", help="single 协议用，单个词")
    ap.add_argument("--arm", default="C", choices=["A", "B", "C", "L"], help="single 协议用")
    ap.add_argument("--topics", default=",".join(WORDS_LOCKED), help="逗号分隔词表")
    ap.add_argument("--date", default=str(date_cls.today()), help="采集日期 YYYY-MM-DD")
    ap.add_argument("--interval", type=float, nargs=2, default=(3.0, 5.0),
                    metavar=("MIN", "MAX"), help="请求间隔秒数")
    ap.add_argument("--force", action="store_true", help="允许覆盖已存在文件（慎用）")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不请求不写盘")
    ap.add_argument("--whoami", action="store_true", help="只验证登录态")
    ap.add_argument("--recheck", action="store_true",
                    help="不发起请求，只复核已落盘的原始 JSON（每日校验用）")
    args = ap.parse_args()

    env = load_env(ENV_FILE)

    if args.whoami:
        cookie = build_cookie(args.pid, env, "C")
        data = whoami(cookie)
        body = data.get("data") or {}
        ok = bool(body.get("isLogin"))
        print(f"接口 code = {data.get('code')} ({data.get('message')})")
        print(f"isLogin  = {ok}")
        print(f"昵称     = {body.get('uname', '-')}")
        print(f"mid      = {body.get('mid', '-')}")
        print(f"cookie   = {'已携带' if cookie else '空（未找到 SESSDATA）'}")
        print(f"buvid3   = {'有' if env.get('BUVID3_' + args.pid) else '无'}")
        if ok:
            print("\n✓ 登录态有效")
            return 0
        print("\n✗ 登录态无效：SESSDATA 为空、过期或复制不完整")
        return 4

    words = [t.strip() for t in args.topics.split(",") if t.strip()]

    if args.recheck:
        return recheck(args.date, args.pid, words)

    # 组装请求计划
    if args.protocol == "dual":
        plan = [(w, arm, pas) for pas in (1, 2) for w in words for arm in ("A", "L")]
    elif args.protocol == "buvid3":
        plan = [(w, arm, 1) for w in words for arm in ("A", "B", "C")]
    else:
        if not args.word:
            print("single 协议需要 --word", file=sys.stderr)
            return 1
        plan = [(args.word, args.arm, 1)]

    # 非 A 臂都需要登录凭证，缺了直接拒绝，避免匿名结果污染正式数据
    if not env.get(f"SESSDATA_{args.pid}") and any(a in ("C", "L") for _, a, _ in plan):
        print(f"拒绝执行：env/.env 中没有 SESSDATA_{args.pid}", file=sys.stderr)
        return 3

    est = len(plan) * (sum(args.interval) / 2 + 1.5)
    print(f"{args.date} | {args.pid} | {args.day} | 协议={args.protocol} | "
          f"词={len(words)} | 请求={len(plan)} 次 | 预计 {est/60:.1f} 分钟")
    print("-" * 74)

    if args.dry_run:
        for w, arm, pas in plan:
            print(f"  {w:<10} arm={arm} pass={pas}")
        print("\n[dry-run] 未发起任何请求。")
        return 0

    # Refuse before network activity, so a repeat cannot overwrite or pollute a run.
    targets = [RAW_DIR / f"{args.date}_{args.pid}_{w}_{arm}p{pas}.json" for w,arm,pas in plan]
    targets.append(DATA_DIR / f"{args.date}_{args.pid}_{args.day}_{args.protocol}.csv")
    if not args.force and any(path.exists() for path in targets):
        print('拒绝执行：计划输出已有文件；本次未发起搜索请求。请使用独立轮次目录。', file=sys.stderr)
        return 5

    rows, reqlog = [], RAW_DIR / f"{args.date}_{args.pid}_requests.csv"
    failures = []

    for i, (w, arm, pas) in enumerate(plan):
        try:
            cookie = build_cookie(args.pid, env, arm)
            data = search_once(w, cookie)
            items = (data.get("data") or {}).get("result") or []
            stamp = datetime.now().strftime("%H:%M:%S")
            out = RAW_DIR / f"{args.date}_{args.pid}_{w}_{arm}p{pas}.json"
            write_json(out, items, args.force)

            for rank, it in enumerate(items[:20], start=1):
                rows.append(item_to_row(it, args.date, args.pid, args.day, w, arm, pas, rank))

            append_reqlog(reqlog, {"ts": stamp, "arm": arm, "pass": pas,
                                   "word": w, "n_items": len(items[:20]), "note": ""})
            print(f"  {stamp}  {w:<10} arm={arm} pass={pas}  条数={len(items[:20]):<3} "
                  f"首条={(items[0].get('author', '-') if items else '-')}")
            if len(items[:20]) < 20:
                print(f"      <-- 不足 20 条，标 short_result")
        except Exception as e:
            failures.append((w, arm, pas, str(e)))
            print(f"  ✗ {w} arm={arm} pass={pas} 失败：{e}", file=sys.stderr)
            append_reqlog(reqlog, {"ts": datetime.now().strftime("%H:%M:%S"), "arm": arm,
                                   "pass": pas, "word": w, "n_items": 0, "note": f"FAIL:{e}"})

        if i < len(plan) - 1:
            time.sleep(random.uniform(*args.interval))

    if not rows:
        print("全部请求失败，未写 CSV", file=sys.stderr)
        return 2

    out_csv = DATA_DIR / f"{args.date}_{args.pid}_{args.day}_{args.protocol}.csv"
    if out_csv.exists() and not args.force:
        print(f"拒绝覆盖 {out_csv.name}；先改名或加 --force", file=sys.stderr)
        return 5
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8-sig") as f:
        wr = csv.DictWriter(f, fieldnames=FIELDS)
        wr.writeheader()
        wr.writerows(rows)
    print("-" * 74)
    print(f"已写入 {out_csv.relative_to(BASE)}（{len(rows)} 行）")
    print(f"请求日志 {reqlog.relative_to(BASE)}")

    quality_ok = True
    if args.protocol == "dual":
        ok = self_check(rows, words)
        quality_ok = ok
        if not ok:
            print("\n⚠ 有单元未通过确定性自检，必须先处理再进入编码。")

    if failures:
        print(f"\n有 {len(failures)} 次请求失败：")
        for w, arm, pas, msg in failures:
            print(f"  - {w} / {arm} / pass{pas}: {msg}")
        return 2
    if not quality_ok:
        return 6
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as e:
        print(f"失败：{e}", file=sys.stderr)
        sys.exit(2)
