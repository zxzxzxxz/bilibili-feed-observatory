#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成中期报告 docx（A4，宋体小四，1.5 倍行距）"""
import os, json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, '中期报告', '中期报告_同一搜索词下的观点差异.docx')
FIG = os.path.join(ROOT, 'fig')
R = json.load(open(os.path.join(HERE, 'result_pass1.json'), encoding='utf-8'))

SONG, HEI = '宋体', '黑体'


def _font(run, name=SONG, size=12, bold=False, color=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)


def para(doc, text, size=12, bold=False, first_indent=True, align=None,
         space_before=0, space_after=6, name=SONG, line=1.5):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if first_indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        pf.alignment = align
    r = p.add_run(text)
    _font(r, name, size, bold)
    return p


def heading(doc, text, level=1):
    sizes = {1: 15, 2: 13, 3: 12}
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(14 if level == 1 else 10)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.4
    r = p.add_run(text)
    _font(r, HEI, sizes[level], bold=True)
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(10)
    r = p.add_run(text)
    _font(r, SONG, 9)
    r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)


def table(doc, header, rows, widths=None, fs=9, first_col_left=True):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(header):
        hdr[i].text = ''
        p = hdr[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(2)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        _font(r, HEI, fs, bold=True)
        sh = OxmlElement('w:shd')
        sh.set(qn('w:fill'), 'F2F2F2')
        hdr[i]._tc.get_or_add_tcPr().append(sh)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if (i == 0 and first_col_left) \
                else WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(str(v))
            _font(r, SONG, fs)
    if widths:
        t.autofit = False
        lay = OxmlElement('w:tblLayout')
        lay.set(qn('w:type'), 'fixed')
        t._tbl.tblPr.append(lay)
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Cm(w)
    return t


def bul(doc, text, size=12):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.left_indent = Pt(size * 2)
    pf.first_line_indent = Pt(-size)
    pf.space_after = Pt(3)
    r = p.add_run('· ' + text)
    _font(r, SONG, size)
    return p


def picture(doc, path, width=14.5):
    if not os.path.exists(path):
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(path, width=Cm(width))


def page_number_footer(doc):
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    _font(r, SONG, 9)
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    p._p.append(fld)


def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
    sec.top_margin = sec.bottom_margin = Cm(2.54)
    sec.left_margin = sec.right_margin = Cm(2.8)

    st = doc.styles['Normal']
    st.font.name = SONG
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn('w:eastAsia'), SONG)

    # ---------------- 封面 ----------------
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('数据科学课程项目 · 中期报告')
    _font(r, HEI, 12)
    r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run('同一搜索词下的观点差异')
    _font(r, HEI, 22, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(24)
    r = p.add_run('——B 站搜索排序的个人化效应及其边界')
    _font(r, HEI, 13)
    r.font.color.rgb = RGBColor(0x44, 0x44, 0x44)

    info = [
        ('课 程 名 称', '数据科学'),
        ('项 目 方 向', '信息茧房的测量'),
        ('小 组 成 员', '张骏齐　（待补全）'),
        ('指 导 教 师', '（待填）'),
        ('报 告 日 期', '2026 年 11 月 21 日'),
    ]
    t = doc.add_table(rows=0, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for k, v in info:
        cells = t.add_row().cells
        cells[0].width = Cm(4.0)
        cells[1].width = Cm(7.0)
        for idx, txt in enumerate((k, v)):
            p = cells[idx].paragraphs[0]
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(5)
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if idx == 0 else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(txt)
            _font(r, SONG, 11)

    doc.add_page_break()

    # ---------------- 摘要 ----------------
    heading(doc, '摘　要', 1)
    para(doc, '本报告汇报"同一搜索词下的观点差异"课题的中期进展。我们把"信息茧房"这一难以直接观测的命题，'
              '拆成三个可计算的量：两臂结果的集合重合度 J、单元内的有效观点数 e^H、以及主观点方向。'
              '核心操纵是"登录态 L 与同时段匿名 A 对照"——两者相隔 3–5 秒，把平台排序的时间漂移压到最小，'
              '使"账号历史带来的排序改变"可以被单独观察。')
    para(doc, '截至 11 月 21 日，已完成的工作包括：采集工具编写与实测、操纵方式的三条件分解验证、'
              '8 个搜索词锁定与匿名确定性检验、320 条真实数据的采集与观点预标注、以及从原始 JSON 到'
              '指标与图表的全链路跑通。')
    para(doc, '初步结果有三点。第一，登录态与匿名态的前 20 条结果几乎不重合（J = 0.053–0.111，8 个词无一例外），'
              '而匿名态自身先后两次采集完全一致（J = 1.000，8/8），说明差异真实、可重复，不是测量噪声。'
              '第二，这种彻底的改写并没有带来信息来源的集中：两臂的 UP 主数量与来源集中度指数无系统差异。'
              '第三，观点多样性的变化方向并不一致——8 个词中 5 个下降、2 个上升、1 个持平，'
              'Wilcoxon 符号秩检验不显著（p = 0.234）。按预注册的落格规则，4 个话题中没有任何一个'
              '落入"趋同"或"对立"。')
    para(doc, '三点合起来指向一个与通俗预期不同的判断：平台确实彻底改写了"你看到哪些视频"，'
              '但在本样本中没有证据表明它让"你只看一种观点"。我们认为这是值得继续验证的实质性发现，'
              '而不是一次失败。当前主要缺口是被试数量（5 人中仅 1 人到位）与正式人工编码（尚未开始），'
              '下一步安排见第 7 节。')

    para(doc, '关键词：信息茧房；搜索排序；个人化；观点多样性；预注册', size=10.5, first_indent=False,
         space_before=8)

    doc.add_page_break()

    # ---------------- 1 ----------------
    heading(doc, '1　研究问题', 1)
    para(doc, '"信息茧房"的核心命题是：推荐系统依据个人历史筛选内容，使个体接触到的信息趋于单一。'
              '这个命题在传播学上被广泛讨论，但可测量的证据并不充分——多数研究依赖问卷或自我报告，'
              '难以把"人自己选的内容"与"算法推给她的内容"分开。')
    para(doc, '我们选择搜索框作为观测点，理由有三：搜索是算法干预最直接的场景；同一个词提供了天然的对照；'
              '前 20 条结果是可以完整抓取、逐条编码的有限集合。由此，研究问题可以写得非常具体：')
    para(doc, '同一个搜索词，平台给"登录账号"和"同时刻匿名访客"返回的前 20 条，'
              '在结果构成与观点构成上是否存在系统差异？如果存在，是收窄、趋同，还是对立？',
         bold=True)

    heading(doc, '1.1　三个概念的操作定义', 2)
    para(doc, '本课题的关键在于把三个日常用语变成可计算的量。定义如下（括号内为指标）：', first_indent=True)
    table(doc,
          ['概念', '定义', '指标'],
          [['收窄', '一个人这 20 条里"相当于看到了几种观点"变少', 'e^H = exp(香农熵)，k=3'],
           ['趋同', '不同账号的主观点方向趋于一致', '同词下跨账号方向一致率'],
           ['对立', '同词下出现两个对立阵营', '两派单元占比各 ≥30%']],
          widths=[2.6, 8.2, 4.4])
    caption(doc, '表 1　三个概念的操作定义与对应指标')
    para(doc, '其中 e^H 的含义是"有效观点数"：三类观点均匀分布时 e^H = 3，两类各半时 e^H = 2，'
              '一类独大（占 80% 以上）时 e^H 约为 1.3–1.5。相比直接报告熵值，取指数后的数值可以直接读作"相当于看到了几种观点"。',
         space_before=8)
    para(doc, '三者的关系是：收窄发生在个体内，趋同与对立发生在个体间；收窄是前提——'
              '如果一个人在登录态下并没有可观测的收窄，就谈不上个体间的趋同或对立。'
              '这个先后关系决定了后文的判定顺序。')

    # ---------------- 2 ----------------
    heading(doc, '2　实验设计', 1)
    heading(doc, '2.1　操纵方式：为什么是"登录 vs 匿名"', 2)
    para(doc, '最初的设想是操纵"个性化推荐开关"：同一个账号，开与关各采一次，差值就是个性化效应。'
              '这个设计直观，但我们在预实验中把它否掉了。')
    para(doc, '在 13 分钟的间隔下，关闭开关确实让前 5 条结果完全换了一批（重合度 0.029），'
              '看起来因果链成立。但随后的复测显示：把间隔拉长到 21 分钟、"开关"根本不做任何改动，'
              '两次采集的重合度也只有 0.739–0.905。也就是说，之前观察到的 0.029 无法与纯粹的时间漂移区分开——'
              '开关的效果淹没在平台本身的排序抖动里。用这个设计，答辩时只要被问一句"你怎么排除时间漂移"，'
              '整个结论就会塌。')
    para(doc, '最终确定的操纵是"登录态 L 与同时段匿名 A"：先用账号 cookie 采一次，3–5 秒后用不带任何 cookie '
              '的请求再采一次。两者时间紧邻，漂移来不及发生；而登录状态携带的个性化历史，正是我们想观察的自变量。'
              '实测效应量为 J = 0.053–0.143，是开关方案的 6–16 倍。')
    para(doc, '这次否定是我们方法学上最重要的一次自我纠错，也直接决定了后续所有设计。我们把它写进报告，'
              '而不是藏起来，因为"知道什么方案不能用"同样是研究进展。')

    heading(doc, '2.2　因子与规模', 2)
    table(doc,
          ['项目', '设定'],
          [['被试', '5 人（P1–P5），各自真实账号，近 30 天有使用史'],
           ['搜索词', '8 个（4 个话题 × 2 个词），锁定后不得替换'],
           ['天数', '3 天（D1–D3），每天同一时段（±30 分钟）'],
           ['实验臂', 'L 登录态 / A 同时段匿名'],
           ['重复', '每臂 2 遍，用于确定性自检'],
           ['单元', '5 人 × 8 词 = 40 个/天，三天共 120 个观测'],
           ['每单元', '前 20 条，order=totalrank，search_type=video']],
          widths=[3.4, 11.8])
    caption(doc, '表 2　实验设计概览')

    para(doc, '每个单元的采集顺序固定为 A1 → L1（相隔 3–5 秒），8 个词跑完后再来一遍 A2 → L2。'
              '主对比用 L1 vs A1；A1 vs A2、L1 vs L2 用于检验测量本身是否稳定。'
              '这样设计的好处是：即使平台的匿名排序随时间漂移，漂移也被夹在同一个 3–5 秒的窗口里，'
              '不会混进主对比。', space_before=8)

    heading(doc, '2.3　词表', 2)
    table(doc,
          ['话题', '词 1', '词 2', '筛选时 J（匿名 vs 登录）'],
          [['新能源汽车', '新能源汽车', '新能源车', '0.029 / 0.029'],
           ['婚姻', '婚姻', '夫妻关系', '0.028 / 0.030'],
           ['养宠物', '养宠物', '养狗', '0.062 / 0.061'],
           ['AI 与就业', 'AI与就业', 'AI取代工作', '0.030 / 0.062']],
          widths=[3.0, 3.4, 3.4, 5.0])
    caption(doc, '表 3　锁定的 8 个搜索词。J 越小说明该词的排序越容易被账号历史改写')
    para(doc, '词表在开跑前锁定，规则写死：不得因结果好坏替换。若确需更换，必须留下修订记录并说明理由。'
              '这条规则是为了防止"看到数据后挑好看的词"——那是这类研究最常见的失效方式。')

    # ---------------- 3 ----------------
    heading(doc, '3　已完成的工作', 1)

    heading(doc, '3.1　采集工具与数据管道', 2)
    para(doc, '采集脚本 collector.py 共 473 行，仅使用 Python 标准库，不依赖任何第三方包。主要功能：')
    bul(doc, '四种实验臂：A（纯匿名）/ B（仅设备指纹）/ C（完整登录）/ L（同 C），用于三条件分解')
    bul(doc, '协议化采集：dual 协议一次跑完 8 词 × 4 次请求，约 2.5 分钟')
    bul(doc, '确定性自检：跑完自动比对 A1/A2、L1/L2，异常立即提示')
    bul(doc, '防覆盖：文件名带遍历号，默认拒绝覆盖已存在文件（早期版本曾静默覆盖，已修）')
    bul(doc, '失败透明：遇到风控返回空结果时重试并记录，不静默跳过')
    para(doc, '数据管道为：原始 JSON → 每日 CSV（20 个字段）→ 盲编池（删除 pid/arm/pass 并打乱）→ '
              '编码回填 → 指标计算。本次报告的全部分析脚本（词表生成、预标注、指标、出图）均已随附。',
         space_before=6)

    heading(doc, '3.2　前置验证：差异来自账号还是设备', 2)
    para(doc, '登录态与匿名态之间同时改变了两件事：账号历史和设备指纹（buvid3）。如果差异只来自设备指纹，'
              '那我们的操纵就不是"个性化"。为此对 P1 的 4 个词各采三种条件：A 纯匿名、B 仅带 buvid3、C 完整登录。')
    table(doc,
          ['搜索词', 'J(B, A)', 'J(C, B)', 'J(C, A)'],
          [['新能源汽车', '1.000', '0.053', '0.053'],
           ['婚姻', '1.000', '0.111', '0.111'],
           ['养宠物', '0.905', '0.111', '0.111'],
           ['AI 与就业', '1.000', '0.143', '0.143']],
          widths=[4.0, 3.4, 3.4, 3.4])
    caption(doc, '表 4　三条件分解。B 与 A 几乎完全一致，说明设备指纹不解释差异')
    para(doc, '结论明确：B 与 A 的重合度为 1.000（养宠物 0.905，差异仅在尾部 1–2 条），'
              '而一旦加入账号登录，重合度立刻掉到 0.05–0.14。差异来自账号登录状态本身，'
              '不需要再引入设备基线。这一步是后续所有结论的地基。', space_before=8)

    heading(doc, '3.3　数据采集与匿名确定性', 2)
    para(doc, '11 月 15 日对 P1 完成一次中期采集（M1），8 个词 × 2 臂 × 2 遍，共 32 次请求、640 条记录，'
              '耗时约 3 分钟，全程无风控（412 次数为 0）。匿名臂的确定性极好：8 个词的 A1 与 A2 完全一致，'
              'J = 1.000。这符合预期，也说明匿名排序可以当作稳定基线使用。')
    para(doc, '登录臂的自我一致性略低但不影响主体：8 个词中 7 个的 J(L1, L2) 在 0.905–1.000，'
              '养宠物为 0.739（尾部有 1–2 条变动），已按规则标记为 L_unstable，不参与该词的稳定性判断。')

    heading(doc, '3.4　编码手册与预标注', 2)
    para(doc, '观点编码采用一级三类（支持 / 反对 / 中立），判定顺序为：看标题 → 标题不足看简介 → '
              '仍无法判断归"中立"并注明原因。明确不看评论区——评论区的立场不等于内容的立场。'
              '针对边界情形预先统一了口径，例如：反讽标题按实际语义判；新闻转述若无评价倾向判中立；'
              '对比测评若无明确结论判中立；教程类一律判中立。')
    para(doc, '需要如实说明的是：本报告中的 320 条编码为语言模型完成的第一遍预标注，'
              '目的是验证"采集—编码—指标"这条链路能够跑通，并给出初步方向。'
              '它不能替代正式的人工双盲编码，也不能用于计算编码者间一致性。'
              '正式编码将由两名组员独立完成，计算 Cohen\'s κ，κ ≥ 0.7 才进入正式分析。'
              '本报告所有关于观点构成的数字，都应读作"初步的、待人工复核的"。', bold=False)

    # ---------------- 4 ----------------
    heading(doc, '4　初步结果', 1)

    heading(doc, '4.1　结果集被彻底改写', 2)
    para(doc, '先看最基础的问题：登录态和匿名态看到的是不是同一批视频。')
    picture(doc, os.path.join(FIG, 'fig1_重合度.png'))
    caption(doc, '图 1　8 个搜索词的结果集重合度。蓝色为匿名态自身两次采集，橙色为登录态与匿名态')
    w = R['words']
    rows = []
    for k in ['新能源汽车', '新能源车', '婚姻', '夫妻关系', '养宠物', '养狗', 'AI与就业', 'AI取代工作']:
        if k in w:
            d = w[k]
            rows.append([k, f"{d['J20']:.3f}", f"{d['J10']:.3f}", f"{d['J5']:.3f}"])
    table(doc, ['搜索词', 'J（全 20 条）', 'J（前 10 条）', 'J（前 5 条）'], rows,
          widths=[4.6, 3.6, 3.6, 3.4])
    caption(doc, '表 5　分段重合度。三档并列报告，避免整体指标把前部效应稀释掉')
    para(doc, '8 个词的主对比 J 全部落在 0.053–0.111 之间，远低于我们预注册的"生死线"0.80。'
              '换句话说，同一个词，登录账号与匿名访客看到的前 20 条里，只有 1–2 条是重叠的。'
              '而同一匿名态在 40–75 秒内两次采集完全一致（J = 1.000），'
              '这一头一尾夹出了一个清晰的事实：差异来自账号状态，不是随机抖动。', space_before=8)

    heading(doc, '4.2　一个重要但没有信号的指标：来源集中度', 2)
    para(doc, '如果"茧房"真的存在，一个自然的猜想是：登录态下你看到的 UP 主会变少、变集中。'
              '我们直接算了一遍，结果是没有差别。')
    table(doc,
          ['搜索词', 'UP 主数（A → L）', 'HHI（A → L）', 'Top1 作者占比（A → L）'],
          [['新能源汽车', '17 → 19', '0.097 → 0.061', '0.15 → 0.10'],
           ['新能源车', '16 → 17', '0.133 → 0.097', '0.20 → 0.15'],
           ['婚姻', '20 → 20', '0.050 → 0.050', '0.05 → 0.05'],
           ['夫妻关系', '18 → 19', '0.074 → 0.061', '0.10 → 0.10'],
           ['养宠物', '18 → 18', '0.074 → 0.074', '0.10 → 0.10'],
           ['养狗', '20 → 18', '0.050 → 0.074', '0.05 → 0.10'],
           ['AI 与就业', '20 → 19', '0.050 → 0.061', '0.05 → 0.10'],
           ['AI 取代工作', '20 → 19', '0.050 → 0.061', '0.05 → 0.10']],
          widths=[3.2, 4.0, 4.0, 4.0])
    caption(doc, '表 6　来源集中度对比。两臂差异极小且方向不一致，无系统效应')
    para(doc, '登录臂的平均 UP 主数变化为 0（8 个词里 4 个增、3 个减、1 个持平），HHI 在 0.05–0.13 之间小幅晃动，'
              '没有系统性方向。这个"没有结果"的结果很重要，它排除了一个最常见的通俗解释：'
              '"茧房就是把你的信息源收窄到几个大 V"。至少在这批数据里，平台换掉的是一批具体的视频，'
              '而不是换成了更集中的一批人。', space_before=8)

    heading(doc, '4.3　有效观点数：方向不一致', 2)
    picture(doc, os.path.join(FIG, 'fig2_有效观点数配对.png'))
    caption(doc, '图 2　8 个词的有效观点数。绿线下降、红线上升、灰点为持平')
    para(doc, '这是本报告最需要谨慎对待的一组数字。8 个词中有 5 个在登录态下 e^H 下降，'
              '2 个上升，1 个持平；均值变化 −0.167。Wilcoxon 符号秩检验（单侧）W+ = 9.0，'
              '精确 p = 0.234，未达到 0.05 的显著性水平；bootstrap 95% 置信区间为 [−4.64, +2.03]，'
              '跨越零点。')
    para(doc, '更值得注意的是方向本身：新能源汽车与新能源车明显收窄（Δ 分别为 −0.60 与 −0.96），'
              '而婚姻与夫妻关系反而变宽（Δ 分别为 +0.62 与 +0.80）。同一个账号、同一台设备、同一个时段，'
              '两个话题的效应方向完全相反。这直接否定了"个性化会单向收窄"的假设——'
              '至少在 P1 这个账号的历史下，个性化对观点多样性的影响是话题依赖的。')

    heading(doc, '4.4　立场供给率：预注册规则在真实数据上生效', 2)
    picture(doc, os.path.join(FIG, 'fig4_立场构成.png'))
    caption(doc, '图 3　四个话题的一级三类构成与立场供给率')
    para(doc, '在研究设计阶段我们设了一条硬门槛：一个词如果（支持 + 反对）占有效条数的比例低于 0.30，'
              '说明它的话题内容以资讯、教程、娱乐为主，没有足够的立场可供"收窄"，应当退出观点分析。'
              '这条规则是先写死的，不是看到结果才补的。')
    table(doc,
          ['话题', '相关条数', '支持', '反对', '中立', '立场供给率', '判定'],
          [['新能源汽车', '76', '12', '16', '52', '0.368', '进入'],
           ['婚姻', '54', '22', '9', '49', '0.574', '进入'],
           ['AI 与就业', '78', '14', '24', '42', '0.487', '进入'],
           ['养宠物', '69', '11', '4', '65', '0.217', '退出']],
          widths=[3.0, 2.2, 1.8, 1.8, 1.8, 2.6, 2.0])
    caption(doc, '表 7　立场供给率筛查。门槛 0.30 为预注册，未做任何调整')
    para(doc, '养宠物以 0.217 被挡在门外——它的 20 条里八成是萌宠日常与搞笑合集，本来就没有立场可以收窄。'
              '这条规则真正发挥了作用，也提示了一个容易被忽略的事实：搜索结果的绝大部分是消费性内容，'
              '而非观点性内容。任何声称"算法让我只看一种观点"的说法，首先得回答"你的搜索结果里到底有几种观点"。',
         space_before=8)

    heading(doc, '4.5　形态落位：没有观察到典型的茧房', 2)
    bt = R.get('by_topic', {})
    rows = []
    for tp in ['新能源汽车', '婚姻', '养宠物', 'AI与就业']:
        if tp in bt:
            d = bt[tp]
            rows.append([tp, f"{d['eH_A']:.2f}", f"{d['eH_L']:.2f}", f"{d['eH_L'] - d['eH_A']:+.2f}",
                         f"{d['supply']:.2f}", d['zone']])
    table(doc, ['话题', 'e^H(A)', 'e^H(L)', 'Δ', '供给率', '落位'], rows,
          widths=[3.0, 2.2, 2.2, 2.0, 2.0, 3.8])
    caption(doc, '表 8　按预注册阈值（e^H 1.5 / 2.0，方向一致率 0.80）落位')
    picture(doc, os.path.join(FIG, 'fig3_话题级eH.png'))
    caption(doc, '图 4　话题级有效观点数对比')
    para(doc, '按第 0 步先筛供给率，养宠物判为不可判定；余下三个话题中，新能源汽车落在"过渡区"'
              '（e^H(L) = 1.85，介于 1.5 与 2.0 之间），婚姻与 AI 与就业落在"多元共识"'
              '（e^H ≥ 2.0 且两臂主观点方向一致）。', space_before=8)
    para(doc, '四个话题、没有一个落入"趋同"或"对立"。就 P1 这一个账号而言，我们没有观察到典型的茧房形态。')

    # ---------------- 5 ----------------
    heading(doc, '5　阶段性讨论', 1)
    para(doc, '把上面五个结果连起来，可以提出一个有解释力的假说。')
    para(doc, '第一层，平台确实在按账号历史改写排序，而且改写得很彻底：J ≈ 0.10 意味着 90% 的视频被换掉了。'
              '这一点没有争议，也不需要依赖任何编码。')
    para(doc, '第二层，改写的方式不是"把你圈进几个账号"，而是"换一批具体的视频"。'
              '来源集中度没有变化这一负结果，把"茧房 = 只看几个大 V"这个流行解释排除了。')
    para(doc, '第三层，既然来源没有集中，那么"茧房"如果存在，只能体现在观点倾向上——'
              '而这恰恰是必须靠人工编码才能回答的部分。我们的预标注数据显示方向不一致，'
              '但这只是初步的、未经双人复核的结果，不能下结论。')
    para(doc, '第四层，也是最反直觉的一层：大量搜索结果根本没有立场。养宠物话题 81% 是中立内容，'
              '被预注册规则直接判为不可判定。这意味着"信息茧房"这个命题的可检验范围，'
              '可能比想象中窄得多——它只适用于那些确实存在立场分歧的话题。')
    para(doc, '综合起来，我们的初步判断是：个性化对信息环境的影响是"话题依赖"的，不是一个统一的收窄机制。'
              '这个判断如果能在 5 个被试上重复出来，会比"发现茧房存在"更有价值，'
              '因为它解释了大量研究结论互相矛盾的原因——大家都在不同的词上做实验。')

    # ---------------- 6 ----------------
    heading(doc, '6　存在的问题', 1)
    para(doc, '必须如实列出当前的三处缺口，它们直接决定后半程的可行性。')
    heading(doc, '6.1　被试只有 1 人（最严重）', 3)
    para(doc, '原定 5 名被试，目前只有 P1 的账号凭证到位。方案中对被试的要求是"各自真实账号、近 30 天有使用史"，'
              '这意味着无法用虚拟号替代。5 人是做个体间比较（趋同/对立）的最低要求，'
              '只有 1 人时，H2 与 H3 完全无法检验。这是当前唯一的硬阻塞。')
    heading(doc, '6.2　正式编码尚未开始', 3)
    para(doc, '计划中的编码量为 2880 条（5 人 × 8 词 × 3 天，去重后 192 条/人/天）。'
              '目前完成的是 320 条语言模型预标注，仅覆盖 P1 单日、单遍。'
              '人工双盲编码与 κ 检验都尚未开展，因此本报告的观点类结论只能视为方向性提示。')
    heading(doc, '6.3　只覆盖单日、单遍', 3)
    para(doc, '数据来自 11 月 15 日的一次采集，未能验证 H5（跨日持续）。'
              '第 2 遍数据虽已采集，但未做观点编码——它的用途是确定性自检，基于 bvid 集合即可判定，'
              '不需要动用编码人力。这是有意的资源分配，需要在结项时说明。')

    # ---------------- 7 ----------------
    heading(doc, '7　下一步计划', 1)
    table(doc,
          ['阶段', '任务', '完成标准'],
          [['第 1 步', '凑齐 P2–P5 的账号凭证', '5/5 到位，--whoami 可验证'],
           ['第 2 步', '正式人工双盲编码（抽样 40 条先行）', 'Cohen\'s κ ≥ 0.70'],
           ['第 3 步', 'P1 三日报复采（D1–D3）', '每单元 A1=A2 覆盖 ≥90%'],
           ['第 4 步', '全量编码 2880 条并回填', 'master.csv 冻结，缺 ≤5%'],
           ['第 5 步', '指标复算与形态落位', '按 §4.5 同样流程重跑'],
           ['第 6 步', '成文与答辩准备', '图表可追溯到 master 行']],
          widths=[2.2, 7.8, 5.2])
    caption(doc, '表 9　后续工作安排')
    para(doc, '如果第 1 步无法在两周内解决，我们将启动预案：放弃个体间比较，'
              '退为"单被试的时间序列观察"，把研究问题从"不同人被分隔成什么样"'
              '改为"同一个人在不同话题上被改写的方式是否一致"。'
              '后者同样能回答"个性化是否单向收窄"，且只需要 1 个账号——这正是本报告已经在做的事。',
         space_before=8)

    # ---------------- 8 ----------------
    heading(doc, '8　局限', 1)
    para(doc, '以下五点将原样写入结项报告，不做美化。')
    nums = [
        '登录与匿名同时改变了内容池与实验桶，无法完全排除。三条件分解只剥离了设备指纹这一项，'
        '因此措辞必须是"与账号登录状态相关联的排序差异"，不能写成"个性化导致"。',
        '个体间差异只能描述，不能与"个性化之前"对比。匿名臂对所有人近乎相同，'
        '所以"趋同/对立"是在登录态下观测到的形态，不能归因为"个性化造成的分化"。',
        '只观测前 20 条。第 3 页之后无接口权限，结论不能外推到整个结果池。',
        '当前只有 1 名被试、1 天、单平台。不能估计效应在人群中的分布，也不能跨平台推广。',
        'e^H 度量的是观点的类别数，不是强度。两个都持反对但理由相反的账号，在 e^H 上无法区分。',
    ]
    for i, t in enumerate(nums, 1):
        para(doc, f'（{i}）{t}')

    # ---------------- 附录 ----------------
    doc.add_page_break()
    heading(doc, '附录　材料清单', 1)
    table(doc,
          ['路径', '内容'],
          [['collector.py', '采集脚本，473 行，仅标准库'],
           ['data/2026-11-15mid_P1_M1_dual.csv', 'P1 中期采集，640 条，20 字段'],
           ['coded/blind.csv', '盲编池，320 条，已删 pid/arm/pass 并打乱'],
           ['coded/prelabel.csv', '第一遍预标注结果（含 rel 标记）'],
           ['analysis/make_blind.py', '盲编池生成'],
           ['analysis/prelabel.py', '预标注规则与供给率统计'],
           ['analysis/metrics.py', 'J、e^H、Wilcoxon、bootstrap'],
           ['analysis/make_figs.py', '本报告全部图表'],
           ['analysis/result_pass1.json', '指标计算结果（结构化）'],
           ['实验方案.md', '完整研究方案（预注册文档）']],
          widths=[7.6, 7.6])
    caption(doc, '表 10　材料与可复现性清单')
    para(doc, '全部脚本可用 Python 3.13 直接运行，无需额外依赖（绘图部分需 matplotlib）。'
              '预注册的判定规则、阈值、失败分支均固定于实验方案.md，本报告中未作任何调整。',
         space_before=8)

    page_number_footer(doc)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    doc.save(OUT)
    print('saved ->', OUT)
    print('paragraphs:', len(doc.paragraphs))


if __name__ == '__main__':
    build()
