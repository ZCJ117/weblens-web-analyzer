"""Build the 14-slide final defense deck from real screenshots and evidence."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

OUT_PATH = ROOT / "docs" / "终期答辩.pptx"
SHOTS = ROOT / "docs" / "screenshots"
EVIDENCE = ROOT / "docs" / "evidence"

PAPER, INK, BODY, MUTED, LINE = "FAF8F3", "14213D", "1F2937", "64748B", "E5E1D8"
TEAL, TEAL_BG, AMBER, AMBER_BG, WHITE = "0F766E", "E6F4F0", "D97706", "FFF7ED", "FFFFFF"
FONT, MONO = "Microsoft YaHei", "Consolas"


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value.lstrip("#"))


def _style_run(run, size, color, bold=False, font=FONT, italic=False, ea_font=None):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    r_pr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        node = r_pr.find(qn(tag))
        if node is None:
            node = r_pr.makeelement(qn(tag), {})
            r_pr.append(node)
        node.set("typeface", ea_font or font)


def _rect(slide, x, y, w, h, fill, line=None, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    if rounded:
        shape.adjustments[0] = 0.08
    return shape


def _text(slide, x, y, w, h, text, size=18, color=BODY, bold=False, align=PP_ALIGN.LEFT,
          anchor=MSO_ANCHOR.TOP, font=FONT, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    frame.vertical_anchor = anchor
    for index, line in enumerate(str(text).split("\n")):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = 1.18
        run = paragraph.add_run()
        run.text = line
        _style_run(run, size, color, bold, font, italic)
    return box


def _bullets(slide, x, y, w, h, items, size=16, color=BODY, gap=10):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    for index, (head, body) in enumerate(items):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.line_spacing = 1.22
        paragraph.space_after = Pt(gap)
        marker = paragraph.add_run()
        marker.text = "• "
        _style_run(marker, size, AMBER, True)
        if head:
            run_head = paragraph.add_run()
            run_head.text = head
            _style_run(run_head, size, TEAL, True)
        if body:
            run_body = paragraph.add_run()
            run_body.text = ("  " if head else "") + body
            _style_run(run_body, size, color)
    return box


def _notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def _new_slide(prs, title, kicker):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background.fill
    background.solid()
    background.fore_color.rgb = rgb(PAPER)
    _rect(slide, 0.6, 0.5, 0.55, 0.07, TEAL)
    _text(slide, 0.6, 0.65, 11.5, 0.3, kicker, 10.5, TEAL, True)
    _text(slide, 0.6, 0.95, 12.1, 0.75, title, 29, INK, True)
    _rect(slide, 0.6, 1.78, 12.13, 0.02, LINE)
    return slide


def _footer(slide, number):
    _text(slide, 0.6, 7.08, 8.0, 0.25, "WebLens · 网页内容采集与可视化分析平台", 9.5, MUTED)
    _text(slide, 12.0, 7.08, 0.75, 0.25, f"{number:02d}", 9.5, MUTED, align=PP_ALIGN.RIGHT)


def _pick(*names):
    for name in names:
        for folder in (SHOTS, ROOT / "docs"):
            candidate = folder / name
            if candidate.exists():
                return candidate
    raise FileNotFoundError(f"缺少截图：{names}；请先完成任务 16/17 的浏览器验收")


def _add_image(slide, path, x, y, w, h, border=True):
    if border:
        _rect(slide, x, y, w, h, WHITE, LINE, rounded=True)
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min(w / iw, h / ih)
    nw, nh = iw * scale, ih * scale
    left = x + (w - nw) / 2
    top = y + (h - nh) / 2
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), width=Inches(nw), height=Inches(nh))


def _code_box(slide, x, y, w, h, lines, size=12):
    _rect(slide, x, y, w, h, INK, rounded=True)
    box = slide.shapes.add_textbox(Inches(x + 0.2), Inches(y + 0.16), Inches(w - 0.4), Inches(h - 0.32))
    frame = box.text_frame
    frame.word_wrap = True
    for index, line in enumerate(lines):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.line_spacing = 1.2
        run = paragraph.add_run()
        run.text = line
        _style_run(run, size, "E2E8F0", False, MONO, ea_font=FONT)


def _table(slide, x, y, w, h, headers, rows, col_widths):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    table = shape.table
    for index, width in enumerate(col_widths):
        table.columns[index].width = Inches(width)
    for c, head in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(TEAL)
        cell.margin_left = cell.margin_right = Inches(0.08)
        cell.margin_top = cell.margin_bottom = Inches(0.05)
        paragraph = cell.text_frame.paragraphs[0]
        run = paragraph.add_run()
        run.text = head
        _style_run(run, 12, WHITE, True)
    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row):
            cell = table.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(WHITE if r % 2 else "F5F2EA")
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.04)
            paragraph = cell.text_frame.paragraphs[0]
            run = paragraph.add_run()
            run.text = str(value)
            _style_run(run, 10.5, BODY, c == 0)


def _summary_line(path: Path, fallback: str) -> str:
    if not path.exists():
        return fallback
    lines = []
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        clean = raw.strip("= \t")
        if (" passed" in clean or " failed" in clean or " error" in clean) and " in " in clean:
            lines.append(clean)
    if not lines:
        return fallback
    return re.sub(r"\s+in\s+[0-9.]+s.*$", "", lines[-1])


def _read_kv(path: Path, key: str, fallback: str) -> str:
    if path.exists():
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith(key + "="):
                return line.split("=", 1)[1].strip()
    return fallback


def slide_cover(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(INK)
    _rect(slide, 0, 0, 0.18, 7.5, TEAL)
    _rect(slide, 0.8, 1.35, 0.08, 2.6, AMBER)
    _text(slide, 1.15, 1.3, 10.5, 0.4, "SOFTWARE ENGINEERING PRACTICUM · FINAL DEFENSE", 12, "5EEAD4", True)
    _text(slide, 1.15, 1.85, 11.0, 1.7, "WebLens 网页内容采集\n与可视化分析平台", 42, PAPER, True)
    _text(slide, 1.15, 3.75, 10.5, 0.5, "一个公开 URL，完成抓取、清洗、词频分析与多引擎可视化", 18, "CBD5E1")
    _text(slide, 1.15, 5.25, 10.5, 0.4, "答辩人：[姓名]   学号：[学号]   班级：[班级]", 14, PAPER)
    _text(slide, 1.15, 5.7, 10.5, 0.4, "指导教师：[指导教师]   日期：[日期]", 14, "CBD5E1")
    _text(slide, 10.0, 6.85, 2.7, 0.3, "GitHub · Streamlit Cloud", 10, "94A3B8", align=PP_ALIGN.RIGHT)
    _notes(
        slide,
        "【0:00–0:40】各位老师好，我是[姓名]，来自[班级]。我汇报的实训项目是 WebLens 网页内容采集与可视化分析平台。"
        "项目从用户输入一个公开网页地址开始，自动完成安全校验、抓取解码、正文解析、中文清洗分词、词频统计和可视化，"
        "并部署到 Streamlit Community Cloud，可以通过公开链接直接访问。下面开始汇报。",
    )


def slide_agenda(prs):
    slide = _new_slide(prs, "汇报目录", "AGENDA")
    items = [
        ("01", "项目背景与目标", "信息过载、课程综合目标与产品定位"),
        ("02", "系统架构与技术选型", "分层架构、端到端数据流、requests / BeautifulSoup / Streamlit / ECharts"),
        ("03", "核心实现与功能演示", "安全抓取、编码识别、清洗分词漏斗、多引擎可视化、6 个标签页"),
        ("04", "测试与质量保障", "分层自动化测试、集成与真实网络测试、云端验收"),
        ("05", "部署上线与总结展望", "GitHub、Streamlit Cloud、不足与后续扩展"),
    ]
    for index, (number, title, subtitle) in enumerate(items):
        y = 2.08 + index * 0.93
        _text(slide, 0.7, y, 0.8, 0.55, number, 26, TEAL, True)
        _text(slide, 1.65, y - 0.02, 10.9, 0.4, title, 19, INK, True)
        _text(slide, 1.65, y + 0.38, 10.9, 0.34, subtitle, 12, MUTED)
        if index < len(items) - 1:
            _rect(slide, 1.65, y + 0.8, 10.9, 0.01, LINE)
    _footer(slide, 2)
    _notes(slide, "【0:40–1:10】汇报分为五个部分：先说明项目背景与目标，再介绍系统架构和技术选型，随后演示核心功能与实现，接着汇报测试和部署结果，最后总结不足与展望。")


def slide_background(prs):
    slide = _new_slide(prs, "项目背景与目标：把网页变成可解释的数据", "CONTEXT & GOALS")
    cards = [
        ("背景与痛点", TEAL, [
            ("噪声多：", "导航、广告、脚本淹没正文；"),
            ("编码乱：", "UTF-8 与 GBK 混杂，复制易乱码；"),
            ("效率低：", "人工摘录、分词与统计耗时。"),
        ]),
        ("我们的方案", AMBER, [
            ("输入：", "公开 URL 或内置离线样例与参数；"),
            ("处理：", "抓取 → 解析 → 清洗分词 → 指标；"),
            ("输出：", "6 个标签页、图表与 8 类下载。"),
        ]),
        ("目标与边界", TEAL, [
            ("范围：", "单页、即时分析，无账号无数据库；"),
            ("边界：", "仅公开静态 HTML，拦截内网与非法跳转；"),
            ("可复现：", "离线样例兜底，本地与云端一致。"),
        ]),
    ]
    for index, (title, accent, bullets) in enumerate(cards):
        x = 0.6 + index * 4.12
        _rect(slide, x, 2.1, 3.84, 3.7, WHITE, LINE, rounded=True)
        _rect(slide, x, 2.1, 3.84, 0.08, accent)
        _text(slide, x + 0.24, 2.32, 3.36, 0.4, title, 18, INK, True)
        _bullets(slide, x + 0.2, 2.9, 3.46, 2.7, bullets, size=12.5, gap=8)
    _rect(slide, 0.6, 6.08, 12.13, 0.62, TEAL_BG, rounded=True)
    _text(slide, 0.82, 6.2, 11.7, 0.36, "项目定位：课程综合实训 + 轻量内容分析工具 —— 可测试、可解释、可公开访问的端到端作品。", 12.5, TEAL, True)
    _footer(slide, 3)
    _notes(
        slide,
        "【1:10–2:10】网页是主要的信息载体，但正文常被导航、广告和脚本淹没，编码不统一，人工整理效率很低。"
        "WebLens 的方案是输入一个公开 URL 或选择离线样例，自动完成抓取、解析、清洗分词和指标计算，输出 6 个标签页与多种下载文件。"
        "目标范围很明确：单页即时分析，只处理公开静态 HTML，不需要账号和数据库，并且用离线样例保证演示可复现。",
    )


def slide_dataflow(prs):
    slide = _new_slide(prs, "总体方案：8 个阶段组成端到端数据流", "SOLUTION & DATA FLOW")
    _add_image(slide, ROOT / "docs" / "diagrams" / "data_flow.png", 0.7, 2.0, 11.95, 4.25, border=False)
    _text(slide, 0.6, 6.5, 12.13, 0.3, "输入 → 安全校验 → 抓取解码 → 解析 → 清洗分词 → 指标 → 可视化与导出", 12, MUTED, align=PP_ALIGN.CENTER)
    _footer(slide, 4)
    _notes(
        slide,
        "【2:10–3:10】整体数据流分为 8 个阶段。第一，接收 URL 或离线样例以及 Top N、最小词长、停用词和主题参数。"
        "第二，对 URL 做语法和 SSRF 安全校验。第三，手动处理重定向并流式抓取。第四，按响应头、BOM、HTML meta、chardet 和兜底顺序识别编码。"
        "第五，用 BeautifulSoup 抽取正文、段落、链接和图片。第六，正则清洗、停用词过滤、jieba 分词和 Counter 计数，形成 5 段词频漏斗。"
        "第七，计算页面和段落指标，并按开篇、中段、结尾切片。最后，由图表引擎渲染，同时支持 CSV、JSON、TXT、HTML 等导出。",
    )


def slide_architecture(prs):
    slide = _new_slide(prs, "系统架构：UI、管线、图表与导出的清晰分层", "ARCHITECTURE")
    _add_image(slide, ROOT / "docs" / "diagrams" / "architecture.png", 0.6, 2.2, 7.65, 4.25, border=False)
    bullets = [
        ("展示层", "app.py + ui/layout + 6 个标签页；侧边栏参数与结果状态保存在 session_state。"),
        ("核心管线", "url_safety → fetcher → parser → cleaner → metrics，全部由 pipeline.py 编排。"),
        ("输出层", "charts 负责 4 类图表；storage 负责 JSON/CSV/TXT 序列化，cli.py 复用同一管线。"),
        ("部署", "公开 GitHub 仓库连接 Streamlit Cloud，main 分支推送即自动重建。"),
        ("隔离设计", "外部请求与 DNS 解析可注入测试替身，异常统一转为带建议的中文错误。"),
    ]
    _bullets(slide, 8.55, 2.05, 4.2, 4.7, bullets, size=13.5, gap=9)
    _footer(slide, 5)
    _notes(
        slide,
        "【3:10–4:10】架构上分为四层。展示层是 Streamlit 应用，负责侧边栏参数、错误卡片和 6 个结果标签页。"
        "核心处理管线由 pipeline.py 串联安全校验、抓取解码、页面解析、清洗分词和指标计算，每一步都有独立模块和单元测试。"
        "输出层中，charts 封装 ECharts、Seaborn、Streamlit 原生图表和 Pyecharts，storage 负责所有导出，CLI 复用同一套管线。"
        "部署上，GitHub 公开仓库连接 Streamlit Cloud，向 main 推送后自动重建。这样的分层让模块边界清晰，也方便测试时注入假的 session 和 DNS 解析器。",
    )


def slide_demo_overview(prs):
    slide = _new_slide(prs, "功能演示：页面总览与词频分析", "DEMO 01")
    left = _pick("cloud_overview.png", "local_overview.png")
    right = _pick("cloud_words.png", "local_words.png")
    _add_image(slide, left, 0.6, 1.98, 5.95, 3.75)
    _add_image(slide, right, 6.78, 1.98, 5.95, 3.75)
    _text(slide, 0.6, 5.86, 5.95, 0.6, "页面总览：6 个 KPI 卡片、编码与耗时信息、清洗漏斗瀑布图、高频词 Top 10。", 11.5, BODY)
    _text(slide, 6.78, 5.86, 5.95, 0.6, "词频分析：水平柱状图、ECharts 词云、词频明细表与清洗文本预览/下载。", 11.5, BODY)
    _text(slide, 0.6, 6.62, 12.13, 0.3, "同一份 AnalysisResult 驱动 6 个标签页；调整参数后重新分析即可刷新全部视图。", 12, TEAL, True, align=PP_ALIGN.CENTER)
    _footer(slide, 6)
    _notes(
        slide,
        "【4:10–5:10】这一页是云端运行的真实截图。左侧是页面总览：顶部 6 个 KPI 展示正文字符、有效词、段落、链接、图片和估算阅读时间；"
        "下面展示页面标题、编码来源与耗时，再用瀑布图展示清洗漏斗：从 jieba 原始词元，到去内置停用词、去自定义停用词、过滤过短词和纯数字，最后得到有效词。"
        "右侧是词频分析标签页：水平柱状图显示 Top N 词频，词云用内联的 ECharts 词云扩展渲染，下方是明细表和清洗文本预览。"
        "这里特别说明，正文清洗保留数字，纯数字是在词元过滤阶段被剔除的，这样漏斗每一阶段的变化都有意义。",
    )


def slide_demo_more(prs):
    slide = _new_slide(prs, "功能演示：篇章结构、动态图表与导出", "DEMO 02")
    left = _pick("cloud_structure.png", "local_structure.png")
    right = _pick("cloud_dynamic.png", "local_dynamic.png")
    _add_image(slide, left, 0.6, 1.98, 5.95, 3.75)
    _add_image(slide, right, 6.78, 1.98, 5.95, 3.75)
    _text(slide, 0.6, 5.86, 5.95, 0.6, "篇章结构：双折线、累计字符 st.line_chart、Seaborn 直方图/回归图/pairplot 与段落表。", 11.5, BODY)
    _text(slide, 6.78, 5.86, 5.95, 0.6, "动态图表：Pyecharts Timeline 展示开篇/中段/结尾 Top 10，支持 4 套主题与离线 HTML。", 11.5, BODY)
    _text(slide, 0.6, 6.62, 12.13, 0.3, "链接域名环形饼图、链接/图片明细与 JSON、TXT、原始 HTML、4 个 CSV、独立时间轴 HTML 共 8 类下载。", 12, TEAL, True, align=PP_ALIGN.CENTER)
    _footer(slide, 7)
    _notes(
        slide,
        "【5:10–6:00】第二个演示页覆盖篇章结构、动态图表和导出。左侧结构页中，双折线对比每个段落的字符数和有效词数，"
        "原生 st.line_chart 显示累计字符数，Seaborn 负责段落长度分布、长度与有效词数的回归图——图上标出 Pearson 相关系数——以及四个指标的成对关系图，成对关系图会均匀抽样，避免段落太多导致渲染缓慢。"
        "右侧动态图表使用 Pyecharts Timeline，按开篇、中段、结尾三段展示 Top 10 高频词，可以在 LIGHT、DARK、MACARONS、CHALK 四套主题间切换。"
        "点击生成独立 HTML 后，后端先调用 render() 再替换远端脚本为内联脚本，下载后可以离线打开并拖动时间轴。链接域名饼图、链接和图片表格，以及各类下载都已验证。",
    )


def slide_core_fetch(prs):
    slide = _new_slide(prs, "核心技术一：安全抓取与编码识别", "CORE 01")
    bullets = [
        ("五道安全闸：", "仅 http/https、80/443 端口、无 URL 凭据、长度 ≤ 2048；解析全部 DNS 地址，拒绝回环/私网/链路本地/组播/保留/未指定与 IPv4 映射地址。"),
        ("逐跳重定向：", "禁用 requests 自动跳转，手动最多 3 跳，每跳重新解析域名并校验，检测循环与非法跳转。"),
        ("流式上限与重试：", "仅 GET；固定 UA/Accept/Accept-Language；上限 3 MiB；超时 (5s, 15s)；仅连接错误与 5xx 重试一次。"),
        ("编码优先链：", "响应头 charset → BOM → HTML meta → chardet（前 64KB，置信度 ≥ 0.5）→ UTF-8 → GB18030 → 替换解码。"),
        ("错误映射：", "状态码、超时、非 HTML、空正文等统一转为带建议的中文错误卡片；应用不崩溃、不泄露堆栈。"),
    ]
    _bullets(slide, 0.6, 2.0, 6.35, 4.8, bullets, size=13.2, gap=8)
    _code_box(slide, 7.2, 2.05, 5.5, 4.35, [
        "# 1) URL 语法与 SSRF 校验",
        "validate_url_syntax(url)",
        "resolve_and_validate(host)   # 全部地址",
        "",
        "# 2) 手动重定向 + 流式读取",
        "resp = session.get(cur, stream=True,",
        "                   timeout=(5, 15))",
        "",
        "# 3) 编码优先链",
        "响应头 → BOM → meta → chardet → 兜底",
        "",
        "# 4) 超限 / 超时 / 非 HTML → 中文错误",
    ], size=11.5)
    _footer(slide, 8)
    _notes(
        slide,
        "【6:00–6:50】第一项核心技术是安全抓取。因为应用接受用户输入的 URL，必须防止 SSRF：我们只允许 http/https 的 80 和 443 端口，不允许 URL 携带凭据，解析域名得到的全部地址都要检查，拦截回环、私网、链路本地、组播、保留地址以及 IPv4 映射地址，并且关闭 requests 对环境代理的自动信任。"
        "重定向不使用自动跳转，而是手动跟随，最多 3 跳，每一跳都重新做安全校验，避免外网地址跳转到内网。"
        "抓取只发 GET，带明确的请求头和超时，以流式读取限制 3 MiB；只有连接错误和 5xx 重试一次，普通超时和 4xx 不重试。"
        "解码顺序依次尝试响应头、BOM、HTML meta、chardet，再到 UTF-8、GB18030 和替换解码；gb2312 和 gbk 会归一到 gb18030，避免生僻字解码失败。所有已知异常都会转成带建议的中文提示。",
    )


def slide_core_clean(prs):
    slide = _new_slide(prs, "核心技术二：正文解析、清洗与词频漏斗", "CORE 02")
    _code_box(slide, 0.6, 2.05, 5.5, 4.35, [
        "soup = BeautifulSoup(html, \"html.parser\")",
        "# 正文优先：article / main / [role=main]",
        "# 否则对 div/section 的块级文本评分",
        "",
        "# 字符清洗保留数字；纯数字在词元阶段过滤",
        "clean = clean_text(document.main_text, options)",
        "",
        "# jieba 分词 + Counter + 五段漏斗",
        "原始词元 → 去内置停用词 → 去自定义停用词",
        "→ 过短词与纯数字 → 最终有效词",
    ], size=11.5)
    bullets = [
        ("正文抽取：", "复制 DOM 后移除 script/style/nav/header/footer/aside/form/iframe 等噪声；优先 article/main/[role=main]，否则按块级文本长度评分；抽取 h1–h4、p、li、blockquote，至少 10 字并相邻去重。"),
        ("链接与图片：", "从原始 DOM 提取，仅保留 http/https、去 fragment、去重；记录锚文本、域名、是否站内；图片记录 src、alt 与域名。"),
        ("清洗与分词：", "去除实体、URL、邮箱、符号、下划线并折叠空白；jieba 分词后依次过滤内置停用词（可关）、自定义停用词、最小词长与纯数字。"),
        ("指标与切片：", "段落字符数/句子数/平均句长/有效词数、短<80/中 80–200/长>200、阅读分钟 max(1, ceil(字符/400))、域名 Top6+其他、开篇/中段/结尾各 Top 10。"),
        ("漏斗可解释：", "瀑布图首尾柱表示剩余量，中间柱表示该步减少量；tooltip 同时给出减少、剩余和过滤说明。"),
    ]
    _bullets(slide, 6.4, 2.0, 6.35, 4.8, bullets, size=12.4, gap=7)
    _footer(slide, 9)
    _notes(
        slide,
        "【6:50–7:40】第二项核心技术是解析、清洗与词频漏斗。解析时先记录标题、描述、语言和标题层级，再复制 DOM 去掉脚本、样式、导航、页脚等噪声。"
        "正文容器优先选择 article、main 或 role=main；没有时给 div 和 section 的块级文本长度评分。最终抽取标题、段落、列表项和引用块，要求至少 10 个字并做相邻去重。"
        "链接和图片从原始 DOM 提取，只保留 http/https，去重并记录域名和是否站内。"
        "清洗阶段先去除 HTML 实体、URL、邮箱、标点和多余空白，再交给 jieba 分词，依次过滤内置停用词、自定义停用词、过短词与纯数字。这里保留数字到词元阶段再过滤，是为了让瀑布图的每一步减少都有明确原因，也让用户能看懂参数对结果的影响。",
    )


def slide_core_charts(prs):
    slide = _new_slide(prs, "核心技术三：四类可视化引擎与统一数据源", "CORE 03")
    headers = ["引擎 / 组件", "图表与实现", "数据对象与交互"]
    rows = [
        ("streamlit-echarts", "瀑布图、水平柱状图、双折线图、环形饼图", "清洗漏斗 / 高频词 / 段落趋势 / 域名分布；JS tooltip 展示减少量、剩余量与占比"),
        ("Seaborn", "histplot（含 KDE）、regplot、pairplot", "段落长度分布、字符数与有效词数回归（Pearson r）、四指标成对关系（均匀抽样 ≤ 60 段）"),
        ("Streamlit 原生", "st.line_chart、st.dataframe、widgets", "累计正文字符数、词频/段落/链接/图片明细、参数与主题交互"),
        ("Pyecharts + ECharts 词云", "Timeline 动态柱状图（4 套主题）、词云", "开篇/中段/结尾 Top 10 词频；内联 vendor 脚本，支持离线 HTML 导出与保存图片"),
    ]
    _table(slide, 0.6, 2.02, 12.13, 3.35, headers, rows, [2.45, 3.45, 6.23])
    _rect(slide, 0.6, 5.68, 5.95, 1.08, TEAL_BG, rounded=True)
    _text(slide, 0.8, 5.8, 5.55, 0.28, "统一视觉语言", 12, TEAL, True)
    _text(slide, 0.8, 6.12, 5.55, 0.55, "暖纸 #FAF8F3 · 墨色 #14213D · 青绿 #0F766E · 琥珀 #D97706；响应式卡片与 4 套主题。", 10.5, BODY)
    _rect(slide, 6.78, 5.68, 5.95, 1.08, AMBER_BG, rounded=True)
    _text(slide, 6.98, 5.8, 5.55, 0.28, "无 CDN 依赖的离线导出", 12, AMBER, True)
    _text(slide, 6.98, 6.12, 5.55, 0.55, "ECharts 5.5.1 与 echarts-wordcloud 2.1.0 内联；render() 后替换远端脚本，生成可离线打开的时间轴。", 10.5, BODY)
    _footer(slide, 10)
    _notes(
        slide,
        "【7:40–8:20】可视化部分覆盖课程要求的四类引擎。streamlit-echarts 负责瀑布图、水平柱状图、双折线和环形饼图，重点在配置项：瀑布图用透明占位柱堆叠，让中间柱从正确高度起步，tooltip 通过 JS 格式化函数同时展示减少量、剩余量和说明。"
        "Seaborn 使用 histplot 替代已移除的 distplot，绘制带 KDE 的直方图；regplot 显示回归线并计算 Pearson 相关系数；pairplot 展示四个段落指标的关系，并对段落均匀抽样，最多 60 条。"
        "Streamlit 原生图表负责累计字符数线图、数据表和所有交互控件。Pyecharts 负责动态时间轴，支持四套主题；ECharts 词云和 Pyecharts 页面都内联仓库内的 vendor 脚本，因此不依赖公共 CDN，离线 HTML 也能交互。",
    )


def slide_testing(prs):
    slide = _new_slide(prs, "测试与质量保障：分层测试，真实证据", "QUALITY")
    bullets = [
        ("分层覆盖：", "URL 安全、编码、抓取、解析、清洗、指标、四类图表、存储、CLI、UI 辅助函数均有单元测试；管线与 AppTest 覆盖集成流程。"),
        ("网络隔离：", "抓取测试注入伪造 session 与 DNS resolver，默认测试完全离线；真实网络用例用 pytest -m live 单独运行。"),
        ("安全回归：", "内网/回环地址、重定向循环、超限响应、超时、非法编码、空正文、非 HTML 等异常路径均有断言和中文提示。"),
        ("前端安全：", "抓取文本统一 html.escape 后进入自定义 HTML；不执行抓取页面脚本，不使用 unsafe_allow_html 渲染原始正文。"),
        ("端到端验收：", "本地与云端浏览器分别验证 6 个标签页、主题切换、离线 HTML、CSV/JSON/TXT 下载、非法 URL 回退和移动端布局。"),
    ]
    _bullets(slide, 0.6, 2.0, 6.2, 4.8, bullets, size=13, gap=8)
    pytest_summary = _summary_line(EVIDENCE / "pytest.txt", "运行 pytest 生成统计（docs/evidence/pytest.txt）")
    live_summary = _summary_line(EVIDENCE / "live-test.txt", "运行 pytest -m live 生成统计")
    cards = [
        ("自动化测试 · pytest", pytest_summary, TEAL, TEAL_BG),
        ("真实网络端到端 · pytest -m live", live_summary, AMBER, AMBER_BG),
        ("证据归档", "pytest / live / CLI / 分析 JSON / 云端健康检查均保存在 docs/evidence/", MUTED, WHITE),
    ]
    for index, (label, value, accent, fill) in enumerate(cards):
        y = 2.02 + index * 1.55
        _rect(slide, 7.15, y, 5.58, 1.38, fill, LINE, rounded=True)
        _rect(slide, 7.15, y, 0.08, 1.38, accent)
        _text(slide, 7.42, y + 0.16, 5.1, 0.28, label, 11.5, accent, True)
        _text(slide, 7.42, y + 0.54, 5.1, 0.68, value, 14 if index < 2 else 11.5, INK if index < 2 else BODY, index < 2)
    _footer(slide, 11)
    _notes(
        slide,
        "【8:20–9:00】测试采用分层策略。单元测试覆盖安全校验、编码识别、抓取重试、解析、清洗、指标公式、各类图表配置、存储和 CLI；"
        "集成测试用伪造的 session 和 DNS resolver 隔离网络，再用 Streamlit AppTest 走通离线样例和非法 URL 回退流程；另外有标记为 live 的真实网络测试，只在实际联网时单独运行。"
        "安全相关边界都有回归用例，例如内网地址、重定向到私网、响应超过 3 MiB、连接超时、无 meta 的中文编码和只含停用词的页面。右侧是本次交付时真实测试输出的统计，完整日志保存在 docs/evidence 目录中。"
        "本地和云端浏览器也分别做了端到端验收，确认图表渲染、下载、主题切换和移动端布局。",
    )


def slide_deploy(prs):
    slide = _new_slide(prs, "部署上线：GitHub 公开仓库 → Streamlit Cloud", "DEPLOYMENT")
    bullets = [
        ("GitHub 公开仓库：", "main 分支提交完整代码、测试、vendor 资源与文档；不提交 secrets、虚拟环境与运行产物。"),
        ("Streamlit Cloud：", "连接仓库 main 分支与 app.py；requirements.txt 安装依赖，packages.txt 安装 fonts-noto-cjk 中文字体。"),
        ("无 CDN 依赖：", "ECharts 词云与 Pyecharts 时间轴内联仓库脚本，本地、云端与离线导出表现一致。"),
        ("持续部署流程：", "本地全量测试 → git push → 云端自动重建 → 浏览器回归验证（离线样例、在线 URL、安全错误、移动端）。"),
    ]
    _bullets(slide, 0.6, 2.0, 5.45, 3.05, bullets, size=13, gap=8)
    app_url = _read_kv(EVIDENCE / "cloud-health.txt", "app_url", "见 docs/evidence/cloud-health.txt")
    repo_url = _read_kv(EVIDENCE / "cloud-health.txt", "repo_url", "见 docs/evidence/cloud-health.txt")
    _rect(slide, 0.6, 5.16, 5.45, 1.76, AMBER_BG, LINE, rounded=True)
    _rect(slide, 0.6, 5.16, 0.08, 1.76, AMBER)
    _text(slide, 0.86, 5.26, 5.0, 0.25, "公开访问", 11, AMBER, True)
    _text(slide, 0.86, 5.55, 5.0, 0.5, app_url, 11, INK, True)
    _text(slide, 0.86, 6.08, 5.0, 0.4, repo_url, 10.5, BODY)
    _text(slide, 0.86, 6.55, 5.0, 0.3, "公开链接无需登录；首次访问可能需等待冷启动。", 9.5, MUTED)
    cloud_shot = _pick("cloud_overview.png", "cloud_landing.png", "local_overview.png")
    _add_image(slide, cloud_shot, 6.25, 2.0, 6.48, 4.3)
    _text(slide, 6.25, 6.4, 6.48, 0.32, "Streamlit Community Cloud 上的真实运行截图；完整部署记录见 docs/deployment-notes.md。", 10.5, MUTED)
    _footer(slide, 12)
    _notes(
        slide,
        "【9:00–9:35】部署方面，代码推送到公开 GitHub 仓库的 main 分支，Streamlit Cloud 直接连接仓库根目录的 app.py，推送后自动重建。"
        "依赖清单 requirements.txt 安装 Python 库，packages.txt 安装 Noto CJK 中文字体，避免云端图表中文变成方块。词云和 Pyecharts 需要的 ECharts 脚本已经内联进仓库，所以云端和离线导出不依赖外部 CDN。"
        "部署完成后，我们在云端浏览器重新跑了一遍离线样例、在线 URL、非法地址拦截、下载和移动端检查，并保留了公开链接与健康检查证据。",
    )


def slide_summary(prs):
    slide = _new_slide(prs, "总结与展望：从课程知识点到可访问的产品", "SUMMARY & OUTLOOK")
    cards = [
        ("项目成果", TEAL, [
            ("完整链路：", "公开 URL 与离线样例均可完成抓取、解析、清洗、词频与可视化。"),
            ("课程覆盖：", "requests、BeautifulSoup、chardet、存储、正则、jieba、Counter、四类可视化、Streamlit、GitHub 与 Cloud。"),
            ("工程交付：", "单元/集成/真实网络测试、CLI、部署记录、报告与答辩材料齐备。"),
        ]),
        ("不足与边界", AMBER, [
            ("静态首屏：", "不渲染 JavaScript 站点，不处理登录墙与付费墙。"),
            ("单页即时：", "不跨页爬取，不保存历史记录，不提供并发任务队列。"),
            ("通用启发式：", "正文抽取对导航型、列表型页面效果有限；外站可达性受网络影响。"),
        ]),
        ("后续扩展", TEAL, [
            ("采集能力：", "多页/站点级范围、队列限速与 robots 合规检查。"),
            ("分析深度：", "关键词/主题聚类、实体与情感分析、多语言分析。"),
            ("产品化：", "PDF/Word 报告导出、历史对比、缓存、监控与自定义主题。"),
        ]),
    ]
    for index, (title, accent, bullets) in enumerate(cards):
        x = 0.6 + index * 4.12
        _rect(slide, x, 2.1, 3.84, 4.0, WHITE, LINE, rounded=True)
        _rect(slide, x, 2.1, 3.84, 0.08, accent)
        _text(slide, x + 0.24, 2.32, 3.36, 0.4, title, 18, INK, True)
        _bullets(slide, x + 0.2, 2.9, 3.46, 3.05, bullets, size=12, gap=7)
    _text(slide, 0.6, 6.42, 12.13, 0.35, "从课程知识点到一个可访问的真实产品 —— 这是本次实训最大的收获。", 14, TEAL, True, align=PP_ALIGN.CENTER)
    _footer(slide, 13)
    _notes(
        slide,
        "【9:35–9:55】总结一下，项目完成了从 URL 到数据与图表的完整链路，覆盖了课程中的请求、解析、编码、存储、清洗、分词、四类可视化、Streamlit 交互和云部署；同时通过测试、CLI 和文档形成了可复现的工程交付。"
        "不足主要有三点：只处理静态首屏 HTML、单页即时分析不保留历史、通用正文抽取对非文章型页面效果有限。"
        "后续可以扩展多页采集与队列限速、主题聚类和报告导出，并在合规前提下做缓存与监控。我的汇报到此结束。",
    )


def slide_thanks(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(INK)
    _rect(slide, 0, 0, 0.18, 7.5, TEAL)
    _rect(slide, 0.9, 2.05, 0.08, 2.2, AMBER)
    _text(slide, 1.3, 2.0, 8.2, 0.8, "感谢聆听", 44, PAPER, True)
    _text(slide, 1.3, 3.0, 8.2, 0.5, "敬请各位老师批评指正", 22, "CBD5E1")
    _text(slide, 1.3, 5.55, 8.2, 0.4, "答辩人：[姓名]   学号：[学号]   班级：[班级]", 13, "94A3B8")
    _text(slide, 9.2, 2.3, 3.2, 1.2, "Q & A", 54, AMBER, True, align=PP_ALIGN.RIGHT)
    _text(slide, 8.0, 6.75, 4.6, 0.3, "WebLens · 网页内容采集与可视化分析平台", 10, "94A3B8", align=PP_ALIGN.RIGHT)
    _notes(slide, "【9:55–10:00】我的汇报到这里结束，感谢各位老师聆听，欢迎批评指正与提问。")


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "WebLens 网页内容采集与可视化分析平台 · 终期答辩"
    prs.core_properties.subject = "软件系统开发实训"

    slide_cover(prs)
    slide_agenda(prs)
    slide_background(prs)
    slide_dataflow(prs)
    slide_architecture(prs)
    slide_demo_overview(prs)
    slide_demo_more(prs)
    slide_core_fetch(prs)
    slide_core_clean(prs)
    slide_core_charts(prs)
    slide_testing(prs)
    slide_deploy(prs)
    slide_summary(prs)
    slide_thanks(prs)

    for slide_index, slide in enumerate(prs.slides, start=1):
        for shape in slide.shapes:
            right = shape.left + shape.width
            bottom = shape.top + shape.height
            if shape.left < 0 or shape.top < 0 or right > prs.slide_width + 10000 or bottom > prs.slide_height + 10000:
                raise ValueError(f"第 {slide_index} 页元素超出画布：{shape.name}")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT_PATH)
    print(f"saved {OUT_PATH} with {len(prs.slides)} slides")


if __name__ == "__main__":
    main()
