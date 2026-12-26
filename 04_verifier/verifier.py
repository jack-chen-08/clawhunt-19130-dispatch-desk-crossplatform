#!/usr/bin/env python3
"""19130 社区维修工单调度台 —— 四态验收器（本机真跑）。

用法：
    python3 verifier.py --target <02_starter|03_reference|mutants/m1|...> [--report DIR] [--json OUT]

做的事：
    1) 构建后端（mvn -q -DskipTests package）与前端（npm ci + vite build，构建期注入 VITE_API_BASE）
    2) 起真实 jar（H2 内存库），跑 G1 功能 / G2 回归 / G6 幂等 三组 REST 断言
    3) 起真实 dist 静态站，用 chromium 跑 G3 跨端 / G4 交互 / G5 错误提示 三组 UI 断言
    4) 打印 "expected=N recorded=M"、"N passed / M failed"，退出码 0=全绿，1=有红

断言总数 = 各模块清单之和，不在本文件写死。

退出码：0 全通过；1 有断言失败或漏跑；2 构建失败（同样逐条记 fail，不是空 rows）。
"""

import argparse
import glob
import json
import os
import re
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import verifier_api  # noqa: E402
import verifier_ui  # noqa: E402
from helpers import (Proc, Recorder, build_backend, build_frontend, free_port,  # noqa: E402
                       launch_browser, start_backend, wait_up)

ALL_IDS = (verifier_api.G1_IDS + verifier_api.G2_IDS + verifier_ui.G3_IDS
           + verifier_ui.G4_IDS + verifier_ui.G5_IDS + verifier_api.G6_IDS)
TOTAL_CHECKS = len(ALL_IDS)


def err(msg):
    print(msg, flush=True)


def dist_api_port(dist):
    """从已构建的 dist/assets/*.js 里回读构建期注入的 VITE_API_BASE 端口。

    --no-build 时后端必须起在与前端包内请求地址同一个端口上，否则整套 UI 断言会全红。
    """
    pat = re.compile(r"http://127\.0\.0\.1:(\d+)")
    for path in sorted(glob.glob(os.path.join(dist, "assets", "*.js"))):
        try:
            with open(path, encoding="utf-8", errors="ignore") as fh:
                m = pat.search(fh.read())
        except OSError:
            continue
        if m:
            return int(m.group(1))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True, help="被测目标目录（内含 backend/ 与 frontend/）")
    ap.add_argument("--report", default="", help="日志输出目录（默认 verifier_logs/）")
    ap.add_argument("--json", default="", help="结果 JSON 落盘路径（可选）")
    ap.add_argument("--no-build", action="store_true", help="跳过构建，复用已有 target/ 与 dist/")
    args = ap.parse_args()

    target = os.path.abspath(args.target)
    logs = os.path.abspath(args.report or "verifier_logs")
    os.makedirs(logs, exist_ok=True)
    rec = Recorder(ALL_IDS)

    err("=" * 72)
    err("verifier 19130 | target=%s" % target)
    err("logs=%s" % logs)
    err("断言总数 TOTAL_CHECKS=%d（G1 %d / G2 %d / G3 %d / G4 %d / G5 %d / G6 %d）" % (
        TOTAL_CHECKS, len(verifier_api.G1_IDS), len(verifier_api.G2_IDS),
        len(verifier_ui.G3_IDS), len(verifier_ui.G4_IDS), len(verifier_ui.G5_IDS),
        len(verifier_api.G6_IDS)))
    err("=" * 72)

    # ---- 1. 构建 --------------------------------------------------------
    ui_port = free_port()
    if args.no_build:
        dist_dir = os.path.join(target, "frontend", "dist")
        from_dist = dist_api_port(dist_dir) if os.path.isdir(dist_dir) else None
        if from_dist:
            ui_port = from_dist
            err("no-build: 复用 dist 里注入的端口 %d" % ui_port)
        else:
            err("no-build: 无法从 dist/assets/*.js 解析注入端口；前端请求地址未知，"
                "不用随机端口瞎猜，直接退出 2")
            return 2
    api_base = "http://127.0.0.1:%d" % ui_port

    if args.no_build:
        jars = [j for j in glob.glob(os.path.join(target, "backend", "target", "*.jar"))
                if not j.endswith(".original")]
        ok_be, jar = (bool(jars), jars[0] if jars else "")
        ok_fe, dist = os.path.isdir(dist_dir), dist_dir
    else:
        ok_be, jar = build_backend(target, logs)
        ok_fe, dist = build_frontend(target, logs, api_base)

    err("build: backend=%s (%s) frontend=%s (%s)" % (ok_be, jar, ok_fe, dist))
    if not (ok_be and ok_fe):
        # 构建失败也要逐条记 fail，保证 rows 里有 N 行、汇总不是「0 passed / 0 failed」。
        for cid in ALL_IDS:
            rec.check(cid, "未执行：构建失败", False,
                      "构建失败：见 %s/build_backend.log 与 build_frontend.log" % logs)
        err("构建失败，详见 %s/build_backend.log 与 build_frontend.log" % logs)
        rec.summary()
        if args.json:
            with open(args.json, "w", encoding="utf-8") as fh:
                json.dump({"target": target, "build_ok": False, "passed": 0,
                           "failed": TOTAL_CHECKS, "expected": TOTAL_CHECKS,
                           "rows": rec.rows}, fh, ensure_ascii=False, indent=2)
        return 2

    # ---- 2. REST 组（G1/G2 共用一次启动，G6 单独一次）------------------
    def with_backend(name, fn, port=None):
        proc, used, base = start_backend(jar, logs, name, port=port, timeout=120)
        if proc is None:
            rec.check("%s-BOOT" % name.upper(), "后端未在 120s 内就绪", False, base)
            return None
        try:
            return fn(base)
        except Exception:  # noqa: BLE001
            traceback.print_exc()
            rec.check("%s-GUARD" % name.upper(), "该组断言执行中断", False, "见 traceback")
            return None
        finally:
            proc.stop()

    def rest_group(base):
        dataset = verifier_api.run_g1(rec, base)
        verifier_api.run_g2(rec, base, dataset)

    with_backend("g1", rest_group)
    with_backend("g6", lambda base: verifier_api.run_g6(rec, base))

    # ---- 3. UI 组（G3/G4/G5，用构建时注入的 api_base 那个端口）----------
    from playwright.sync_api import sync_playwright

    fe_port = free_port()
    static_proc = Proc([sys.executable, "-m", "http.server", str(fe_port), "--bind", "127.0.0.1",
                        "--directory", dist], dist, os.path.join(logs, "frontend_http.log"))
    url = "http://127.0.0.1:%d/index.html" % fe_port
    if not wait_up(url, timeout=30):
        rec.check("UI-BOOT", "前端静态站未就绪", False, url)

    def ui_group(base):
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            try:
                verifier_ui.run_g3(rec, browser, url)
                verifier_ui.run_g4(rec, browser, url, base)
                verifier_ui.run_g5(rec, browser, url, base)
            finally:
                browser.close()

    with_backend("ui", ui_group, port=ui_port)
    static_proc.stop()

    # ---- 4. 汇总 --------------------------------------------------------
    passed, failed = rec.summary()
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"target": target, "build_ok": True, "api_base": api_base,
                       "passed": passed, "failed": failed, "expected": TOTAL_CHECKS,
                       "rows": rec.rows},
                      fh, ensure_ascii=False, indent=2)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
