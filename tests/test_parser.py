import pytest

from webinsight.errors import EmptyContentError
from webinsight.parser import parse_html

ARTICLE_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <title> 测试文章标题 </title>
  <meta name="description" content="用于测试的页面描述">
</head>
<body>
  <nav><a href="/nav">导航链接</a><a href="#top">顶部</a></nav>
  <article>
    <h1>主标题</h1>
    <p>第一段正文内容足够长，用于测试解析效果。<a href="/detail">详情</a></p>
    <p>第一段正文内容足够长，用于测试解析效果。<a href="/detail">详情</a></p>
    <h2>小标题</h2>
    <p>第二段内容包含一个图片说明以及更多文字信息。<a href="https://other.org/x">外部</a></p>
    <ul>
      <li>列表项一，长度超过十个字符</li>
      <li>列表项二，长度也超过十个字符</li>
    </ul>
    <blockquote>引用块中的文字长度也超过十个字符。</blockquote>
    <img src="/pic.jpg" alt="示例图片">
    <img src="/pic.jpg" alt="重复图片">
    <a href="mailto:test@example.com">邮件</a>
    <a href="javascript:void(0)">脚本</a>
  </article>
  <footer>页脚信息不应该出现在正文当中</footer>
  <script>var hidden = "脚本内容";</script>
</body>
</html>
"""


def test_parse_html_extracts_title_content_blocks_links_and_images():
    doc = parse_html(ARTICLE_HTML, "https://example.com/posts/1/")
    assert doc.title == "测试文章标题"
    assert doc.description == "用于测试的页面描述"
    assert doc.lang == "zh-CN"
    assert doc.headings == ["主标题", "小标题"]

    assert "第一段正文内容" in doc.main_text
    assert "导航链接" not in doc.main_text
    assert "页脚信息" not in doc.main_text
    assert "脚本内容" not in doc.main_text

    duplicates = [p for p in doc.paragraphs if "第一段正文内容" in p.text]
    assert len(duplicates) == 1
    kinds = {p.kind for p in doc.paragraphs}
    assert kinds == {"heading", "paragraph", "list", "quote"}
    first_paragraph = next(p for p in doc.paragraphs if p.text.startswith("第一段正文内容"))
    assert first_paragraph.link_count == 1

    urls = [link.url for link in doc.links]
    assert urls == ["https://example.com/nav", "https://example.com/detail", "https://other.org/x"]
    assert doc.links[0].is_internal is True
    assert doc.links[2].is_internal is False
    assert doc.links[1].anchor_text == "详情"

    assert len(doc.images) == 1
    assert doc.images[0].src == "https://example.com/pic.jpg"
    assert doc.images[0].alt == "示例图片"
    assert doc.images[0].domain == "example.com"


def test_parse_html_falls_back_to_single_paragraph_when_no_block_tags():
    html = "<html><body><div>只有一段没有段落标签的正文内容</div></body></html>"
    doc = parse_html(html, "https://example.com/")
    assert len(doc.paragraphs) == 1
    assert doc.paragraphs[0].text == "只有一段没有段落标签的正文内容"
    assert doc.paragraphs[0].kind == "paragraph"


def test_parse_html_falls_back_to_h1_then_hostname_for_title():
    with_h1 = "<html><body><h1>唯一标题</h1><p>这是一段足够长的正文内容。</p></body></html>"
    doc = parse_html(with_h1, "https://example.com/a")
    assert doc.title == "唯一标题"

    no_title = "<html><body><p>这是一段足够长的正文内容。</p></body></html>"
    doc2 = parse_html(no_title, "https://Example.com/a")
    assert doc2.title == "example.com"


def test_parse_html_raises_on_empty_content():
    html = "<html><body><nav>只有导航内容</nav><script>var x = 1;</script></body></html>"
    with pytest.raises(EmptyContentError) as exc_info:
        parse_html(html, "https://example.com/")
    assert "未提取到可用正文" in exc_info.value.message


def test_parse_html_skips_malformed_urls_without_raising():
    html = (
        "<html><body><article>"
        "<h1>标题</h1>"
        "<p>这是一段足够长的正文内容。</p>"
        '<a href="http://[bad">坏链接</a>'
        '<img src="http://[bad" alt="坏图片">'
        '<a href="/good">好链接</a>'
        '<img src="/good.jpg" alt="好图片">'
        "</article></body></html>"
    )
    doc = parse_html(html, "https://example.com/")
    assert doc.title == "标题"
    assert "这是一段足够长的正文内容" in doc.main_text
    assert [link.url for link in doc.links] == ["https://example.com/good"]
    assert [image.src for image in doc.images] == ["https://example.com/good.jpg"]


def test_parse_html_handles_malformed_base_url():
    html = '<html><body><h1>标题</h1><p>这是一段足够长的正文内容。</p><a href="/x">链接</a></body></html>'
    doc = parse_html(html, "http://[bad")
    assert doc.title == "标题"
    assert "这是一段足够长的正文内容" in doc.main_text
    assert doc.links == []

