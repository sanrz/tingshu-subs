#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 yxb2025/MyListeningBook 的 main.zip 中解出内层 jar 源包，
并生成我的听书可直接订阅的 json（每条 json 对应一个 entry_package）。

输出两套：
  sub/       download_url 走 GitHub raw（主通道）
  sub-fast/  download_url 走 ghfast.top 代理（raw 被墙时备用）
"""
import io
import json
import os
import sys
import zipfile
import urllib.request

SRC_ZIP = "https://github.com/yxb2025/MyListeningBook/archive/refs/heads/main.zip"
OWNER = "sanrz"
REPO = "tingshu-subs"
BRANCH = "main"
RAW_JARS = f"https://raw.githubusercontent.com/{OWNER}/{REPO}/{BRANCH}/jars"
FAST_JARS = f"https://ghfast.top/{RAW_JARS}"
VERSION = 20261202

# (外层 zip 名, 内层 jar 名, entry_package, 说明)
MAPPING = [
    ("我的听书源_28个源.zip", "sources_by_eprendre.jar", "sources_by_eprendre", "听书源合集 28 源（含音乐/内置源）"),
    ("shun_听书源.zip", "sources_by_shun.jar", "sources_by_shun", "shun 分流听书源 9 源"),
    ("听书聚合源.zip", "sources_by_ting29.jar", "sources_by_ting29", "听书聚合源 8 源"),
    ("本地网盘夸克.zip", "sources_by_bxb100.jar", "sources_by_bxb100", "本地网盘/夸克网盘源"),
    ("视频源.zip", "my_video.jar", "my_video", "视频源（多站点）"),
    ("视频.zip", "videosource.jar", "videosource", "视频源备用包"),
]


def write_sub(folder: str, pkg: str, jar_name: str, desc: str, base: str) -> None:
    sub = {
        "version": VERSION,
        "entry_package": pkg,
        "download_url": f"{base}/{jar_name}",
        "update_msg": desc,
        "support_url": "",
    }
    path = os.path.join(folder, f"{pkg}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sub, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main() -> int:
    os.makedirs("jars", exist_ok=True)
    os.makedirs("sub", exist_ok=True)
    os.makedirs("sub-fast", exist_ok=True)

    print(f"downloading {SRC_ZIP}")
    with urllib.request.urlopen(SRC_ZIP, timeout=120) as r:
        outer_bytes = r.read()
    print(f"outer zip: {len(outer_bytes)} bytes")

    outer = zipfile.ZipFile(io.BytesIO(outer_bytes))
    outer_map = {}
    for info in outer.infolist():
        if info.is_dir():
            continue
        outer_map[info.filename.rsplit("/", 1)[-1]] = info

    ok = 0
    for zip_name, jar_name, pkg, desc in MAPPING:
        info = outer_map.get(zip_name)
        if info is None:
            print(f"!! missing {zip_name}")
            continue
        inner = zipfile.ZipFile(io.BytesIO(outer.read(info)))
        jar_entry = None
        for e in inner.infolist():
            if e.filename.rsplit("/", 1)[-1].lower() == jar_name.lower():
                jar_entry = e
                break
        if jar_entry is None:
            print(f"!! missing {jar_name} in {zip_name}")
            continue

        data = inner.read(jar_entry)
        with open(os.path.join("jars", jar_name), "wb") as f:
            f.write(data)

        write_sub("sub", pkg, jar_name, desc, RAW_JARS)
        write_sub("sub-fast", pkg, jar_name, desc, FAST_JARS)

        ok += 1
        print(f"ok {zip_name} -> jars/{jar_name} ({len(data)} bytes) + sub|sub-fast/{pkg}.json")

    print(f"done: {ok}/{len(MAPPING)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
