"""Download pinned ECharts assets from npmmirror and place them in the package."""
from __future__ import annotations

import io
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "webinsight" / "assets" / "vendor"

ECHARTS_TGZ = "https://registry.npmmirror.com/echarts/-/echarts-5.5.1.tgz"
WORDCLOUD_TGZ = "https://registry.npmmirror.com/echarts-wordcloud/-/echarts-wordcloud-2.1.0.tgz"

DOWNLOADS = [
    (ECHARTS_TGZ, "package/dist/echarts.min.js", "echarts.min.js"),
    (ECHARTS_TGZ, "package/LICENSE", "LICENSE-echarts.txt"),
    (ECHARTS_TGZ, "package/NOTICE", "NOTICE-echarts.txt"),
    (WORDCLOUD_TGZ, "package/dist/echarts-wordcloud.min.js", "echarts-wordcloud.min.js"),
]

WORDCLOUD_LICENSE = """echarts-wordcloud 2.1.0
Source: https://github.com/ecomfe/echarts-wordcloud
License: ISC

Copyright (c) echarts-wordcloud contributors

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
"""


def main() -> int:
    VENDOR.mkdir(parents=True, exist_ok=True)
    cache: dict[str, bytes] = {}
    for tgz_url, member_name, dest_name in DOWNLOADS:
        if tgz_url not in cache:
            with urllib.request.urlopen(tgz_url, timeout=60) as response:
                cache[tgz_url] = response.read()
        with tarfile.open(fileobj=io.BytesIO(cache[tgz_url]), mode="r:gz") as tf:
            try:
                member = tf.getmember(member_name)
            except KeyError:
                if dest_name == "NOTICE-echarts.txt":
                    print(f"skip optional {member_name}")
                    continue
                raise
            extracted = tf.extractfile(member)
            if extracted is None:
                raise RuntimeError(f"invalid archive member: {member_name}")
            (VENDOR / dest_name).write_bytes(extracted.read())
        print(f"wrote {VENDOR / dest_name} ({((VENDOR / dest_name).stat().st_size):,} bytes)")
    (VENDOR / "LICENSE-echarts-wordcloud.txt").write_text(WORDCLOUD_LICENSE, encoding="utf-8")
    print(f"wrote {VENDOR / 'LICENSE-echarts-wordcloud.txt'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
