# WebLens 网页内容采集与可视化分析平台 — 设计文档

- 日期：2026-12-24
- 状态：已确认设计，待撰写实施计划
- 依据：`软件系统开发实训-课程内容.md`
- 工作目录：`C:\Users\86178\Desktop\作业\实训`

## 1. 背景与目标

课程文档要求完成从 Python 基础、网络请求与解析、文本处理、数据可视化，到 GitHub 与 Streamlit Cloud 部署，再到课程设计报告与终期答辩的完整实训链路。本项目以“用户输入一个公开网页 URL，系统即时抓取并分析该网页内容”为数据源，把全部知识点串成一个可运行、可上线、可演示的系统。

交付目标：

1. 一个可本地运行、可部署到 Streamlit Community Cloud 的完整项目。
2. 一份公开 GitHub 仓库和可公开访问的 Streamlit 应用链接。
3. 按课程文档五章结构编写的 Word 课程设计报告、答辩 PPT 和 8–10 分钟讲稿。
4. 文档中的爬虫、编码、存储、清洗、正则、分词、可视化、部署知识点均有对应实现、测试和可演示结果。

## 2. 范围与不做的事

**范围内**

- 用户在页面输入一个公开 `http/https` HTML 页面 URL，系统执行一次抓取与完整分析。
- 编码识别、BeautifulSoup 解析、正文/段落/链接/图片提取、文本清洗、jieba 分词、词频统计、指标计算、多类可视化、文件导出。
- 内置离线样例 HTML，作为测试夹具和云端抓取失败时的演示兜底。
- 命令行入口复用同一管线，并将原始 HTML、文本、CSV、JSON、独立 Pyecharts HTML 写入本地运行目录。
- 本地测试、GitHub 建仓推送、Streamlit Cloud 上线、云端验收、报告与答辩材料制作。

**范围外**

- 不自动翻页或抓取同域多页，不做站点级爬虫调度。
- 不执行页面 JavaScript，不支持需要登录、验证码或强反爬的站点，不解析 PDF、图片、音视频或 API 返回。
- 不做用户注册、登录、数据库、跨会话历史记录或多人协作。
- 不做自定义域名注册与 DNS 解析，文档中列为可选。
- 不抓取或下载图片文件本身，只记录图片地址与 alt 文本。

## 3. 技术方案

采用“单页即时分析工作台”方案：

- 前端：Streamlit 单入口应用，侧边栏输入与参数控件，主区域用标签页展示结果。
- 抓取：`requests` GET + 自定义请求头 + 手动重定向与安全校验。
- 编码：响应头、BOM、HTML meta、`chardet` 与 UTF-8 兜底。
- 解析：`beautifulsoup4`，使用标准库 `html.parser`，不引入原生编译依赖。
- 文本：字符串方法、预编译正则、内置与自定义停用词、`jieba` 分词、`collections.Counter`。
- 数据与图表：`pandas`、`streamlit-echarts`、Seaborn/Matplotlib、`pyecharts`。
- 测试：`pytest`，默认测试不访问真实网络。
- 部署：GitHub 公开仓库 + Streamlit Community Cloud。

不采用多页同域爬取或固定站点专用解析器，避免云端超时、反爬失败面扩大以及“任意公开网页”目标被削弱。

## 4. 系统架构与模块划分

```text
Streamlit 界面层（app.py + webinsight/ui/）
        │ 输入控件、状态展示、调用分析、渲染图表与下载
        ▼
分析编排层（pipeline.py）── analyze_url() / analyze_html()
        │ 串联流程、收集警告、统一错误边界
        ├──► url_safety.py    URL 合法性与 SSRF 校验
        ├──► fetcher.py       requests 抓取、逐跳重定向、大小限制、编码识别
        ├──► parser.py        BeautifulSoup 解析正文/段落/链接/图片
        ├──► cleaner.py       清洗、正则、停用词、jieba 分词、Counter
        ├──► metrics.py       段落指标、域名统计、清洗漏斗、摘要指标
        ├──► charts/          纯函数图表构造：ECharts 配置、Seaborn 图、Pyecharts 图
        └──► storage.py       CSV / JSON / TXT / HTML 序列化与落盘
```

模块约束：

- `webinsight/` 下的业务模块不得导入 `streamlit`，可独立测试和命令行复用。
- `charts/` 只接收数据与选项，返回 ECharts option、Matplotlib Figure 或 Pyecharts 对象，不做 IO。
- `pipeline.py` 是唯一编排入口；在线 URL 与离线样例共用“解析 → 清洗 → 指标 → 结果”后半段。
- `webinsight/` 直接位于仓库根目录，`app.py` 可直接导入，不依赖 `pip install -e .`。
- 所有用户可见错误统一为 `WebLensError`（`message` + `suggestion`），底层异常写日志。

### 4.1 目录结构

```text
实训/
├── app.py
├── requirements.txt
├── packages.txt
├── pytest.ini
├── README.md
├── .gitignore
├── .streamlit/config.toml
├── webinsight/
│   ├── __init__.py
│   ├── models.py
│   ├── errors.py
│   ├── url_safety.py
│   ├── fetcher.py
│   ├── parser.py
│   ├── cleaner.py
│   ├── metrics.py
│   ├── pipeline.py
│   ├── storage.py
│   ├── cli.py
│   ├── charts/
│   │   ├── __init__.py
│   │   ├── echarts_options.py
│   │   ├── seaborn_charts.py
│   │   └── pyecharts_charts.py
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── layout.py
│   │   ├── overview.py
│   │   ├── words.py
│   │   ├── structure.py
│   │   ├── links_images.py
│   │   ├── dynamic.py
│   │   ├── exports.py
│   │   └── styles.py
│   └── assets/vendor/       固定版本 ECharts 与 echarts-wordcloud 脚本及许可证
├── data/
│   ├── stopwords_zh.txt
│   ├── samples/            离线样例 HTML 与 sources.md
│   └── runs/               本地运行产物（内容忽略，仅保留 .gitkeep）
├── tests/
│   ├── fixtures/
│   ├── test_url_safety.py
│   ├── test_fetcher.py
│   ├── test_parser.py
│   ├── test_cleaner.py
│   ├── test_metrics.py
│   ├── test_charts.py
│   └── test_pipeline.py
├── scripts/
│   └── export_demo.py
└── docs/
    ├── superpowers/specs/2026-12-24-weblens-web-analyzer-design.md
    ├── 课程设计报告.docx
    ├── 终期答辩.pptx
    └── 答辩讲稿.md
```

## 5. 数据模型与核心流程

### 5.1 数据模型（`models.py`）

- `AnalysisOptions`：`top_n`（10–30，默认 15）、`min_word_len`（1–3，默认 2）、`remove_stopwords`（默认开启）、`custom_stopwords`（集合）、`theme`（Pyecharts 主题名，默认 `LIGHT`，用于命令行与首屏动态图，界面下拉切换只更新展示状态）。
- `FetchResult`：`final_url`、`status_code`、`headers`（只保留需要的字段）、`raw_bytes`、`encoding`、`encoding_source`、`elapsed_ms`。
- `Paragraph`：`index`、`kind`（`heading`/`paragraph`/`list`/`quote`）、`text`、`char_count`、`sentence_count`、`avg_sentence_len`、`effective_word_count`、`link_count`、`length_bucket`。
- `PageDocument`：`title`、`description`、`lang`、`main_text`、`paragraphs`、`links`、`images`、`headings`。
- `AnalysisResult`：`source_mode`（`url`/`sample`）、`source_name`、`options: AnalysisOptions`、`fetch: FetchResult | None`、`document`、`raw_bytes`、`clean_text`、`encoding`、`encoding_source`、`stats`、`word_freq`（DataFrame）、`waterfall`（阶段列表）、`paragraphs`（DataFrame）、`domains`（DataFrame）、`links`（DataFrame）、`images`（DataFrame）、`timeline_words`（三段高频词）、`warnings`、`analyzed_at`、`elapsed_ms`。
- `CleanTextResult`：`clean_text`（分词就绪文本）、`tokens_before`、`tokens_valid`（最终有效词列表）、`word_freq`、`waterfall`。

### 5.2 在线分析流程

`analyze_url(url, options)`：

1. `url_safety.validate_url(url)` 做静态校验。
2. `fetcher.fetch_html(url)` 安全抓取、处理编码，返回 `FetchResult`。
3. `fetcher.decode_html(raw_bytes, headers)` 得出文本与编码来源。
4. `parser.parse_html(html_text, final_url)` 返回 `PageDocument`。
5. `cleaner.clean_text(document.main_text, options)` 返回 `CleanTextResult`。
6. `metrics.build_metrics(document, clean_result, final_url)` 生成指标、DataFrame、漏斗、三段词频。
7. 组装 `AnalysisResult`；无正文时抛出带建议的 `AnalysisError`，有正文但部分结构缺失时记录 `warnings`。

`analyze_html(raw_bytes, source_name, base_url, options)` 用于离线样例和测试：跳过 URL 校验与抓取，直接走第 3–7 步。

### 5.3 URL 安全校验与抓取

**URL 校验规则**

- 仅允许 `http`、`https`；长度不超过 2048 字符；禁止 URL 中携带用户名和密码。
- 端口只允许缺省、80、443；拒绝 IP 字面量之外的非法主机名；域名做 IDNA 规范化。
- 使用 `socket.getaddrinfo(host, port, type=SOCK_STREAM)` 解析全部 IPv4/IPv6 地址；任一地址属于回环、私网、链路本地、组播、保留、未指定或 IPv4 映射的受限地址，则拒绝整个请求。
- 重定向由抓取器手动处理，最多 3 跳；每跳用 `urljoin` 解析后重新执行完整校验；检测重定向循环。
- 每次请求只解析、只校验目标主机；设计边界为不承诺消除高级 DNS rebinding，报告中如实说明。

**抓取规则**

- 仅 GET；请求头固定为带项目标识的 `User-Agent`、`Accept-Language: zh-CN,zh;q=0.9,en;q=0.5`、`Accept: text/html,application/xhtml+xml`。
- 连接超时 5 秒、读取超时 15 秒；对连接错误和 5xx 最多重试 1 次，4xx 不重试；每次重试都重新执行 URL 校验与重定向校验。
- 响应类型必须为 `text/html` 或 `application/xhtml+xml`；否则报不支持类型错误。
- 以流式方式读取，累计解码后字节数超过 3 MiB 立即中止并报错；不读取无限响应。
- 状态码 200 继续；401/403/429/404/其他 4xx/5xx 转换为对应的用户提示。

**编码识别顺序**

1. HTTP `Content-Type` 中的 `charset`（需能通过 `codecs.lookup`）。
2. BOM（UTF-8/UTF-16/UTF-32）。
3. 前 4 KiB 的 HTML `<meta charset>` / `http-equiv="Content-Type"` 声明。
4. `chardet.detect` 检测前 64 KiB，置信度大于等于 0.5 时采用。
5. 依次尝试 UTF-8、GB18030；最终使用 UTF-8 `errors="replace"` 兜底。
- 声明为 `gb2312`/`gbk` 时使用 `gb18030` 解码；记录最终编码与来源，供界面显示。

### 5.4 HTML 解析规则（`parser.py`）

- 先读取 `<title>`、`meta[name=description]`、`meta[property=og:description]`、`html[lang]` 与第一个 `<h1>`，再复制文档用于正文处理。
- 移除 `script`、`style`、`noscript`、`template`、`svg`、`iframe`、`nav`、`header`、`footer`、`aside`、`form`、`button`。
- 正文根节点选择：优先 `article`、`main`、`[role=main]`；否则在 `div`/`section` 中按其后代块级元素（`p`、`h1`–`h4`、`li`、`blockquote`，已排除此前移除的节点）非空白文本总量评分，选最高分节点；再退化为 `body`。
- 从正文根按文档顺序提取块级元素：`h1`–`h4`（heading）、`p`（paragraph）、`li`（list）、`blockquote`（quote）。块文本压缩空白后长度不足 10 个字符的丢弃；相邻重复文本去重。没有块时用正文根整体文本作为单个段落。
- 标题优先级：`<title>` → 第一个 `<h1>` → URL 主机名。
- 链接：从原始文档（未移除导航前）提取全部 `a[href]`，转为绝对地址，仅保留 `http/https`，剔除纯 `#` 片段链接，按 URL 去重；保留 `anchor_text`、`url`、`domain`、`is_internal`（与页面主机相同或为其子域）。
- 图片：从原始文档提取全部 `img`，优先 `src`，无 `src` 时尝试 `data-src`，转为绝对地址，仅保留 `http/https`，按 URL 去重；保留 `src`、`alt`、`domain`。不下载图片。
- 正文为空，或清理后不含任何字母、数字或汉字时抛出 `EmptyContentError`，提示页面可能依赖 JavaScript 渲染或不是文章型页面。若清理后有文本但经过停用词与长度过滤后有效词为 0，则正常返回结果并记录警告；词频百分比按 0 处理，避免除零。

### 5.5 文本清洗、分词与漏斗（`cleaner.py`）

- 预编译正则：HTML 实体反转义（`html.unescape`）；连续空白压缩；URL 与邮箱剔除；Unicode 标点与符号替换为空格；英文转小写。纯数字不在字符清洗阶段删除，而是在词元过滤阶段与过短词一起剔除，使清洗漏斗能如实展示这一减少量。
- `clean_text` 定义：对正文完成上述清理后的分词就绪文本，用于 `jieba.lcut`、界面预览与 `clean_text.txt` 导出；`Paragraph.text` 保留含标点的规范化原文，用于句长、标点与段落指标计算。
- 分词文本：在 `clean_text` 上 `jieba.lcut`；去除纯空白词元。
- 过滤顺序固定为：内置停用词 → 自定义停用词（按空白、逗号、换行切分）→ 最小词长与纯数字过滤。`remove_stopwords=False` 时内置停用词阶段减少量为 0。
- 最终词频由 `Counter` 统计，按“次数降序、词语字典序”排序；百分比为次数除以最终有效词总数。
- 清洗漏斗阶段（单位：词元数）：
  1. 原始词元（jieba 输出）
  2. 去内置停用词（减少量）
  3. 去自定义停用词（减少量）
  4. 过短词与纯数字过滤（减少量）
  5. 最终有效词（剩余量）
- 内置停用词表为项目自建常见中英文停用词文件 `data/stopwords_zh.txt`，每行一个词，忽略空行和 `#` 注释。

### 5.6 指标计算（`metrics.py`）

- 页面摘要：正文字符数（去空白）、段落数、句子总数、有效词数、唯一词数、链接数、图片数、预计阅读时间（`ceil(正文字符数 / 400)` 分钟，最少 1 分钟）。
- 段落指标：`char_count` 为非空白字符数；`sentence_count` 为 `[。！？!?]+` 及句末英文句点的匹配数且最少为 1；`avg_sentence_len = char_count / sentence_count`；`punctuation_count` 为 Unicode 标点数量；`effective_word_count` 用同一清洗与过滤规则单独统计；`link_count` 为该块内 `a` 数量。
- 长度分组：短段 `< 80` 字符，中段 `80–200` 字符（含 200），长段 `> 200` 字符。
- 域名统计：按链接 `domain` 计数，取次数最多的 6 个域名，其余合并为“其他”；无链接时返回空表。
- 三段词频：按段落列表均分为开篇、中段、结尾三组（每组至少 1 段；段落不足 3 段时退回对全文做单组），各取 Top 10 高频词，供 Pyecharts 时间轴使用。
- 页面段落超过 60 段时，为 Seaborn 成对关系图按等间隔均匀抽样 60 段；回归图使用同一抽样后的数据集。

## 6. 页面交互与信息架构

### 6.1 布局

- `app.py` 调 `st.set_page_config(page_title="WebLens", layout="wide")`，加载样式并渲染侧边栏与主区域。
- 侧边栏：
  - 模式选择：“在线网址 / 内置离线样例”。
  - 在线模式：URL 文本输入（预填示例网址）、分析参数（Top N 滑块 10–30、最小词长滑块 1–3、过滤停用词开关、自定义停用词文本框）。
  - 离线模式：样例下拉框（中文文章样例、GBK 编码样例等）。
  - 主按钮“开始分析”；运行中显示 `st.spinner` 进度提示（Streamlit 单次运行期间按钮不可再次触发）。
  - 结果存在时在侧边栏提示前往“动态图表”标签页生成并下载独立 Pyecharts HTML。
- 主区域：
  - 未分析：介绍卡片、功能说明、示例地址提示。
  - 分析中：`st.spinner` 与阶段说明。
  - 失败：错误提示卡片 + 原因 + 建议；在线模式额外显示“改用离线样例”按钮。
  - 成功：顶部结果摘要条（标题、来源、耗时、模式、警告数量）与 6 个标签页。

### 6.2 六个标签页

1. **页面总览**：自定义 HTML KPI 指标卡（等宽数字、响应式网格）；页面标题、域名、HTTP 状态、编码及来源；清洗漏斗瀑布图；高频词 Top 10 横向柱状图；警告提示。
2. **词频分析**：高频词 Top N 横向柱状图；词云；词频明细 `st.dataframe`；清洗后文本纯文本预览；词频 CSV 下载。
3. **篇章结构**：段落长度趋势 ECharts 折线图；累计字符数 `st.line_chart`；段落长度直方图 + 核密度；回归图；成对关系图；段落指标表与 CSV 下载。
4. **链接与图片**：链接域名占比饼图（Top 6 + 其他）；链接表；图片表；各自 CSV 下载；无数据时显示空状态说明。
5. **动态图表**：Pyecharts 开篇/中段/结尾高频词时间轴；主题下拉切换（`LIGHT`、`DARK`、`MACARONS`、`CHALK`）；说明文字；生成并下载独立 HTML。
6. **数据与导出**：清洗后正文、分析摘要；下载完整 JSON、词频/段落/链接/图片 CSV、清洗文本 TXT、原始 HTML、Pyecharts HTML。

### 6.3 状态管理

- `st.session_state` 保存当前 `AnalysisResult`、当前错误、当前模式与输入 URL；参数修改不会自动触发抓取，只有点击“开始分析”才执行。
- 结果随附本次使用的 `AnalysisOptions`；切换 Tab、调整后续主题下拉不重新抓取。
- 离线样例切换与重新分析复用同一会话状态；下载内容在内存生成，不依赖持久磁盘。
- 视觉方向在实现阶段由 `frontend-design` skill 辅助确定：采用克制的编辑型数据实验室风格，统一配色、层级、留白、卡片与图表容器；保证桌面与窄屏可用、文本对比度达标，不引入必须联网加载的外部字体。

## 7. 可视化设计

所有 ECharts 图表通过 `streamlit_echarts.st_echarts` 渲染，显式配置 `tooltip`、`grid`、坐标轴标签与统一色板；空数据或样本不足时由 UI 显示说明而不是绘制空图。

| 位置 | 图表 | 实现 | 数据与配置要点 |
|---|---|---|---|
| 页面总览 | 文本清洗漏斗（瀑布图） | `streamlit-echarts` | 透明占位柱 + 可见变化柱；tooltip 显示阶段、减少量、剩余量 |
| 页面总览 | 高频词 Top 10 横向柱状图 | `streamlit-echarts` | 词为纵轴、次数为横轴；tooltip 显示次数与占比 |
| 词频分析 | 高频词 Top N 横向柱状图 | `streamlit-echarts` | N 随选项变化；`dataZoom` 在 N > 20 时可滚动 |
| 词频分析 | 词云 | ECharts + `echarts-wordcloud`（仓库内固定版本内联） | 独立 HTML 组件内联固定版本 ECharts 5.5.1 与 echarts-wordcloud 2.1.0（附许可证），不依赖运行时 CDN；`toolbox.saveAsImage` 导出图片；页面保留词频表格作为无脚本兜底 |
| 篇章结构 | 段落长度趋势折线图 | `streamlit-echarts` | 两条序列：字符数、有效词数；共享 axis tooltip |
| 篇章结构 | 累计正文字符数动态线图 | `st.line_chart` | 段落序号为 x，累计字符数为 y |
| 篇章结构 | 段落长度分布直方图 + 核密度 | Seaborn `histplot(kde=True)` | 用 `histplot` 替代已移除的 `distplot`，报告说明 |
| 篇章结构 | 字符数与有效词数回归图 | Seaborn `regplot` | 散点 + 回归线；标注 Pearson 相关系数；有效段落少于 3 或任一变量无变化时跳过并提示 |
| 篇章结构 | 段落指标成对关系图 | Seaborn `pairplot` | 变量：字符数、句子数、平均句长、有效词数；`hue` 为短/中/长段、`diag_kind="hist"`；均匀抽样最多 60 段；不足 3 段或只有一个长度分组时跳过或去掉 `hue` 并提示 |
| 链接与图片 | 链接域名占比饼图 | `streamlit-echarts` | Top 6 + 其他；tooltip 显示数量与百分比；无链接时不渲染 |
| 动态图表 | 三段高频词时间轴 | Pyecharts `Timeline` + `Bar`（内联 ECharts 资源） | `add_schema(play_interval=1500)`；每段 Top 10；主题可切换；`toolbox.saveAsImage`；通过 `dump_options()` 内联渲染，并调用 `render()` 生成独立 HTML |
| 多个位置 | 指标卡与数据表 | Streamlit + 自定义 HTML | 自定义 HTML KPI 卡片、`st.dataframe`；表格隐藏索引、支持列排序 |

中文与前端资源：

- 新增 `packages.txt`，内容为 `fonts-noto-cjk`，供 Streamlit Cloud 安装中文字体。
- `charts/seaborn_charts.py` 启动时按顺序选择可用字体：`Microsoft YaHei`、`SimHei`、`Noto Sans CJK SC`、`WenQuanYi Zen Hei`，并设置 `axes.unicode_minus=False`；找不到中文字体时图表坐标轴使用英文标签并在界面提示，避免出现方块字。
- 浏览器端 ECharts/Pyecharts 使用访问者系统字体显示中文，无需打包字体文件。
- 词云与 Pyecharts 动态图需要的前端脚本放入 `webinsight/assets/vendor/`（`echarts.min.js` 5.5.1、`echarts-wordcloud.min.js` 2.1.0 及各自许可证），由 `components.html` 内联到生成的页面；这样即使访问者无法访问公共 CDN 也能渲染。`pyecharts` 的 `render()` 产物在导出时同样把远程 ECharts 脚本替换为内联资源，生成可离线打开的独立 HTML。

## 8. 安全与隐私

- 所有 SSRF 防护在服务端抓取前执行；离线样例不经过网络。
- 抓取到的标题、正文、链接文本、alt 一律经 `html.escape` 后再放入任何自定义 HTML；正文用 `st.text` / `st.code` 展示；禁止对抓取内容使用 `unsafe_allow_html=True`。
- 不执行网页 JavaScript，不把抓取内容写入日志；日志只记录错误类型、主机名、耗时与状态码，不记录查询参数和完整 URL。
- 导出文件名由主机名经正则替换非字母数字字符生成，不直接使用用户输入作为路径。
- 本地运行目录限制在 `data/runs/` 下；应用会话不写持久文件（Pyecharts 独立 HTML 可写入受限临时目录并在下载后清理）。
- 仓库不提交虚拟环境、缓存、日志、运行产物或任何凭据。

## 9. 错误处理

`errors.py` 定义基类 `WebLensError(message, suggestion)` 及子类：`InvalidURLError`、`BlockedURLError`、`FetchError`、`UnsupportedContentError`、`ContentTooLargeError`、`EmptyContentError`。

| 情况 | 用户提示方向 |
|---|---|
| URL 为空、格式错误、超长、含账号密码 | 输入完整公开 `http(s)` 网址，不要包含用户名密码 |
| 非 `http/https`、非 80/443 端口 | 仅支持公开网页的 80/443 端口 |
| 内网、本机、链路本地、保留地址 | 出于安全限制不能访问内网或本机地址 |
| DNS 解析失败 | 域名无法解析，请检查网址 |
| 连接失败或超时 | 目标网站响应超时或连接失败，稍后重试或使用离线样例 |
| 401/403/429 | 目标站点需要登录或拒绝自动访问，建议更换公开网页或使用离线样例 |
| 404/其他 4xx/5xx | 显示“目标页面不存在/服务异常（状态码）” |
| 非 HTML | 仅支持 HTML 网页，不支持 PDF、图片、JSON 或 API |
| 超过 3 MiB | 页面内容超过大小限制，无法分析 |
| 无正文 | 未提取到可用正文，页面可能依赖 JavaScript 渲染或不是文章型页面 |

部分缺失（无链接、无图片、段落过少、无自定义停用词、无中文分词结果等）不视为失败：界面展示对应空状态说明，其余结果照常显示。

## 10. 存储与导出

**本地 CLI**

- 入口：`python -m webinsight.cli <url>`；支持 `--sample <名称>`、`--top-n`、`--min-word-len`、`--no-stopwords`、`--out`、`--theme`。
- 产物目录：`data/runs/<YYYYMMDD-HHMMSS>_<sanitized-host>/`，包含：
  - `raw.html`：原始响应字节（二进制）
  - `clean_text.txt`：清洗后正文
  - `analysis.json`：来源、选项、摘要、指标、警告、编码信息
  - `words.csv`、`paragraphs.csv`、`links.csv`、`images.csv`
  - `pyecharts_timeline.html`：`Timeline.render()` 生成的独立页面
- CLI 退出码：成功 0；`WebLensError` 输出中文提示与建议并返回 1。

**Streamlit 下载**

- 导出数据在内存中由 `storage.py` 生成，文件名格式为 `weblens_<host>_<kind>.<ext>`；JSON 保留完整结构化结果但不含原始 HTML 正文。
- 原始 HTML 以 `raw.html` 单独下载；Pyecharts HTML 在点击生成后调用 `Timeline.render()` 写入临时目录，读取后把远程 ECharts 脚本替换为仓库内联版本，再提供可离线打开的下载文件并清理临时目录。
- CSV 统一使用 UTF-8 with BOM（`utf-8-sig`），保证 Excel 中文正常显示。

## 11. 测试策略

- 单元测试使用 pytest 与 `tests/fixtures/` 固定样本：
  - URL 校验：协议、端口、凭据、各类私网/回环/链路本地/IPv6、重定向复验；通过注入假解析器避免联网。
  - 抓取器：通过假 HTTP 会话与响应测试编码优先级、GBK/UTF-8 解码、非 HTML、超限中止、状态码与重定向校验。
  - 解析器：正文根选择、脚本/导航移除、相对链接与图片、去重、标题回退、空正文错误。
  - 清洗与分词：正则、标点、数字、停用词、自定义停用词、最小词长、漏斗守恒（原始 = 最终 + 各阶段减少量）。
  - 指标与图表：段落指标、长度分组、域名 Top 6 + 其他、三段词频、成对图抽样上限、图表 option 含 tooltip、空数据不抛异常；词云与时间轴 HTML 内联本地脚本且不含远程 ECharts 脚本引用，独立 HTML 导出可离线打开。
  - 管线集成：UTF-8 与 GBK 离线夹具端到端产生 `AnalysisResult` 与全部导出文件；线上失败映射为用户提示。
- 真实网络测试用 `@pytest.mark.live` 标记，默认跳过；本地验证时手动运行一次。
- 界面验证：本地以 `streamlit run app.py` 启动后，用浏览器实际完成初始页面、离线样例分析、一个公开 URL 分析、图表显示、导出与错误提示检查；云端部署后再做同样验收并截图。
- 依赖与静态检查：在全新虚拟环境安装 `requirements.txt`，运行 `python -m compileall webinsight app.py` 与 `pytest -q`，全部通过。

## 12. 部署与运维

1. `git init -b main`，先提交设计文档；实现阶段按功能拆分提交，保持清晰历史。
2. 在已登录的 Chrome 中创建公开 GitHub 仓库 `weblens-web-analyzer`；若名称被占用则加数字后缀。通过浏览器自动化或已授权的 Git 凭据推送 `main`。遇到验证码、二次验证或账号确认时暂停并请用户本人完成。
3. 在已登录的 Streamlit Community Cloud 选择 “New app” → 连接仓库 → 分支 `main` → 入口 `app.py`；如平台要求选择 Python 版本，选择 3.12 或 3.13 中平台提供且与本地验证一致的版本；确认 `requirements.txt` 与 `packages.txt` 被识别。
4. 查看构建日志，等待应用进入运行状态；若构建失败，根据日志调整兼容版本并重新推送。
5. 云端验收：首页加载正常、离线样例完整出图、至少一个公开 URL 抓取成功（若云端 IP 被目标站点拒绝，更换可访问的公开测试页并保留截图）、所有下载可用、移动端窄屏布局可用。
6. 把云端公开链接、截图、依赖版本、日志排错与迭代记录补充进 README 和报告；不注册自定义域名。
7. 持续迭代：每次修改后本地测试 → 提交推送 → 等待云端自动重新部署 → 复查公开链接。

部署注意事项：

- `requirements.txt` 固定兼容的主版本范围，避免 Streamlit Cloud 安装到不兼容的破坏性版本；本地以 Python 3.13.9 验证。
- 云端禁止访问内网与目标站反爬导致的失败都按错误处理；离线样例保证演示不依赖外网目标站点。
- 浏览器自动化使用 `browser-use` skill 的本机配置；不读取、不导出浏览器 Cookie 或密码。

## 13. 课程设计报告与答辩交付

**课程设计报告 `docs/课程设计报告.docx`** 严格采用文档的五章结构：

1. 绪论：研究背景与意义、国内外研究现状。
2. 关键技术介绍：Python 语言优势；requests、BeautifulSoup、Streamlit、ECharts 原理；数据可视化方法。
3. 系统详细设计：网络爬虫模块、数据清洗与处理、数据可视化设计与实现、Web 应用开发与部署；附架构图、模块图、数据流图与核心数据结构。
4. 系统测试与结果：模块测试用例表、系统集成测试、真实运行结果截图与云端部署结果。
5. 总结与展望：项目小结、功能扩展建议、应用前景展望。

报告封面使用 `[姓名]`、`[学号]`、`[班级]`、`[指导教师]`、`[日期]` 占位符；正文使用实际实现、测试输出、截图和公开链接，不使用虚构结果。

**答辩材料**

- `docs/终期答辩.pptx`：项目背景与意义、功能模块、技术路线与架构图、核心代码解析、测试与上线演示、总结与展望，按 8–10 分钟设计。
- `docs/答辩讲稿.md`：与幻灯片逐页对应，标注时间分配，总时长控制在 8–10 分钟，并准备常见问题回答要点。
- 报告中嵌入真实架构图、页面截图、测试表；答辩演示使用云端公开链接与离线样例双保险。

## 14. 验收标准

1. `python -m compileall webinsight app.py` 无错误，`pytest -q` 全部通过。
2. `streamlit run app.py` 本地可打开，离线样例与至少一个公开 URL 可完整分析，6 个标签页内容正确，所有下载可用。
3. 非法 URL、内网地址、非 HTML、超限响应、无正文页面均给出清晰中文提示，不暴露堆栈。
4. 课程文档知识点逐项可演示：requests 请求头、BeautifulSoup 提取、chardet 编码、文本/二进制/CSV/JSON 存储、字符串清洗、正则、停用词、jieba + Counter、ECharts 柱/线/饼/瀑布/词云与 tooltip、Seaborn 直方图/回归/成对图、`st.line_chart` / `st.dataframe` / 小部件、Pyecharts 时间轴/主题/`render()`。
5. GitHub 公开仓库可访问，Streamlit Cloud 公开链接可打开并完成验收。
6. `docs/` 下 Word 报告、PPT、讲稿齐全，内容与实际实现、测试输出、截图和链接一致。

## 15. 风险与应对

| 风险 | 应对 |
|---|---|
| 云端 IP 被部分网站拦截或目标站点改版 | 提供离线样例兜底；界面给出清晰提示；验收时准备多个公开测试页 |
| 云端缺少中文字体导致 Matplotlib 方块字 | `packages.txt` 安装 Noto CJK，代码按平台回退字体；无字体时英文轴标签并提示 |
| Seaborn 成对图在段落很多时渲染慢 | 均匀抽样最多 60 段；段落不足时跳过并提示 |
| Streamlit 重跑导致结果丢失或重复抓取 | 结果、错误、输入参数保存在 `st.session_state`，仅按钮触发分析 |
| Pyecharts/ECharts 词云扩展依赖前端脚本 | 固定版本脚本随仓库内联，不依赖运行时 CDN；云端验收实际渲染与独立 HTML 打开效果 |
| 云端依赖版本不兼容 | 本地固定兼容版本并在全新虚拟环境验证；构建失败时按日志调整并重新部署 |
| 浏览器自动化遇到验证码或登录确认 | 暂停并请用户本人在已打开的 Chrome 中完成，再继续 |
| 网页分析结果被误解为全站结论 | README、界面与报告明确声明仅分析当前公开页面且不执行 JavaScript |

## 16. 后续扩展方向（不在本期实现）

- 同域多页抓取与站点级汇总分析。
- 接入无头浏览器以支持 JavaScript 渲染页面。
- 用户账号与 SQLite 历史记录、报告订阅。
- 关键词趋势对比与多页面横向比较。
- 自定义域名与访问统计。
