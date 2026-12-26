"""REST 侧三组断言：G1 功能（分页/筛选/排序）、G2 统计与回归、G6 幂等。

所有期望值都从"当前数据集"现场算出来（先全量扫页拿到 40 条真实数据），
不写死条数之外的实现细节，因此对实现方式解耦。
"""

import re

from helpers import get, post

RANK = {"high": 0, "medium": 1, "low": 2}
REQUIRED_LIST_FIELDS = {"id", "title", "category", "priority", "status", "building", "unit",
                        "createdAt", "updatedAt"}
ID_RE = re.compile(r"^WO-\d{3}$")


def sweep(base, size=10, pages=4):
    """全量扫页，返回 (items, ok)。"""
    items = []
    for p in range(pages):
        status, body = get(base, "/api/tickets?page=%d&size=%d" % (p, size))
        if status != 200 or not isinstance(body, dict):
            return items, False
        items.extend(body.get("items", []))
    return items, len(items) == 40


def ids_of(items):
    return [t.get("id") for t in items]


# --------------------------------------------------------------------------
# G1 功能：分页 / 筛选 / 排序
# --------------------------------------------------------------------------
def run_g1(rec, base):
    dataset, ok_all = sweep(base)

    def c01():
        st, b = get(base, "/api/health")
        ok = st == 200 and isinstance(b, dict) and b.get("ticketCount") == 40
        return ok, "status=%s body=%s" % (st, b)

    rec.guard("G1-01", "健康检查 /api/health 返回 200 且 ticketCount=40", c01)

    def c02():
        st, b = get(base, "/api/tickets")
        ok = (st == 200 and isinstance(b, dict) and b.get("page") == 0 and b.get("size") == 10
              and b.get("total") == 40 and len(b.get("items", [])) == 10
              and b.get("totalPages") == 4)
        return ok, "status=%s page=%s size=%s total=%s n=%s totalPages=%s" % (
            st, b.get("page"), b.get("size"), b.get("total"), len(b.get("items", [])),
            b.get("totalPages"))

    rec.guard("G1-02", "默认分页 page=0/size=10/total=40/totalPages=4", c02)

    def c03():
        st, b = get(base, "/api/tickets?page=3&size=10")
        last = b.get("items", []) if isinstance(b, dict) else []
        st0, b0 = get(base, "/api/tickets?page=0&size=10")
        first = b0.get("items", []) if isinstance(b0, dict) else []
        overlap = set(ids_of(last)) & set(ids_of(first))
        ok = st == 200 and len(last) == 10 and not overlap
        return ok, "status=%s n=%s overlap=%s" % (st, len(last), sorted(overlap))

    rec.guard("G1-03", "page=3&size=10 返回 10 条且与首页无重叠", c03)

    def c04():
        ids = ids_of(dataset)
        ok = ok_all and len(set(ids)) == 40 and all(ID_RE.match(str(i)) for i in ids)
        return ok, "n=%s unique=%s ok_all=%s" % (len(ids), len(set(ids)), ok_all)

    rec.guard("G1-04", "全量扫页 40 条、编号唯一且形如 WO-###", c04)

    def c05():
        exp = [t for t in dataset if t.get("status") == "open"]
        st, b = get(base, "/api/tickets?status=open&size=20")
        items = b.get("items", []) if isinstance(b, dict) else []
        ok = (st == 200 and b.get("total") == len(exp) == 14
              and all(t.get("status") == "open" for t in items))
        return ok, "status=%s total=%s exp=%s" % (st, b.get("total") if isinstance(b, dict) else b,
                                                  len(exp))

    rec.guard("G1-05", "status=open 过滤：total=14 且每条状态均为 open", c05)

    def c06():
        exp = [t for t in dataset if t.get("category") == "plumbing"]
        st, b = get(base, "/api/tickets?category=plumbing&size=20")
        items = b.get("items", []) if isinstance(b, dict) else []
        ok = (st == 200 and b.get("total") == len(exp) and len(exp) > 0
              and all(t.get("category") == "plumbing" for t in items))
        return ok, "status=%s total=%s exp=%s" % (st, b.get("total") if isinstance(b, dict) else b,
                                                  len(exp))

    rec.guard("G1-06", "category=plumbing 过滤：total 与数据集自算一致", c06)

    def c07():
        exp = [t for t in dataset
               if t.get("status") == "open" and t.get("category") == "plumbing"]
        st, b = get(base, "/api/tickets?status=open&category=plumbing&size=20")
        items = b.get("items", []) if isinstance(b, dict) else []
        got = set(ids_of(items))
        ok = st == 200 and b.get("total") == len(exp) and got == set(ids_of(exp))
        return ok, "status=%s total=%s exp=%s" % (st, b.get("total") if isinstance(b, dict) else b,
                                                  len(exp))

    rec.guard("G1-07", "status+category 组合过滤等于两个条件交集", c07)

    def c08():
        st, b = get(base, "/api/tickets?status=zzz")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 422 and code == "VALIDATION_FAILED"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G1-08", "非法枚举 status=zzz → 422 + VALIDATION_FAILED", c08)

    def c09():
        st, b = get(base, "/api/tickets?size=99")
        ok = st == 200 and b.get("size") == 20 and len(b.get("items", [])) == 20
        return ok, "status=%s size=%s n=%s" % (st, b.get("size") if isinstance(b, dict) else b,
                                               len(b.get("items", [])) if isinstance(b, dict) else -1)

    rec.guard("G1-09", "size=99 被截断到上限 20（不 422、不返回 40 条）", c09)

    def c10():
        st, b = get(base, "/api/tickets?page=99&size=10")
        ok = st == 200 and b.get("items") == [] and b.get("total") == 40
        return ok, "status=%s items=%s total=%s" % (st, b.get("items") if isinstance(b, dict) else b,
                                                    b.get("total") if isinstance(b, dict) else None)

    rec.guard("G1-10", "page=99 越界 → 200 + 空 items + total 仍为 40", c10)

    def c11():
        target = ids_of(dataset)[2] if len(dataset) > 2 else "WO-003"
        st, b = get(base, "/api/tickets/%s" % target)
        missing = [k for k in REQUIRED_LIST_FIELDS if not isinstance(b, dict) or k not in b]
        ok = st == 200 and not missing and isinstance(b.get("records"), list)
        return ok, "status=%s missing=%s records_type=%s" % (
            st, missing, type(b.get("records")).__name__ if isinstance(b, dict) else None)

    rec.guard("G1-11", "详情接口返回 200、字段齐全且 records 为数组", c11)

    def c12():
        st, b = get(base, "/api/tickets/WO-999")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        msg = b.get("error", {}).get("message") if isinstance(b, dict) else None
        ok = st == 404 and code == "NOT_FOUND" and bool(msg)
        return ok, "status=%s code=%s message=%s" % (st, code, msg)

    rec.guard("G1-12", "未知工单 WO-999 → 404 + 嵌套信封 error.code=NOT_FOUND", c12)

    def c13():
        exp = sorted(dataset, key=lambda t: (RANK.get(t.get("priority"), 9), t.get("id")))
        exp_ids = ids_of(exp)[:10]
        st, b = get(base, "/api/tickets")
        got = ids_of(b.get("items", [])) if isinstance(b, dict) else []
        ok = st == 200 and got == exp_ids
        return ok, "got=%s exp=%s" % (got, exp_ids)

    rec.guard("G1-13", "默认排序（不传 sort）= 优先级高→低、同级按编号升序", c13)

    def c14():
        exp_ids = sorted(ids_of(dataset))[:10]
        st, b = get(base, "/api/tickets?sort=id_asc&size=10")
        got = ids_of(b.get("items", [])) if isinstance(b, dict) else []
        ok = st == 200 and got == exp_ids
        return ok, "got=%s exp=%s" % (got, exp_ids)

    rec.guard("G1-14", "sort=id_asc 结果严格按编号升序", c14)

    def c15():
        st, b = get(base, "/api/tickets?sort=created_desc&size=20")
        items = b.get("items", []) if isinstance(b, dict) else []
        stamps = [t.get("createdAt") for t in items]
        non_inc = all(stamps[i] >= stamps[i + 1] for i in range(len(stamps) - 1))
        exp_first = sorted(dataset, key=lambda t: (t.get("createdAt"), )) [-1].get("id")
        ok = st == 200 and len(stamps) == 20 and non_inc and ids_of(items)[0] == exp_first
        return ok, "status=%s non_increasing=%s first=%s exp_first=%s" % (
            st, non_inc, ids_of(items)[:1], exp_first)

    rec.guard("G1-15", "sort=created_desc 按创建时间倒序（完整 20 条单调不增）", c15)

    def c16():
        st, b = get(base, "/api/tickets?sort=zzz")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 422 and code == "VALIDATION_FAILED"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G1-16", "非法 sort=zzz → 422 + VALIDATION_FAILED", c16)

    return dataset


# --------------------------------------------------------------------------
# G2 统计口径与既有行为回归
# --------------------------------------------------------------------------
def run_g2(rec, base, dataset):
    total = len(dataset)

    def exp_count(field, value):
        return len([t for t in dataset if t.get(field) == value])

    def c01():
        st, b = get(base, "/api/stats")
        ok = st == 200 and b.get("total") == total == 40
        return ok, "status=%s total=%s" % (st, b.get("total") if isinstance(b, dict) else b)

    rec.guard("G2-01", "/api/stats total=40", c01)

    def c02():
        st, b = get(base, "/api/stats")
        by = b.get("byStatus", {}) if isinstance(b, dict) else {}
        exp = {k: exp_count("status", k) for k in ("open", "assigned", "working", "done")}
        ok = st == 200 and by == exp
        return ok, "got=%s exp=%s" % (by, exp)

    rec.guard("G2-02", "byStatus 与数据集实际分布一致（14/12/7/7）", c02)

    def c03():
        st, b = get(base, "/api/stats")
        by = b.get("byStatus", {}) if isinstance(b, dict) else {}
        ok = st == 200 and sum(by.values()) == b.get("total")
        return ok, "sum=%s total=%s" % (sum(by.values()), b.get("total") if isinstance(b, dict) else b)

    rec.guard("G2-03", "byStatus 各状态计数之和等于 total", c03)

    def c04():
        st, b = get(base, "/api/stats")
        by = b.get("byPriority", {}) if isinstance(b, dict) else {}
        exp = {k: exp_count("priority", k) for k in ("high", "medium", "low")}
        ok = st == 200 and by == exp and sum(by.values()) == b.get("total")
        return ok, "got=%s exp=%s" % (by, exp)

    rec.guard("G2-04", "byPriority 与数据集一致（8/16/16）且合计等于 total", c04)

    def c05():
        st, b = get(base, "/api/stats")
        exp = len([t for t in dataset if not t.get("assignee")])
        ok = st == 200 and b.get("unassigned") == exp
        return ok, "got=%s exp=%s" % (b.get("unassigned") if isinstance(b, dict) else b, exp)

    rec.guard("G2-05", "unassigned 等于 dataset 中无 assignee 的条数（14）", c05)

    def c06():
        st, b = get(base, "/api/stats")
        done = (b.get("byStatus") or {}).get("done", 0) if isinstance(b, dict) else 0
        exp = round(done / float(total), 3) if total else 0
        got = b.get("completionRate") if isinstance(b, dict) else None
        ok = st == 200 and isinstance(got, (int, float)) and abs(float(got) - exp) < 1e-9
        return ok, "got=%s exp=%s (done=%s total=%s)" % (got, exp, done, total)

    rec.guard("G2-06", "completionRate = done/total（不是 done/未完成+处理中）", c06)

    def c07():
        st, b = get(base, "/api/tickets?size=10")
        items = b.get("items", []) if isinstance(b, dict) else []
        item = items[0] if items else {}
        missing = [k for k in REQUIRED_LIST_FIELDS if k not in item]
        ok = st == 200 and len(items) == 10 and not missing and "records" not in item
        return ok, "missing=%s records_in_list=%s" % (missing, "records" in item)

    rec.guard("G2-07", "列表项字段未回退（含 building/unit/createdAt）且不带 records", c07)

    def c08():
        target = next((t.get("id") for t in dataset if t.get("status") != "open"), "WO-015")
        st, b = get(base, "/api/tickets/%s" % target)
        recs = b.get("records", []) if isinstance(b, dict) else []
        shape_ok = all(set(r.keys()) >= {"id", "action", "value", "at"} for r in recs)
        ok = st == 200 and len(recs) >= 1 and shape_ok
        return ok, "target=%s n_records=%s shape_ok=%s" % (target, len(recs), shape_ok)

    rec.guard("G2-08", "既有留痕 records 形状 {id,action,value,at} 未回退", c08)


# --------------------------------------------------------------------------
# G6 幂等与并发安全
# --------------------------------------------------------------------------
def run_g6(rec, base):
    dataset, ok_all = sweep(base)
    open_ids = [t.get("id") for t in dataset if t.get("status") == "open"]
    assigned_ids = [t.get("id") for t in dataset if t.get("status") == "assigned"]
    tid = open_ids[0] if open_ids else "WO-001"
    tid2 = open_ids[1] if len(open_ids) > 1 else "WO-002"
    tid3 = assigned_ids[0] if assigned_ids else "WO-015"

    state = {}

    def c01():
        st0, b0 = get(base, "/api/tickets/%s" % tid)
        n0 = len(b0.get("records", [])) if isinstance(b0, dict) else -1
        body = {"assignee": "W-05"}
        s1, r1 = post(base, "/api/tickets/%s/assign" % tid, body, key="idem-A")
        s2, r2 = post(base, "/api/tickets/%s/assign" % tid, body, key="idem-A")
        st, b = get(base, "/api/tickets/%s" % tid)
        n1 = len(b.get("records", [])) if isinstance(b, dict) else -2
        state["first"] = r1
        state["second"] = r2
        ok = s1 == 200 and s2 == 200 and n1 == n0 + 1
        return ok, "statuses=%s/%s records %s→%s" % (s1, s2, n0, n1)

    rec.guard("G6-01", "同 key 同 body 连发两次改派：两次均 200 且 records 只 +1", c01)

    def c02():
        a, b = state.get("first"), state.get("second")
        ok = (isinstance(a, dict) and isinstance(b, dict) and a.get("assignee") == b.get("assignee") == "W-05"
              and len(a.get("records", [])) == len(b.get("records", []))
              and a.get("status") == b.get("status") == "assigned")
        return ok, "first=%s second=%s" % (
            (a or {}).get("records") if isinstance(a, dict) else a,
            (b or {}).get("records") if isinstance(b, dict) else b)

    rec.guard("G6-02", "重放响应与首次一致（仍是同一份结果，不是再改派一次）", c02)

    def c03():
        st, b = post(base, "/api/tickets/%s/assign" % tid, {"assignee": "W-06"}, key="idem-A")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 409 and code == "IDEMPOTENCY_CONFLICT"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G6-03", "同 key 不同 body → 409 + IDEMPOTENCY_CONFLICT（不覆盖首次结果）", c03)

    def c04():
        st0, b0 = get(base, "/api/tickets/%s" % tid2)
        n0 = len(b0.get("records", [])) if isinstance(b0, dict) else -1
        s1, _ = post(base, "/api/tickets/%s/assign" % tid2, {"assignee": "W-07"})
        s2, _ = post(base, "/api/tickets/%s/assign" % tid2, {"assignee": "W-07"})
        st, b = get(base, "/api/tickets/%s" % tid2)
        n1 = len(b.get("records", [])) if isinstance(b, dict) else -2
        ok = s1 == 200 and s2 == 200 and n1 == n0 + 2
        return ok, "statuses=%s/%s records %s→%s" % (s1, s2, n0, n1)

    rec.guard("G6-04", "不带 Idempotency-Key 时不做去重（两次都记两条）", c04)

    def c05():
        st0, b0 = get(base, "/api/tickets/%s" % tid3)
        n0 = len(b0.get("records", [])) if isinstance(b0, dict) else -1
        s1, _ = post(base, "/api/tickets/%s/status" % tid3, {"status": "working"}, key="idem-S")
        s2, _ = post(base, "/api/tickets/%s/status" % tid3, {"status": "working"}, key="idem-S")
        st, b = get(base, "/api/tickets/%s" % tid3)
        n1 = len(b.get("records", [])) if isinstance(b, dict) else -2
        ok = s1 == 200 and s2 == 200 and n1 == n0 + 1
        return ok, "statuses=%s/%s records %s→%s" % (s1, s2, n0, n1)

    rec.guard("G6-05", "状态流转同 key 两次（assigned→working）只留一条留痕", c05)
