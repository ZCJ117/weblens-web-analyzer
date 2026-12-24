from pathlib import Path

VENDOR = Path(__file__).resolve().parents[1] / "webinsight" / "assets" / "vendor"


def test_vendor_assets_are_present():
    minimum_sizes = {
        "echarts.min.js": 500_000,
        # Pinned 2.1.0 minified bundle is 16,552 bytes (threshold changed from plan's 20,000).
        "echarts-wordcloud.min.js": 15_000,
        "LICENSE-echarts.txt": 500,
        "LICENSE-echarts-wordcloud.txt": 200,
    }
    for name, minimum in minimum_sizes.items():
        path = VENDOR / name
        assert path.exists(), f"missing vendor file: {name}"
        assert path.stat().st_size >= minimum, f"{name} looks truncated"

    echarts_head = (VENDOR / "echarts.min.js").read_text(encoding="utf-8", errors="ignore")[:5000].lower()
    assert "echarts" in echarts_head or "apache" in echarts_head
    wordcloud_text = (VENDOR / "echarts-wordcloud.min.js").read_text(encoding="utf-8", errors="ignore")
    assert "wordcloud" in wordcloud_text.lower()
