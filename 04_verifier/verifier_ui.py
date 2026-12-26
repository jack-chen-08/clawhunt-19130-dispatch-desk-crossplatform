"""浏览器侧三组断言：G3 跨端（布局/断点）、G4 交互与性能、G5 错误提示。

全部用真实 chromium 渲染页面 + 真实点击，不读源码、不看构建产物里的字符串。
"""

from helpers import get, rows_of, text_of, wait_rows_ids, wait_text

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
              rightOver: Math.round(tb.right - rb.right)};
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
    """用 playwright 原生 is_visible() / bounding_box() 取工具栏按钮几何。"""
    loc = page.locator('[data-testid="toolbar-actions"] button')
    out = []
    for i in range(loc.count()):
        el = loc.nth(i)
        out.append({"id": el.get_attribute("data-testid"), "visible": el.is_visible(),
                    "box": el.bounding_box()})
    return out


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
    rec.check("G3-02", "[1280×800] 工具栏 4 个按钮 is_visible 且 bounding_box 完整落在视口内",
              len(btns) == 4 and all(b["visible"] and b["box"] and b["box"]["x"] >= -1
                                     and b["box"]["x"] + b["box"]["width"] <= 1281 for b in btns),
              "btns=%s" % [(b["id"], b["visible"], b["box"] and round(b["box"]["x"] + b["box"]["width"]))
                           for b in btns])

    stats_el = page.locator('[data-testid="stats"]')
    detail_el = page.locator('[data-testid="detail-panel"]')
    rec.check("G3-03", "[1280×800] 统计卡与详情面板 is_visible 且尺寸非零",
              stats_el.is_visible() and detail_el.is_visible()
              and (stats_el.bounding_box() or {}).get("width", 0) > 0
              and (detail_el.bounding_box() or {}).get("width", 0) > 0,
              "stats=%s detail=%s" % (stats_el.bounding_box(), detail_el.bounding_box()))

    rec.check("G3-04", 'viewport meta 声明 width=device-width（不是写死固定宽度）',
              "width=device-width" in m["viewport"], "content=%r" % m["viewport"])

    tt = m["titles"]
    bad = [t for t in tt if t["over"] > 1 or t["rightOver"] > 1]
    rec.check("G3-09", "[1280×800] 长标题在单元格内折行，不越界不压住右侧详情面板",
              len(tt) > 0 and not bad,
              "越界=%s（共 %d 行）" % (bad[:3], len(tt)))
    ctx.close()

    ctx2, page2 = _open(browser, url, 375, 667)
    m2 = page2.evaluate(METRICS_JS)

    rec.check("G3-05", "[375×667] 页面无横向滚动（scrollWidth<=innerWidth<=375）",
              m2["scrollWidth"] <= m2["innerWidth"] + 1 and m2["innerWidth"] <= 376,
              "scrollWidth=%s innerWidth=%s" % (m2["scrollWidth"], m2["innerWidth"]))

    b2 = _btn_boxes(page2)
    rec.check("G3-06", "[375×667] 工具栏 4 个按钮 is_visible 且都在视口内（可换行，不溢出）",
              len(b2) == 4 and all(b["visible"] and b["box"] and b["box"]["x"] >= -1
                                   and b["box"]["x"] + b["box"]["width"] <= 376 for b in b2),
              "btns=%s" % [(b["id"], b["visible"], b["box"] and round(b["box"]["x"] + b["box"]["width"]))
                           for b in b2])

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
    ctx2.close()


# --------------------------------------------------------------------------
# G4 交互与性能
# --------------------------------------------------------------------------
def run_g4(rec, browser, url, api):
    exp0 = _api_ids(api, "page=0&size=6&sort=priority_desc")
    exp1 = _api_ids(api, "page=1&size=6&sort=priority_desc")
    exp_open = _api_ids(api, "page=0&size=6&sort=priority_desc&status=open")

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
    rec.check("G4-04", '分页信息显示「共 40 条」与「1 / 7」',
              "共 40 条" in info and "1 / 7" in info, "info=%r" % info)

    def c05():
        page.click('[data-testid="pagination-next"]')
        ok = wait_rows_ids(page, exp1, timeout=6000)
        return ok, "got=%s exp=%s" % ([r["id"] for r in rows_of(page)], exp1)

    rec.guard("G4-05", "点「下一页」后行序 = REST page=1&size=6", c05)

    def c06():
        ok, info2 = wait_text(page, '[data-testid="pagination-info"]', "2 / 7", timeout=4000)
        return ok, "info=%r" % info2

    rec.guard("G4-06", '点「下一页」后分页信息变「2 / 7」', c06)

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
        ok2, info3 = wait_text(page, '[data-testid="pagination-info"]', "1 / 7", timeout=4000)
        return ok and ok2, "info=%r rows=%s" % (info3, [r["id"] for r in rows_of(page)])

    rec.guard("G4-08", "点「重置筛选」回到第一页且分页信息回到「1 / 7」", c08)

    def c09():
        st, b = get(api, "/api/tickets/%s" % exp0[0])
        exp_title = b.get("title") if isinstance(b, dict) else None
        el = page.query_selector('[data-testid="ticket-title"]')
        el.click()
        ok, got = wait_text(page, '[data-testid="detail-title"]', str(exp_title)[:10], timeout=6000)
        return ok and got == str(exp_title).strip(), "got=%r exp=%r" % (got, exp_title)

    rec.guard("G4-09", "点首行标题后详情面板标题与该工单一致", c09)
    ctx.close()


# --------------------------------------------------------------------------
# G5 错误提示（文案必须带状态码）
# --------------------------------------------------------------------------
def run_g5(rec, browser, url):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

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
        page.goto(url + "#/tickets/WO-040", wait_until="load")
        page.wait_for_function(
            "() => { const e = document.querySelector('[data-testid=\"detail-id\"]');"
            " return !!e && e.textContent.trim() === 'WO-040'; }", timeout=8000)
        page.fill('[data-testid="assignee-input"]', "W-02")
        page.click('[data-testid="btn-assign"]')
        ok, txt = banner_has("409")
        return ok, "banner=%r" % txt

    rec.guard("G5-02", "对已完成工单点改派（后端 409）→ 横幅含状态码 409", c02)

    def c03():
        page.goto(url + "#/tickets/WO-001", wait_until="load")
        page.wait_for_function(
            "() => { const e = document.querySelector('[data-testid=\"detail-id\"]');"
            " return !!e && e.textContent.trim() === 'WO-001'; }", timeout=8000)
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
