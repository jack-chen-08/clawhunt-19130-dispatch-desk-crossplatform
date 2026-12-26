#!/usr/bin/env python3
"""source-manifest.json ↔ 磁盘 一致性自校验（19130 交付包）。

用法：
    python3 verify_sources.py            # 校验，全过则打印 MANIFEST OK 并 exit 0
    python3 verify_sources.py --quiet    # 只打印结论

校验项：
    1) manifest 元数据（schema / task_id / file_count / total_bytes）
    2) 清单里的每个文件：存在、字节数一致、sha256 一致
    3) 磁盘上的每个文件：都在清单里（无漏登记），排除列表除外
    4) 备提交目录（node_modules/ target/ dist/ __pycache__/ *.log）不得存在

退出码：0 全过；1 有差异（差异逐条打印，便于定位）。
"""

import argparse
import hashlib
import json
import os
import sys

EVIDENCE_DIRS = (".git", "node_modules", "target", "dist", "__pycache__", "verifier_logs", ".vite", ".idea")
EVIDENCE_SUFFIX = (".log", ".pyc")
# 自引用豁免：这个校验脚本的输出文件自己在 evidence/ 里，不可能在生成清单时已存在
SELF_REF = "evidence/verify_sources.txt"
MANIFEST_NAME = "source-manifest.json"
SCRIPT_NAME = "verify_sources.py"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def walk_files(root):
    """返回相对路径集合；排除列表内的目录整棵跳过。"""
    out = set()
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EVIDENCE_DIRS]
        for name in filenames:
            if name.endswith(EVIDENCE_SUFFIX):
                continue
            rel = os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/")
            if rel in (SELF_REF, MANIFEST_NAME):
                continue
            out.add(rel)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    root = os.path.dirname(os.path.abspath(__file__))
    manifest_path = os.path.join(root, MANIFEST_NAME)
    errors = []

    if not os.path.exists(manifest_path):
        print("FAIL 找不到 %s" % MANIFEST_NAME)
        return 1
    with open(manifest_path, "r", encoding="utf-8") as fh:
        manifest = json.load(fh)

    files = manifest.get("files") or []
    listed = {item["path"]: item for item in files}

    # 1) 元数据
    if manifest.get("schema") != "source-manifest/1":
        errors.append("schema 不是 source-manifest/1")
    if manifest.get("task_id") != "19130":
        errors.append("task_id 不是 19130：%r" % manifest.get("task_id"))
    if manifest.get("file_count") != len(files):
        errors.append("file_count=%r 与 files 条数 %d 不一致" % (manifest.get("file_count"), len(files)))
    total = sum(item.get("bytes", 0) for item in files)
    if manifest.get("total_bytes") != total:
        errors.append("total_bytes=%r 与逐文件求和 %d 不一致" % (manifest.get("total_bytes"), total))

    # 2) 清单 → 磁盘
    for rel, item in sorted(listed.items()):
        ap_ = os.path.join(root, rel)
        if not os.path.exists(ap_):
            errors.append("清单有、磁盘无：%s" % rel)
            continue
        size = os.path.getsize(ap_)
        if size != item.get("bytes"):
            errors.append("字节数不符：%s（清单 %s，实际 %d）" % (rel, item.get("bytes"), size))
        digest = sha256_of(ap_)
        if digest != item.get("sha256"):
            errors.append("sha256 不符：%s" % rel)

    # 3) 磁盘 → 清单
    on_disk = walk_files(root)
    for rel in sorted(on_disk - set(listed)):
        errors.append("磁盘有、清单无（漏登记）：%s" % rel)

    # 4) 备提交目录不得残留
    for dirpath, dirnames, _ in os.walk(root):
        for d in list(dirnames):
            if d in EVIDENCE_DIRS and d != ".git":
                rel = os.path.relpath(os.path.join(dirpath, d), root).replace(os.sep, "/")
                errors.append("残留构建/缓存目录：%s/" % rel)

    if errors:
        for e in errors:
            print("FAIL " + e)
        print("MANIFEST MISMATCH: %d 处差异" % len(errors))
        return 1

    if not args.quiet:
        print("清单文件数：%d" % len(files))
        print("清单总字节：%d" % total)
        print("磁盘实际文件：%d（与清单逐条一致；source-manifest.json 与 evidence/verify_sources.txt 属自引用豁免）" % len(on_disk))
    print("MANIFEST OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
