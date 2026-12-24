import re

import pytest

from webinsight.cli import main

REMOTE_SCRIPT_RE = re.compile(r'<script[^>]+src=["\']https?://', re.IGNORECASE)


def test_cli_sample_creates_all_outputs(tmp_path, capsys):
    code = main(["--sample", "article_zh", "--out", str(tmp_path), "--top-n", "10", "--theme", "DARK"])
    captured = capsys.readouterr()
    assert code == 0
    assert "分析完成" in captured.out
    run_dirs = [path for path in tmp_path.iterdir() if path.is_dir()]
    assert len(run_dirs) == 1
    folder = run_dirs[0]
    for name in [
        "raw.html", "clean_text.txt", "analysis.json", "words.csv",
        "paragraphs.csv", "links.csv", "images.csv", "pyecharts_timeline.html",
    ]:
        assert (folder / name).exists(), name
    timeline_html = (folder / "pyecharts_timeline.html").read_text(encoding="utf-8")
    assert "baseOption" in timeline_html
    assert REMOTE_SCRIPT_RE.search(timeline_html) is None


def test_cli_unknown_sample_returns_one(tmp_path, capsys):
    code = main(["--sample", "missing_sample", "--out", str(tmp_path)])
    captured = capsys.readouterr()
    assert code == 1
    assert "分析失败" in captured.err
    assert "建议" in captured.err


def test_cli_requires_exactly_one_target(capsys):
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 2
    with pytest.raises(SystemExit) as exc_info2:
        main(["https://example.com/", "--sample", "article_zh"])
    assert exc_info2.value.code == 2
