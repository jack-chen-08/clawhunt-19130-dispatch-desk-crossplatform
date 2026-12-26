"""四态验收器的公共件：结果记录、端口、HTTP、构建与进程管理、浏览器启动。

设计约束：
1) 只依赖标准库 + playwright；不 import 任何被测工程源码，前端行为一律靠真实渲染结果判定。
2) 每个断言独立 try/except，单条失败不影响后续断言（避免"第一个 bug 把后面全淹掉"）。
3) 后端每组用全新进程（H2 内存库），组间状态互不污染。
"""

import glob
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request


class Recorder:
    """收集 PASS/FAIL 行，最后打印 N passed / M failed。"""

    def __init__(self, expected_ids=None):
        self.rows = []
        # 期望清单 = 全部断言编号；用于末了核对「该跑的到底跑了没有」
        self.expected_ids = list(expected_ids or [])

    def check(self, cid, name, ok, detail=""):
        ok = bool(ok)
        # 逐条详情完整留给 --json（终端行只截 200 字，避免刷屏）
        self.rows.append({"id": cid, "name": name, "ok": ok, "detail": str(detail)[:1500]})
        line = ("PASS " if ok else "FAIL ") + cid + " | " + name
        if detail and not ok:
            line += " | " + str(detail)[:200]
        print(line, flush=True)
        return ok

    def guard(self, cid, name, fn):
        """执行一条断言函数；函数内部抛异常时记为 FAIL 而不是中断整组。"""
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, "断言执行异常：%r" % (exc,)
        return self.check(cid, name, ok, detail)

    def summary(self):
        passed = sum(1 for r in self.rows if r["ok"])
        failed = len(self.rows) - passed
        executed = [r["id"] for r in self.rows]
        seen = set(executed)
        print("")
        # 覆盖面自证：期望条数（由各组的编号清单累加算出）vs 实际记录的条数
        print("expected=%d recorded=%d" % (len(self.expected_ids), len(executed)), flush=True)
        if self.expected_ids:
            missing = [cid for cid in self.expected_ids if cid not in seen]
            extra = [cid for cid in executed if cid not in set(self.expected_ids)]
            if missing:
                print("未执行断言（漏跑）：%s" % " ".join(missing), flush=True)
            if extra:
                print("未登记断言（清单外）：%s" % " ".join(extra), flush=True)
        print("%d passed / %d failed" % (passed, failed), flush=True)
        return passed, failed


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _parse(raw):
    try:
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        return raw


def http(method, url, body=None, headers=None, timeout=20, raw_body=None):
    """返回 (status, parsed_body)；网络层异常时返回 (0, 错误文本)。

    raw_body 用于发送**故意畸形**的报文（验 400 信封），与 body 互斥。
    """
    data = None
    head = {}
    if raw_body is not None:
        data = raw_body.encode("utf-8")
        head["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        head["Content-Type"] = "application/json"
    if headers:
        head.update(headers)
    req = urllib.request.Request(url, data=data, headers=head, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, _parse(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as err:
        return err.code, _parse(err.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        return 0, "request failed: %r" % (exc,)


def get(base, path):
    return http("GET", base + path)


def post(base, path, body, key=None):
    headers = {"Idempotency-Key": key} if key else None
    return http("POST", base + path, body=body, headers=headers)


def post_raw(base, path, raw_body, key=None):
    """发畸形报文（非 JSON 文本）到指定路径，用于验 400 统一信封。"""
    headers = {"Idempotency-Key": key} if key else None
    return http("POST", base + path, raw_body=raw_body, headers=headers)


def delete_req(base, path, key=None):
    """对只支持 GET/POST 的路径发 DELETE，用于验 405 统一信封。"""
    headers = {"Idempotency-Key": key} if key else None
    return http("DELETE", base + path, headers=headers)


def short(seq, n=6):
    """详情里给长列表用：只留前 n 个 + 总数，避免详情写成千字长文。"""
    items = list(seq)
    if len(items) <= n:
        return str(items)
    return "%s …(共 %d 项)" % (str(items[:n]), len(items))


# --------------------------------------------------------------------------
# 构建
# --------------------------------------------------------------------------
def run(cmd, cwd, log_path, env=None, timeout=600):
    with open(log_path, "ab") as log:
        log.write(("\n$ %s (cwd=%s)\n" % (" ".join(cmd), cwd)).encode())
        log.flush()
        try:
            proc = subprocess.run(cmd, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                  env=env, timeout=timeout)
            return proc.returncode
        except subprocess.TimeoutExpired:
            log.write(b"\n[timeout]\n")
            return 124


def build_backend(target, logs):
    """mvn package（不加 -o：本机 .m2 已缓存 spring-boot 3.3.5，缺的件走中央仓）。"""
    backend = os.path.join(target, "backend")
    rc = run(["mvn", "-q", "-DskipTests", "package"], backend,
             os.path.join(logs, "build_backend.log"))
    jars = [j for j in glob.glob(os.path.join(backend, "target", "*.jar"))
            if not j.endswith(".original")]
    return rc == 0 and bool(jars), (jars[0] if jars else "")


def build_frontend(target, logs, api_base):
    """npm ci（无锁则 install）+ vite build；VITE_API_BASE 在构建期注入。"""
    fe = os.path.join(target, "frontend")
    env = dict(os.environ)
    env["VITE_API_BASE"] = api_base
    lock = os.path.join(fe, "package-lock.json")
    cmd = ["npm", "ci", "--no-audit", "--no-fund"] if os.path.exists(lock) \
        else ["npm", "install", "--no-audit", "--no-fund"]
    rc1 = run(cmd, fe, os.path.join(logs, "build_frontend.log"), env=env)
    rc2 = run(["npm", "run", "build"], fe, os.path.join(logs, "build_frontend.log"), env=env)
    dist = os.path.join(fe, "dist")
    return (rc1 == 0 and rc2 == 0 and os.path.isdir(dist)), dist


# --------------------------------------------------------------------------
# 进程
# --------------------------------------------------------------------------
class Proc:
    def __init__(self, argv, cwd, log_path, cwd_env=None):
        self.argv = argv
        self.log = open(log_path, "ab")
        self.proc = subprocess.Popen(argv, cwd=cwd, stdout=self.log, stderr=subprocess.STDOUT,
                                     env=cwd_env)

    def stop(self):
        try:
            self.proc.terminate()
            self.proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            try:
                self.proc.kill()
            except Exception:  # noqa: BLE001
                pass
        try:
            self.log.close()
        except Exception:  # noqa: BLE001
            pass


def wait_up(url, timeout=90):
    deadline = time.time() + timeout
    while time.time() < deadline:
        status, _ = http("GET", url, timeout=3)
        if status and status < 500:
            return True
        time.sleep(0.5)
    return False


def wait_health(base, timeout=90):
    deadline = time.time() + timeout
    while time.time() < deadline:
        status, body = get(base, "/api/health")
        if status == 200:
            return True
        time.sleep(0.5)
    return False


def start_backend(jar, logs, name, timeout=90, port=None):
    port = port or free_port()
    proc = Proc(["java", "-jar", jar, "--server.port=%d" % port], os.path.dirname(jar),
                os.path.join(logs, "backend_%s.log" % name))
    base = "http://127.0.0.1:%d" % port
    if not wait_health(base, timeout):
        proc.stop()
        return None, None, base
    return proc, port, base


# --------------------------------------------------------------------------
# 浏览器
# --------------------------------------------------------------------------
def launch_browser(pw):
    """优先用 playwright 自带 chromium；找不到时回退到 ~/.cache/ms-playwright 里的可执行体。"""
    try:
        return pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
    except Exception as first:  # noqa: BLE001
        cands = sorted(glob.glob(os.path.expanduser(
            "~/.cache/ms-playwright/chromium-*/chrome-linux/chrome")))
        if cands:
            return pw.chromium.launch(executable_path=cands[-1],
                                      args=["--no-sandbox", "--disable-dev-shm-usage"])
        raise first


def rows_of(page):
    return page.evaluate(
        """() => [...document.querySelectorAll('[data-testid=ticket-row]')].map(r => {
             const id = r.querySelector('[data-testid=ticket-id]');
             const st = r.querySelector('[data-testid=ticket-status]');
             const ti = r.querySelector('[data-testid=ticket-title]');
             return {id: id ? id.textContent.trim() : '', status: st ? st.textContent.trim() : '',
                     title: ti ? ti.textContent.trim() : ''};
           })"""
    )


def text_of(page, selector):
    try:
        el = page.query_selector(selector)
        return el.inner_text().strip() if el else ""
    except Exception:  # noqa: BLE001
        return ""


def wait_text(page, selector, needle, timeout=6000):
    """等某元素文本包含 needle；返回 (ok, 当前文本)。"""
    try:
        page.wait_for_function(
            "([sel, needle]) => { const e = document.querySelector(sel);"
            " return !!e && e.textContent.includes(needle); }",
            arg=[selector, needle], timeout=timeout)
        return True, text_of(page, selector)
    except Exception:  # noqa: BLE001
        return False, text_of(page, selector)


def wait_re(page, selector, pattern, timeout=6000, ignore_case=False):
    """等某元素文本匹配正则；返回 (ok, 当前文本)。比子串匹配更抗改词。"""
    try:
        page.wait_for_function(
            "([sel, pat, ic]) => { const e = document.querySelector(sel);"
            " if (!e) return false;"
            " return new RegExp(pat, ic ? 'i' : '').test(e.textContent.trim()); }",
            arg=[selector, pattern, bool(ignore_case)], timeout=timeout)
        return True, text_of(page, selector)
    except Exception:  # noqa: BLE001
        return False, text_of(page, selector)


def wait_rows_ids(page, ids, timeout=6000):
    try:
        page.wait_for_function(
            "(ids) => { const cur = [...document.querySelectorAll('[data-testid=ticket-row]')]"
            ".map(r => { const e = r.querySelector('[data-testid=ticket-id]');"
            " return e ? e.textContent.trim() : ''; });"
            " return JSON.stringify(cur) === JSON.stringify(ids); }",
            arg=ids, timeout=timeout)
        return True
    except Exception:  # noqa: BLE001
        return False
