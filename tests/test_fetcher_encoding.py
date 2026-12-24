import codecs

from webinsight.fetcher import decode_html, detect_encoding


def test_header_charset_takes_priority_and_gbk_maps_to_gb18030():
    text = "中文编码测试页面内容"
    raw = text.encode("gbk")
    encoding, source = detect_encoding(raw, {"Content-Type": "text/html; charset=gbk"})
    assert encoding == "gb18030"
    assert source == "响应头"
    decoded, enc, src = decode_html(raw, {"Content-Type": "text/html; charset=gbk"})
    assert decoded == text
    assert enc == "gb18030"
    assert src == "响应头"


def test_bom_is_detected():
    raw = codecs.BOM_UTF8 + "带 BOM 的页面".encode("utf-8")
    encoding, source = detect_encoding(raw, {})
    assert encoding == "utf-8-sig"
    assert source == "BOM"
    decoded, _, _ = decode_html(raw, {})
    assert decoded == "带 BOM 的页面"


def test_meta_charset_is_used_when_header_missing():
    text = "这是通过 meta 声明的 GBK 编码内容，用于验证自动识别。"
    html = f'<html><head><meta charset="gb2312"></head><body>{text}</body></html>'.encode("gbk")
    decoded, enc, src = decode_html(html, {})
    assert decoded == html.decode("gb18030")
    assert enc == "gb18030"
    assert src == "HTML meta"


def test_chardet_is_used_when_no_declaration():
    text = "这是一段没有声明编码的中文文本，用来让 chardet 识别出正确的字符集。" * 4
    raw = text.encode("utf-8")
    decoded, enc, src = decode_html(raw, {"Content-Type": "text/html"})
    assert decoded == text
    assert enc == "utf-8"
    assert src == "chardet"


def test_invalid_declared_charset_falls_back_to_utf8():
    raw = "回退到 UTF-8 解码".encode("utf-8")
    decoded, enc, src = decode_html(raw, {"Content-Type": "text/html; charset=not-a-real-charset"})
    assert decoded == "回退到 UTF-8 解码"
    assert enc == "utf-8"
    assert src in {"chardet", "兜底"}
