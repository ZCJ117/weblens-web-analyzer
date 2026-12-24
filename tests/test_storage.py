import codecs
import json
from pathlib import Path

from webinsight.models import AnalysisOptions
from webinsight.pipeline import analyze_sample
from webinsight.storage import (
    analysis_json_bytes,
    dataframe_to_csv_bytes,
    export_filename,
    result_to_dict,
    sanitize_name,
    save_run_dir,
)


def test_sanitize_name():
    assert sanitize_name("Example.COM:443") == "Example.COM_443"
    assert sanitize_name("中文 样例", default="sample") == "sample"
    assert len(sanitize_name("a" * 100)) == 50


def test_export_bytes_payload_and_filename():
    result = analyze_sample("article_zh", AnalysisOptions(top_n=10))
    csv_bytes = dataframe_to_csv_bytes(result.word_freq)
    assert csv_bytes.startswith(codecs.BOM_UTF8)

    payload = json.loads(analysis_json_bytes(result).decode("utf-8"))
    assert payload["source_mode"] == "sample"
    assert payload["source_name"] == "中文文章示例"
    assert payload["stats"]["paragraph_count"] >= 5
    assert payload["options"]["custom_stopwords"] == []
    assert payload["word_freq"][0]["词语"]
    assert "word_freq" in payload and "paragraphs" in payload
    assert "raw_html" not in payload
    assert "raw_bytes" not in payload

    assert export_filename(result, "words", "csv") == "weblens_sample_words.csv"
    assert export_filename(result, "clean_text", "txt") == "weblens_sample_clean_text.txt"


def test_result_to_dict_is_json_serializable():
    result = analyze_sample("gbk_page", AnalysisOptions())
    payload = result_to_dict(result)
    json.dumps(payload, ensure_ascii=False)
    assert payload["encoding_source"] == "HTML meta"


def test_save_run_dir_writes_all_local_artifacts(tmp_path):
    result = analyze_sample("article_zh", AnalysisOptions())
    folder = save_run_dir(result, tmp_path)
    expected = ["raw.html", "clean_text.txt", "analysis.json", "words.csv", "paragraphs.csv", "links.csv", "images.csv"]
    for name in expected:
        assert (folder / name).exists(), name
    assert (folder / "raw.html").read_bytes() == result.raw_bytes
    assert (folder / "clean_text.txt").read_text(encoding="utf-8") == result.clean_text
    assert (folder / "words.csv").read_bytes().startswith(codecs.BOM_UTF8)
    data = json.loads((folder / "analysis.json").read_text(encoding="utf-8"))
    assert data["encoding"] == result.encoding

    second = save_run_dir(result, tmp_path)
    assert second != folder
    assert second.exists()
