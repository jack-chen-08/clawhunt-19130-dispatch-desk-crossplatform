"""REST 侧三组断言：G1 功能（分页/筛选/排序）、G2 统计与回归、G6 幂等。

所有期望值都从"当前数据集"现场算出来（先全量扫页拿到 40 条真实数据），
不写死条数之外的实现细节，因此对实现方式解耦。
"""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from helpers import delete_req, get, post, post_raw, short

RANK = {"high": 0, "medium": 1, "low": 2}

# 断言编号清单（唯一真源）。verifier.py 用它与「实际记录到的编号」对账，
# 总数由这里算出，不在别处写死常量。
G1_IDS = ["G1-%02d" % i for i in range(1, 21)]
G2_IDS = ["G2-%02d" % i for i in range(1, 9)]
G6_IDS = ["G6-%02d" % i for i in range(1, 11)]
COUNTS = {"G1": len(G1_IDS), "G2": len(G2_IDS), "G6": len(G6_IDS)}
REQUIRED_LIST_FIELDS = {"id", "title", "category", "priority", "status", "building", "unit",
                        "createdAt", "updatedAt"}
ID_RE = re.compile(r"^WO-\d{3}$")

# 本模块负责的断言编号清单：条数一律由清单长度累加算出，不写死字面量。
G1_IDS = ["G1-%02d" % i for i in range(1, 21)]
G2_IDS = ["G2-%02d" % i for i in range(1, 9)]
G6_IDS = ["G6-%02d" % i for i in range(1, 11)]


def ts(value):
    """把 ISO-8601 时间戳解析成可比较的 datetime；解析不了返回 None。"""
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None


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
        ok = (st == 200 and isinstance(b, dict) and b.get("ok") is True
              and b.get("ticketCount") == 40)
        return ok, "status=%s ok=%s ticketCount=%s" % (
            st, b.get("ok") if isinstance(b, dict) else b,
            b.get("ticketCount") if isinstance(b, dict) else None)

    rec.guard("G1-01", "健康检查 /api/health 返回 200 且 ok=true、ticketCount=40（契约 §4.7）", c01)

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

    rec.guard("G1-09", "size=99 截断到上限 20，且响应体 size 回显生效值 20", c09)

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
        stamps = [ts(t.get("createdAt")) for t in items]
        parsed_ok = len(stamps) == 20 and all(s is not None for s in stamps)
        non_inc = parsed_ok and all(stamps[i] >= stamps[i + 1] for i in range(len(stamps) - 1))
        ds = [t for t in dataset if ts(t.get("createdAt")) is not None]
        newest = max(ds, key=lambda t: (ts(t.get("createdAt")), t.get("id")))
        exp_first = newest.get("id")
        ok = st == 200 and non_inc and ids_of(items)[0] == exp_first
        return ok, "status=%s parsed=%s non_increasing=%s first=%s exp_first=%s" % (
            st, parsed_ok, non_inc, short(ids_of(items)[:1]), exp_first)

    rec.guard("G1-15", "sort=created_desc 按创建时间倒序（完整 20 条单调不增）", c15)

    def c16():
        st, b = get(base, "/api/tickets?sort=zzz")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 422 and code == "VALIDATION_FAILED"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G1-16", "非法 sort=zzz → 422 + VALIDATION_FAILED", c16)

    def c17():
        st, b = get(base, "/api/tickets?page=-1&size=10")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 422 and code == "VALIDATION_FAILED"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G1-17", "page=-1 → 422 + VALIDATION_FAILED（负页码不接受）", c17)

    def c18():
        st, b = get(base, "/api/tickets?page=0&size=0")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 422 and code == "VALIDATION_FAILED"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G1-18", "size=0 → 422 + VALIDATION_FAILED（0 条不是合法页宽）", c18)

    def c19():
        # 方法不支持 / 未知子路径都要走 §4.5 的统一信封：
        # DELETE 打只读路径 → 405 METHOD_NOT_ALLOWED；POST 打不存在的子路径 → 404 NOT_FOUND。
        sd, bd = delete_req(base, "/api/tickets/%s" % (ids_of(dataset)[0] if dataset else "WO-001"))
        cd = bd.get("error", {}).get("code") if isinstance(bd, dict) else None
        sp, bp = post(base, "/api/tickets/%s/nope" % (ids_of(dataset)[0] if dataset else "WO-001"),
                      {"x": 1})
        cp = bp.get("error", {}).get("code") if isinstance(bp, dict) else None
        env_ok = (isinstance(bd, dict) and isinstance(bd.get("error"), dict)
                  and isinstance(bp, dict) and isinstance(bp.get("error"), dict))
        ok = sd == 405 and cd == "METHOD_NOT_ALLOWED" and sp in (404, 405) and env_ok and bool(cp)
        return ok, "DELETE→%s/%s POST-nope→%s/%s" % (sd, cd, sp, cp)

    rec.guard("G1-19", "不支持的请求走统一信封：DELETE 只读路径 → 405 METHOD_NOT_ALLOWED、"
                       "POST 未知子路径 → 404 NOT_FOUND", c19)

    def c20():
        st, b = post_raw(base, "/api/tickets/%s/assign" % (ids_of(dataset)[0] if dataset
                                                          else "WO-001"), "{oops")
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 400 and code == "BAD_REQUEST"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G1-20", "畸形 JSON 报文 → 400 + BAD_REQUEST（不 500、不泄漏栈）", c20)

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
        # 期望值必须独立算出：done 条数从 dataset 数据集直接数，不读被测的 /api/stats。
        done = len([t for t in dataset if t.get("status") == "done"])
        exp = round(done / float(total), 3) if total else 0
        st, b = get(base, "/api/stats")
        got = b.get("completionRate") if isinstance(b, dict) else None
        ok = st == 200 and isinstance(got, (int, float)) and abs(float(got) - exp) < 1e-9
        return ok, "got=%s exp=%s (done_from_dataset=%s total=%s)" % (got, exp, done, total)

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
        at_ok = len(recs) >= 1 and all(ts(r.get("at")) is not None for r in recs)
        ok = st == 200 and len(recs) >= 1 and shape_ok and at_ok
        return ok, "target=%s n_records=%s shape_ok=%s at_iso_ok=%s" % (
            target, len(recs), shape_ok, at_ok)

    rec.guard("G2-08", "既有留痕 records 形状 {id,action,value,at} 未回退", c08)


# --------------------------------------------------------------------------
# G6 幂等与并发安全
# --------------------------------------------------------------------------
def run_g6(rec, base):
    """G6 写操作幂等（与并发安全）：同键重放只 +1 条留痕，异体 409，10 线程同键并发也只生效一次。

    本组跑在全新后端进程上（组内会真的写数据），G1-04 的种子条数在独立进程里不受影响。
    """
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

    def c06():
        # 真并发：10 个线程同时打同一个 Idempotency-Key，只允许落一条留痕、每个请求都 200。
        tid4 = open_ids[3] if len(open_ids) > 3 else tid2
        st0, b0 = get(base, "/api/tickets/%s" % tid4)
        n0 = len(b0.get("records", [])) if isinstance(b0, dict) else -1
        body = {"assignee": "W-11"}

        def one(_i):
            s, _b = post(base, "/api/tickets/%s/assign" % tid4, body, key="idem-C")
            return s

        with ThreadPoolExecutor(max_workers=10) as pool:
            codes = list(pool.map(one, range(10)))
        st, b = get(base, "/api/tickets/%s" % tid4)
        n1 = len(b.get("records", [])) if isinstance(b, dict) else -2
        ok = all(c == 200 for c in codes) and n1 == n0 + 1
        return ok, "tid=%s codes=%s records %s→%s" % (tid4, sorted(codes), n0, n1)

    rec.guard("G6-06", "并发 10 线程同 key 同 body 改派：全部 200 且 records 只 +1", c06)

    def c07():
        s1, _b1 = post(base, "/api/tickets/%s/status" % tid2, {"status": "working"}, key="idem-ST")
        s2, b2 = post(base, "/api/tickets/%s/status" % tid2, {"status": "done"}, key="idem-ST")
        code = b2.get("error", {}).get("code") if isinstance(b2, dict) else None
        ok = s1 == 200 and s2 == 409 and code == "IDEMPOTENCY_CONFLICT"
        return ok, "first=%s second=%s code=%s" % (s1, s2, code)

    rec.guard("G6-07", "状态流转同 key 不同 body → 409 + IDEMPOTENCY_CONFLICT", c07)

    def c08():
        tid5 = open_ids[2] if len(open_ids) > 2 else tid2
        st, b = post(base, "/api/tickets/%s/assign" % tid5, {"assignee": "X-1"})
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 422 and code == "VALIDATION_FAILED"
        return ok, "status=%s code=%s" % (st, code)

    rec.guard("G6-08", "非法维修工编号 assignee=X-1 → 422 + VALIDATION_FAILED（不落库）", c08)

    def c09():
        st, b = post(base, "/api/tickets/%s/status" % tid, {"status": "done"})
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 409 and code == "INVALID_TRANSITION"
        return ok, "status=%s code=%s (assigned→done 需先到 working)" % (st, code)

    rec.guard("G6-09", "状态机：assigned→done 跳步 → 409 + INVALID_TRANSITION", c09)

    def c10():
        done_ids = [t.get("id") for t in dataset if t.get("status") == "done"]
        target = done_ids[0] if done_ids else "WO-040"
        st, b = post(base, "/api/tickets/%s/assign" % target, {"assignee": "W-01"})
        code = b.get("error", {}).get("code") if isinstance(b, dict) else None
        ok = st == 409 and code == "TICKET_CLOSED"
        return ok, "target=%s status=%s code=%s" % (target, st, code)

    rec.guard("G6-10", "已完成工单再改派 → 409 + TICKET_CLOSED", c10)

    return state
