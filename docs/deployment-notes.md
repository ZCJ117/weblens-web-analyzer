# WebLens 部署记录

## 交付链接

- 公开仓库：https://github.com/ZCJ117/weblens-web-analyzer
- 公开应用：https://weblens-web-analyzer.streamlit.app
- 部署日期（UTC）：2026-12-24T04:21Z
- 部署提交：38bdea1f715abd232230997d5fb34920bcdf1316

## Streamlit Cloud 配置

- Repository：ZCJ117/weblens-web-analyzer
- Branch：main
- Main file path：app.py
- Python / 系统依赖：requirements.txt、packages.txt（fonts-noto-cjk）；云端实际运行环境为 Python 3.14.11，streamlit 1.69.0、streamlit-echarts 0.4.0、pyecharts 2.1.0、pandas 2.3.3、seaborn 0.13.2、requests 2.34.2、beautifulsoup4 4.15.0、chardet 5.2.0、jieba 0.42.1、pillow 13.0.0
- Secrets：未使用（应用不依赖任何密钥或账号配置）

## 部署过程与问题

- 初次部署结果：成功。2026-12-24T04:20:46Z 在 Streamlit Community Cloud 的 “Create app” 表单中提交（Repository `ZCJ117/weblens-web-analyzer`、Branch `main`、Main file path `app.py`、自定义子域名 `weblens-web-analyzer`），`POST /api/v1/deploy` 返回 200，页面跳转到 `https://weblens-web-analyzer.streamlit.app/` 并显示 “Your app is in the oven”；约 04:21Z 构建完成，应用可访问，全程未修改应用代码或依赖。
- 问题与修复：
  1. 部署表单提交前的网络异常（与仓库和应用无关）。在 04:0xZ–04:1xZ 的若干次尝试中，表单校验请求挂起约 50 秒，页面提示 “Received no response from server Code: 1ST”。用原始套接字大包探测与 `ping -f -l` 排查后确认：本机到 Streamlit 服务端的路径会间歇性把 PMTU 压到约 1400–1450 字节，此时大小约 1450 字节及以上的 IP 包被静默丢弃（同一时刻 1400 字节 ping 正常、1450/1472 字节无响应；HTTP 原始请求 1386 字节成功、1396 字节失败）。因此没有可提交的代码修复；处理方式是在网络自愈的时间窗内重新提交部署，一次成功。
  2. 云端验收时的浏览器会话中断（与仓库和应用无关）。验收过程中浏览器与 Streamlit 的 WebSocket 连接偶发在同类的网络抖动中中断，页面显示 CONNECTING 且控件被禁用。处理方式：在探测到的网络正常时间窗内重新加载应用并重跑对应验收步骤；浏览器访问经本机临时 TLS 转发完成（仅用于绕开 Chrome 大体积 ClientHello 的丢包，只存在于本机 `.local/`，未提交进仓库）。
- 本地验证：命令行健康检查见 `docs/evidence/cloud-health.txt`；云端浏览器验收截图见 `docs/screenshots/cloud_*.png`；本机端到端验收与单元测试见 `docs/evidence/` 与 `README.md`。

## 云端验收清单

- [x] 落地页匿名可访问（无登录、无 Cookie 的全新浏览器配置首次打开约 12 秒，见 `docs/screenshots/cloud_landing.png`）
- [x] 离线样例 6 个标签页与全部图表正常（页面总览、词频分析、篇章结构、链接与图片、动态图表、数据与导出；瀑布图、Top 10、词云、Seaborn 直方图/回归图/成对关系图、域名环形图、Pyecharts Timeline 均渲染，见 `cloud_overview*.png`、`cloud_words*.png`、`cloud_structure*.png`、`cloud_links*.png`、`cloud_dynamic*.png`、`cloud_exports*.png`）
- [x] 在线公开 URL 分析成功：`https://docs.python.org/zh-cn/3/tutorial/introduction.html`（云端抓取得到 “3. Python 速览 — Python 3.15.3 文档”，模式 在线 URL、编码 utf-8（HTML meta）、HTTP 200、耗时 309 ms、警告 0 条，正文字符 3,112、有效词 873、段落 66、链接 28、图片 1，见 `docs/screenshots/cloud_live_overview.png`）
- [x] 主题切换、时间轴 HTML、CSV/JSON/TXT 下载正常（LIGHT/DARK/MACARONS 三套主题切换后图表重绘；独立 HTML 1,065,742 字节、无外部脚本引用，离线双击打开可切换开篇/中段/结尾；JSON、TXT、CSV 下载内容非空且中文正常，CSV 带 UTF-8 BOM）
- [x] 非法 URL / 内网地址被友好拦截并支持离线回退（输入 `http://127.0.0.1/` 提示 “出于安全考虑，不能访问内网或本机地址”，点击 “改用离线样例继续演示” 后恢复离线样例分析，见 `docs/screenshots/cloud_error_card.png`）
- [x] 移动端窄视口无横向溢出（390×844：文档 scrollWidth = clientWidth = 390，见 `docs/screenshots/cloud_mobile_overview.png`）
- 命令行健康检查：`checked_at_utc=2026-12-24T05:15:37Z`，`https://weblens-web-analyzer.streamlit.app/~/+/_stcore/health` 返回 `ok`；匿名访问应用根地址返回 303（Streamlit Cloud 外壳页跳转到应用 iframe，`curl -L` 会进入外壳页的登录跳转循环），源码仓库匿名访问返回 200；详见 `docs/evidence/cloud-health.txt`
