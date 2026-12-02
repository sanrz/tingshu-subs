#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
从 yxb2025/MyListeningBook 的 main.zip 中解出内层 jar 源包，
并生成我的听书可直接订阅的 json（每条 json 对应一个 entry_package）。

输出两套：
  sub/       download_url 走 GitHub raw（主通道）
  sub-fast/  download_url 走 ghfast.top 代理（raw 被墙时备用）

另外为 sources_by_eprendre 额外输出 19 源(v165) 和 27 源两个替代版本，
因为不同 app 版本能加载的 jar 不一样，需要逐个试。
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

# (外层 zip 名, 内层 jar 名, entry_package, 说明, 订阅文件名, 版本号)
MAPPING = [
    ("我的听书源_28个源.zip", "sources_by_eprendre.jar", "sources_by_eprendre", "听书源合集 28 源（含音乐/内置源）", "sources_by_eprendre", VERSION),
    ("shun_听书源.zip", "sources_by_shun.jar", "sources_by_shun", "shun 分流听书源 9 源", "sources_by_shun", VERSION),
    ("听书聚合源.zip", "sources_by_ting29.jar", "sources_by_ting29", "听书聚合源 8 源", "sources_by_ting29", VERSION),
    ("本地网盘夸克.zip", "sources_by_bxb100.jar", "sources_by_bxb100", "本地网盘/夸克网盘源", "sources_by_bxb100", VERSION),
    ("视频源.zip", "my_video.jar", "my_video", "视频源（多站点）", "my_video", VERSION),
    ("视频.zip", "videosource.jar", "videosource", "视频源备用包", "videosource", VERSION),
    # 同一 entry_package 的历史版本，给不同 app 版本备用
    ("听书源_19个源.zip", "sources_by_eprendre.jar", "sources_by_eprendre", "听书源 19 源（旧版 v165，兼容 2.5.x）", "eprendre-19", 165),
    ("我的听书源_27个源.zip", "sources_by_eprendre.jar", "sources_by_eprendre", "听书源 27 源（中间版本，兼容 2.5.9 左右）", "eprendre-27", 170),
]


def write_sub(folder: str, stem: str, pkg: str, jar_name: str, desc: str, base: str, version: int) -> None:
    sub = {
        "version": version,
        "entry_package": pkg,
        "download_url": f"{base}/{jar_name}",
        "update_msg": desc,
        "support_url": "",
    }
    path = os.path.join(folder, f"{stem}.json")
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
    for zip_name, jar_name, pkg, desc, stem, version in MAPPING:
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
        out_jar = jar_name if stem == pkg else f"{stem}.jar"
        with open(os.path.join("jars", out_jar), "wb") as f:
            f.write(data)

        write_sub("sub", stem, pkg, out_jar, desc, RAW_JARS, version)
        write_sub("sub-fast", stem, pkg, out_jar, desc, FAST_JARS, version)

        ok += 1
        print(f"ok {zip_name} -> jars/{out_jar} ({len(data)} bytes) + sub|sub-fast/{stem}.json")

    print(f"done: {ok}/{len(MAPPING)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
