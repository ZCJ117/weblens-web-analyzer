# WebLens · 网页内容采集与可视化分析平台

WebLens 是一个基于 Streamlit 的单页网页分析应用：输入公开静态网页 URL（或选择内置离线样例），自动完成安全校验、流式抓取、编码识别、BeautifulSoup 正文解析、正则清洗、jieba 分词、词频统计与多维可视化，并支持导出原始 HTML、清洗文本、CSV、JSON 与独立 Pyecharts HTML。

## 在线体验

- 公开应用：https://weblens-web-analyzer.streamlit.app
- 源码仓库：https://github.com/ZCJ117/weblens-web-analyzer

应用部署在 Streamlit Community Cloud，无需登录即可使用；首次打开可能需要等待冷启动。若外部网络暂时不可用，可选择“内置离线样例”完成完整演示。

![WebLens 页面总览](docs/screenshots/cloud_overview.png)

## 功能一览

- 页面总览：正文/词元/段落/链接/图片/阅读时长 KPI，文本清洗漏斗（ECharts 瀑布图），高频词 Top 10。
- 词频分析：水平柱状图、ECharts 词云、词频明细表、清洗文本预览与下载。
- 篇章结构：段落长度双折线图、累计字符数 `st.line_chart`、Seaborn 直方图/回归图/成对关系图、段落指标表。
- 链接与图片：链接域名环形饼图、链接与图片明细表、CSV 导出。
- 动态图表：Pyecharts Timeline 展示开篇/中段/结尾高频词，支持 4 套主题（LIGHT/DARK/MACARONS/CHALK）与独立 HTML 导出。
- 数据与导出：完整分析 JSON、清洗文本、原始 HTML、词频/段落/链接/图片 CSV。
- 命令行：`python -m webinsight.cli <url>` 或 `--sample article_zh`，输出与网页端一致的本地文件。

## 目录结构

```text
app.py                    # Streamlit 入口
webinsight/               # 核心包
  url_safety.py           # URL 语法与 SSRF 防护
  fetcher.py              # 请求、重定向、编码检测与解码
  parser.py               # BeautifulSoup 正文/段落/链接/图片抽取
  cleaner.py              # 文本清洗、停用词、jieba 分词与词频漏斗
  metrics.py              # 指标、段落、域名与时间线切片
  pipeline.py             # URL/样例分析管线
  storage.py              # JSON/CSV/TXT/HTML 序列化与落盘
  cli.py                  # 命令行入口
  charts/                 # ECharts/Seaborn/Pyecharts 与词云构建
  ui/                     # Streamlit 侧边栏、标签页与样式
  assets/vendor/          # 内联的 ECharts 与 echarts-wordcloud 脚本
data/samples/             # 自建 UTF-8 / GBK 离线样例
data/stopwords_zh.txt     # 内置中文停用词表
scripts/                  # 资源获取、图表与幻灯片脚本
tests/                    # pytest 测试
docs/                     # 设计文档、报告、答辩材料与截图
```

## 本地运行

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
.venv\Scripts\python.exe -m streamlit run app.py
```

浏览器打开 `http://localhost:8501`。仓库已提交 `webinsight/assets/vendor/` 静态脚本，无需首次下载；如需重新获取，可运行 `.venv/Scripts/python.exe scripts/fetch_vendor_assets.py`。

## 命令行使用

```bash
.venv\Scripts\python.exe -m webinsight.cli --sample article_zh --out data/runs
.venv\Scripts\python.exe -m webinsight.cli https://docs.python.org/zh-cn/3/tutorial/introduction.html --top-n 15 --theme DARK
```

## 测试

```bash
.venv\Scripts\python.exe -m pytest -v
.venv\Scripts\python.exe -m pytest -m live -v
```

默认测试不访问外网，全部使用自建样例和伪造 session/resolver；`live` 标记的测试会访问真实公开网页，用于验证端到端网络链路。

## 安全边界与已知限制

- 仅允许 http/https、80/443 端口、无凭据 URL；解析全部 DNS 地址并拦截回环、私网、链路本地、组播、保留与未指定地址；重定向逐跳校验，最多 3 跳。
- 仅支持服务端输出的静态 HTML；不执行 JavaScript、不登录、不提交表单，不分析依赖前端渲染、登录墙或付费墙的页面。
- 单页即时分析，不跨页爬取、不持久化用户数据；应用运行在内存中，不保存历史记录。
- 抓取上限 3 MiB，超时 (5s, 15s)，仅对连接错误与 5xx 重试一次；不绕过验证码或反爬机制。

## 文档与答辩材料

- 课程设计报告：`docs/课程设计报告.docx`
- 终期答辩 PPT：`docs/终期答辩.pptx`
- 答辩讲稿与问答准备：`docs/答辩讲稿.md`
- 部署记录：`docs/deployment-notes.md`
- 测试与分析证据：`docs/evidence/`
- 架构图与数据流图：`docs/diagrams/`
