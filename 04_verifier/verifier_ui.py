"""浏览器侧三组断言：G3 跨端（布局/断点）、G4 交互与性能、G5 错误提示。

全部用真实 chromium 渲染页面 + 真实点击，不读源码、不看构建产物里的字符串。
"""

import re

from helpers import get, rows_of, short, text_of, wait_re, wait_rows_ids, wait_text

# 断言编号清单（唯一真源），与 verifier.py 对账用。
G3_IDS = ["G3-%02d" % i for i in range(1, 11)]
G4_IDS = ["G4-%02d" % i for i in range(1, 13)]
G5_IDS = ["G5-%02d" % i for i in range(1, 5)]
COUNTS = {"G3": len(G3_IDS), "G4": len(G4_IDS), "G5": len(G5_IDS)}

HIT_JS = """() => {
  const btns = [...document.querySelectorAll('[data-testid="toolbar-actions"] button')];
  return btns.map(el => {
    const r = el.getBoundingClientRect();
    const cx = Math.min(Math.max(r.x + r.width / 2, 0), window.innerWidth - 1);
    const cy = Math.min(Math.max(r.y + r.height / 2, 0), window.innerHeight - 1);
    const hit = document.elementFromPoint(cx, cy);
    return {id: el.getAttribute('data-testid'),
            visible: !!(el.offsetParent !== null && r.width > 0 && r.height > 0),
            hit: !!hit && (hit === el || el.contains(hit) || hit.contains(el)),
            hitId: hit ? (hit.getAttribute('data-testid') || hit.tagName) : null,
            box: {x: r.x, y: r.y, width: r.width, height: r.height,
                  right: r.right, bottom: r.bottom}};
  });
}"""

METRICS_JS = """() => {
  const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {x: r.x, y: r.y, w: r.width, h: r.height, right: r.right, bottom: r.bottom}; };
  const btns = [...document.querySelectorAll('[data-testid="toolbar-actions"] button')]
    .map(el => Object.assign({id: el.getAttribute('data-testid')}, box(el)));
  const meta = document.querySelector('meta[name=viewport]');
  const nav = performance.getEntriesByType('navigation')[0] || {};
  return {
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    btns: btns,
    stats: box(document.querySelector('[data-testid="stats"]')),
    detail: box(document.querySelector('[data-testid="detail-panel"]')),
    prev: box(document.querySelector('[data-testid="pagination-prev"]')),
    next: box(document.querySelector('[data-testid="pagination-next"]')),
    viewport: meta ? (meta.getAttribute('content') || '') : '',
    dcl: (performance.timing && performance.timing.domContentLoadedEventEnd)
      ? (performance.timing.domContentLoadedEventEnd - performance.timing.navigationStart) : 0,
    titles: [...document.querySelectorAll('[data-testid="ticket-row"]')].map(r => {
      const t = r.querySelector('[data-testid="ticket-title"]');
      const rb = r.getBoundingClientRect();
      const tb = t.getBoundingClientRect();
      return {id: (r.querySelector('[data-testid="ticket-id"]') || {}).textContent || '',
              over: t.scrollWidth - t.clientWidth,
              rightOver: Math.round(tb.right - rb.right),
              // 用 text-overflow:ellipsis 把长标题截成「…」也算糊弄：F3 要真折行，不是藏字
              ell: getComputedStyle(t).textOverflow};
    })
  };
}"""


def _open(browser, url, width, height=800):
    ctx = browser.new_context(viewport={"width": width, "height": height})
    page = ctx.new_page()
    page.goto(url, wait_until="load")
    try:
        page.wait_for_selector('[data-testid="ticket-row"]', timeout=10000)
    except Exception:  # noqa: BLE001
        pass
    return ctx, page


def _btn_boxes(page):
    """几何 + 命中测试：可见、中心点真的打到按钮本身、且整块落在视口内。

    只靠 is_visible()/bounding_box() 会被 overflow:hidden 的父容器骗过（元素几何在，
    点击却被裁掉），所以这里补 elementFromPoint 命中测试。
    """
    return page.evaluate(HIT_JS)


def _btn_ok(btns, width):
    return (len(btns) == 4
            and all(b["visible"] and b["hit"]
                    and b["box"]["x"] >= -1 and b["box"]["right"] <= width + 1 for b in btns))


def _btn_detail(btns):
    return [(b["id"], b["visible"], b["hit"], b["hitId"], round(b["box"]["right"])) for b in btns]


def _api_ids(api, query):
    st, b = get(api, "/api/tickets?" + query)
    return [t.get("id") for t in b.get("items", [])] if st == 200 and isinstance(b, dict) else []


# --------------------------------------------------------------------------
# G3 跨端
# --------------------------------------------------------------------------
def run_g3(rec, browser, url):
    ctx, page = _open(browser, url, 1280)
    m = page.evaluate(METRICS_JS)

    rec.check("G3-01", "[1280×800] 页面无横向滚动（scrollWidth<=innerWidth<=1280）",
              m["scrollWidth"] <= m["innerWidth"] + 1 and m["innerWidth"] <= 1281,
              "scrollWidth=%s innerWidth=%s" % (m["scrollWidth"], m["innerWidth"]))

    btns = _btn_boxes(page)
    rec.check("G3-02", "[1280×800] 工具栏 4 个按钮可见、中心点命中自身、整块落在视口内",
              _btn_ok(btns, 1280), "btns=%s" % (_btn_detail(btns),))

    stats_el = page.locator('[data-testid="stats"]')
    detail_el = page.locator('[data-testid="detail-panel"]')
    rec.check("G3-03", "[1280×800] 统计卡与详情面板 is_visible 且尺寸非零",
              stats_el.is_visible() and detail_el.is_visible()
              and (stats_el.bounding_box() or {}).get("width", 0) > 0
              and (detail_el.bounding_box() or {}).get("width", 0) > 0,
              "stats=%s detail=%s" % (stats_el.bounding_box(), detail_el.bounding_box()))

    vparts = [p.strip() for p in m["viewport"].split(",") if p.strip()]
    vp_ok = (len([p for p in vparts if p.lower().startswith("width")]) == 1
             and any(re.match(r"^width\s*=\s*device-width$", p) for p in vparts))
    rec.check("G3-04", 'viewport meta 声明 width=device-width（不是写死固定宽度）',
              vp_ok, "content=%r" % m["viewport"])

    tt = m["titles"]
    ctx.close()

    ctx2, page2 = _open(browser, url, 375, 667)
    m2 = page2.evaluate(METRICS_JS)

    rec.check("G3-05", "[375×667] 页面无横向滚动（scrollWidth<=innerWidth<=375）",
              m2["scrollWidth"] <= m2["innerWidth"] + 1 and m2["innerWidth"] <= 376,
              "scrollWidth=%s innerWidth=%s" % (m2["scrollWidth"], m2["innerWidth"]))

    b2 = _btn_boxes(page2)
    rec.check("G3-06", "[375×667] 工具栏 4 个按钮可见、中心点命中自身且都在视口内（可换行，不溢出）",
              _btn_ok(b2, 375), "btns=%s" % (_btn_detail(b2),))

    st2 = page2.locator('[data-testid="stats"]')
    rec.check("G3-07", "[375×667] 统计卡 is_visible 且右边界不溢出视口",
              st2.is_visible() and (st2.bounding_box() or {}).get("width", 0) > 0
              and (st2.bounding_box() or {}).get("x", 9e9)
              + (st2.bounding_box() or {}).get("width", 0) <= 376,
              "stats=%s" % (st2.bounding_box(),))

    pv_el = page2.locator('[data-testid="pagination-prev"]')
    nx_el = page2.locator('[data-testid="pagination-next"]')
    pvb, nxb = pv_el.bounding_box(), nx_el.bounding_box()
    rec.check("G3-08", "[375×667] 上一页/下一页 is_visible 且在视口内",
              pv_el.is_visible() and nx_el.is_visible() and pvb and nxb
              and pvb["x"] + pvb["width"] <= 376 and nxb["x"] + nxb["width"] <= 376,
              "prev=%s next=%s" % (pvb, nxb))
    db = page2.locator('[data-testid="detail-panel"]').bounding_box()
    sb = st2.bounding_box()
    rec.check("G3-09", "[375×667] 单列堆叠：详情面板排在统计卡下方且同样占满整列（不并排、不重叠）",
              bool(sb) and bool(db) and db["y"] >= sb["y"] + sb["height"] - 1
              and db["width"] >= sb["width"] - 2,
              "stats=%s detail=%s" % (sb, db))
    ctx2.close()

    bad = [t for t in tt if t["over"] > 1 or t["rightOver"] > 1 or t.get("ell") == "ellipsis"]
    rec.check("G3-10", "[1280×800] 长标题真折行（不越界、不压详情栏、不用 ellipsis 截断藏字）",
              len(tt) > 0 and not bad,
              "越界或省略号=%s（共 %d 行）" % (bad[:3], len(tt)))


# --------------------------------------------------------------------------
# G4 交互与性能
# --------------------------------------------------------------------------
def run_g4(rec, browser, url, api):
    exp0 = _api_ids(api, "page=0&size=6&sort=priority_desc")
    exp1 = _api_ids(api, "page=1&size=6&sort=priority_desc")
    exp_open = _api_ids(api, "page=0&size=6&sort=priority_desc&status=open")
    exp_high = _api_ids(api, "page=0&size=6&sort=priority_desc&priority=high")
    st0, b0 = get(api, "/api/tickets?page=0&size=6&sort=priority_desc")
    total = b0.get("total") if isinstance(b0, dict) else None
    pages = b0.get("totalPages") if isinstance(b0, dict) else None
    exp_last = _api_ids(api, "page=%d&size=6&sort=priority_desc" % ((pages or 1) - 1))

    ctx, page = _open(browser, url, 1280)
    m = page.evaluate(METRICS_JS)

    rec.check("G4-01", "首屏 DOMContentLoaded < 2000ms",
              0 < m["dcl"] < 2000, "dcl=%.1fms" % m["dcl"])

    rows = rows_of(page)
    rec.check("G4-02", "首屏渲染 6 条工单（与 PAGE_SIZE 一致）", len(rows) == 6,
              "n=%s" % len(rows))

    rec.check("G4-03", "首屏行序 = REST page=0&size=6 的顺序（UI 页码未被多加 1）",
              [r["id"] for r in rows] == exp0,
              "got=%s exp=%s" % ([r["id"] for r in rows], exp0))

    info = text_of(page, '[data-testid="pagination-info"]')
    rec.check("G4-04", '分页信息显示「共 %s 条」与「1 / %s」' % (total, pages),
              bool(total) and bool(pages) and bool(re.search(r"共\s*%s\s*条" % total, info))
              and bool(re.search(r"1\s*/\s*%s" % pages, info)), "info=%r" % info)

    def c05():
        page.click('[data-testid="pagination-next"]')
        ok = wait_rows_ids(page, exp1, timeout=6000)
        return ok, "got=%s exp=%s" % ([r["id"] for r in rows_of(page)], exp1)

    rec.guard("G4-05", "点「下一页」后行序 = REST page=1&size=6", c05)

    def c06():
        ok, info2 = wait_re(page, '[data-testid="pagination-info"]',
                            r"2\s*/\s*%s" % pages, timeout=4000)
        return ok, "info=%r" % info2

    rec.guard("G4-06", '点「下一页」后分页信息变「2 / %s」' % pages, c06)

    def c07():
        page.select_option('[data-testid="filter-status"]', "open")
        ok = wait_rows_ids(page, exp_open, timeout=6000)
        rows2 = rows_of(page)
        labels_ok = all(r["status"] == "待派单" for r in rows2)
        return ok and labels_ok and len(rows2) == 6, "got=%s exp=%s labels_ok=%s" % (
            [r["id"] for r in rows2], exp_open, labels_ok)

    rec.guard("G4-07", "选「待派单」筛选：行序与条数 = REST 同条件第一页，且状态列显示待派单", c07)

    def c08():
        page.click('[data-testid="btn-reset"]')
        ok = wait_rows_ids(page, exp0, timeout=6000)
        ok2, info3 = wait_re(page, '[data-testid="pagination-info"]',
                             r"1\s*/\s*%s" % pages, timeout=4000)
        return ok and ok2, "info=%r rows=%s" % (info3, [r["id"] for r in rows_of(page)])

    rec.guard("G4-08", "点「重置筛选」回到第一页且分页信息回到「1 / %s」" % pages, c08)

    def c09():
        st, b = get(api, "/api/tickets/%s" % exp0[0])
        exp_title = b.get("title") if isinstance(b, dict) else None
        el = page.query_selector('[data-testid="ticket-title"]')
        el.click()
        ok, got = wait_text(page, '[data-testid="detail-title"]', str(exp_title)[:10], timeout=6000)
        return ok and got == str(exp_title).strip(), "got=%r exp=%r" % (got, exp_title)

    rec.guard("G4-09", "点首行标题后详情面板标题与该工单一致", c09)

    def c10():
        page.click('[data-testid="btn-open-only"]')
        ok1 = wait_rows_ids(page, exp_open, timeout=6000)
        got1 = [r["id"] for r in rows_of(page)]
        page.click('[data-testid="btn-reset"]')
        wait_rows_ids(page, exp0, timeout=6000)
        page.click('[data-testid="btn-high-only"]')
        ok2 = wait_rows_ids(page, exp_high, timeout=6000)
        got2 = [r["id"] for r in rows_of(page)]
        return ok1 and ok2, "open_only=%s/%s high_only=%s/%s" % (
            short(got1), short(exp_open), short(got2), short(exp_high))

    rec.guard("G4-10", "点「只看待派单」「只看高优先级」快捷按钮，行集分别 = REST 同条件第一页", c10)

    def c11():
        page.click('[data-testid="btn-reset"]')
        wait_rows_ids(page, exp0, timeout=6000)
        info_last = None
        okj = True
        for i in range(2, pages + 1):
            page.click('[data-testid="pagination-next"]')
            okj, info_last = wait_re(page, '[data-testid="pagination-info"]',
                                     r"%d\s*/\s*%s" % (i, pages), timeout=6000)
            if not okj:
                break
        exp_last2 = exp_last
        ok_last = wait_rows_ids(page, exp_last2, timeout=6000)
        got_last = [r["id"] for r in rows_of(page)]
        page.click('[data-testid="pagination-prev"]')
        ok_prev_info, info_prev = wait_re(page, '[data-testid="pagination-info"]',
                                          r"%d\s*/\s*%s" % (pages - 1, pages), timeout=6000)
        exp_prev = _api_ids(api, "page=%d&size=6&sort=priority_desc" % (pages - 2))
        ok_prev_rows = wait_rows_ids(page, exp_prev, timeout=6000)
        return okj and ok_last and ok_prev_info and ok_prev_rows, (
            "末页 info=%r rows=%s(%s) 回退 info=%r rows=%s(%s)" % (
                info_last, short(got_last), short(exp_last), info_prev,
                short([r["id"] for r in rows_of(page)]), short(exp_prev)))

    rec.guard("G4-11", "翻到末页「%s / %s」行序 = REST 末页（%s 条），点「上一页」回落「%s / %s」" % (
        pages, pages, len(exp_last), pages - 1, pages), c11)

    def c12():
        wait_re(page, '[data-testid="stats-rate"]', r"%")
        st, s = get(api, "/api/stats")
        rate = s.get("completionRate") if isinstance(s, dict) else None
        txt = text_of(page, '[data-testid="stats-rate"]')
        mnum = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%", txt)
        return (st == 200 and rate is not None and bool(mnum)
                and abs(float(mnum.group(1)) - round(float(rate) * 100, 1)) <= 0.05), \
            "ui=%r api_rate=%s" % (txt, rate)

    rec.guard("G4-12", "统计卡完成率数字 = REST /api/stats 的 completionRate（按显示精度 1 位小数）", c12)
    ctx.close()


# --------------------------------------------------------------------------
# G5 错误提示（文案必须带状态码）
# --------------------------------------------------------------------------
def run_g5(rec, browser, url, api):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    # 目标工单不写死编号：直接从后端按状态挑一张，数据集改版也不会失效。
    def pick(status):
        st, b = get(api, "/api/tickets?page=0&size=5&sort=priority_desc&status=%s" % status)
        items = b.get("items", []) if isinstance(b, dict) else []
        return (st, items[0].get("id") if items else None, b.get("total") if isinstance(b, dict) else None)

    _, done_id, done_total = pick("done")
    _, open_id, open_total = pick("open")

    def banner_has(needle, timeout=6000):
        try:
            page.wait_for_function(
                "(n) => { const e = document.querySelector('[data-testid=\"error-banner\"]');"
                " return !!e && e.offsetParent !== null && e.textContent.includes(n); }",
                arg=needle, timeout=timeout)
            return True, text_of(page, '[data-testid="error-banner"]')
        except Exception:  # noqa: BLE001
            return False, text_of(page, '[data-testid="error-banner"]')

    def c01():
        page.goto(url + "#/tickets/WO-999", wait_until="load")
        ok, txt = banner_has("404")
        return ok, "banner=%r" % txt

    rec.guard("G5-01", "路由到不存在的 WO-999 → 横幅提示可见且含状态码 404", c01)

    def c02():
        page.goto(url + "#/tickets/%s" % done_id, wait_until="load")
        page.wait_for_function(
            "() => { const e = document.querySelector('[data-testid=\\\"detail-id\\\"]');"
            " return !!e && e.textContent.trim() === '%s'; }" % done_id, timeout=8000)
        page.fill('[data-testid="assignee-input"]', "W-02")
        page.click('[data-testid="btn-assign"]')
        ok, txt = banner_has("409")
        return ok, "ticket=%s banner=%r" % (done_id, txt)

    rec.guard("G5-02", "对已完成工单（后端挑的 %s，done 共 %s 条）点改派 → 横幅含 409" % (
        done_id, done_total), c02)

    def c03():
        page.goto(url + "#/tickets/%s" % open_id, wait_until="load")
        page.wait_for_function(
            "() => { const e = document.querySelector('[data-testid=\\\"detail-id\\\"]');"
            " return !!e && e.textContent.trim() === '%s'; }" % open_id, timeout=8000)
        page.fill('[data-testid="assignee-input"]', "")
        page.click('[data-testid="btn-assign"]')
        ok, txt = banner_has("422")
        return ok, "banner=%r" % txt

    rec.guard("G5-03", "维修工编号留空点改派（后端 422）→ 横幅含状态码 422", c03)

    def c04():
        page.fill('[data-testid="assignee-input"]', "W-04")
        page.click('[data-testid="btn-assign"]')
        ok_txt, txt = wait_text(page, '[data-testid="detail-status"]', "已派单", timeout=6000)
        banner_gone = page.evaluate(
            """() => { const e = document.querySelector('[data-testid="error-banner"]');
                 return !e || e.offsetParent === null; }""")
        return ok_txt and banner_gone, "status=%r banner_gone=%s banner=%r" % (txt, banner_gone, "")

    rec.guard("G5-04", "改成合法维修工点改派 → 成功（状态变已派单）且错误横幅消失", c04)
    ctx.close()
