# 验收 rubric（04_verifier）

单一入口：`python3 04_verifier/verifier.py --target <target>`
输出 `expected=N recorded=M` 与末行 `N passed / M failed`；**全绿且无缺项 exit 0，任一失败或有断言没跑到 exit 1**。共 64 条断言（总数由 `verifier_api/verifier_ui` 里的编号清单算出，见 §1 注）。

## 1 分组权重（满分 100）

| 组 | 主题 | 断言数 | 组权重 | 单条分值 | 覆盖缺陷 |
| --- | --- | --- | --- | --- | --- |
| G1 | 功能：分页 / 筛选 / 排序 / 信封 | 20 | 22 | 1.10 | F4（API 侧）、F7 排序 |
| G2 | 统计与既有行为回归 | 8 | 14 | 1.75 | F7 统计口径 |
| G3 | 跨端：两视口几何 | 10 | 24 | 2.40 | F1、F2、F3 |
| G4 | 交互与首屏性能 | 12 | 16 | 1.33 | F4（UI 侧） |
| G5 | 错误映射 | 4 | 12 | 3.00 | F6 |
| G6 | 写操作幂等与并发安全 | 10 | 12 | 1.20 | F5 |
| — | **合计** | **64** | **100** | — | F1–F7 全覆盖 |

注：
- `TOTAL_CHECKS = len(G1_IDS + G2_IDS + G3_IDS + G4_IDS + G5_IDS + G6_IDS)`，**没有手写常量**；`verifier.py` 启动时把这份清单交给 `Recorder`，收尾打印 `expected=N recorded=M`，缺哪条编号就列出来并把 exit 码拉成 1。
- 计分：`得分 = Σ(通过断言的单条分值)`，组内等权；`verifier.py` 只判通过/失败，不做加权输出，分数由本表换算。
- 构建失败时**不空跑**：把 64 条逐一记为 failed（detail 指向 `<报告目录>/build_*.log`），exit 2。

## 2 分组设计依据（对应 AC3「独立设计复核」）

- 判据只取**外部可观察量**：REST 响应 JSON、DOM 的 `data-testid`、元素 `bounding_box()`/`is_visible()`/**`elementFromPoint` 命中测试**、`document.documentElement.scrollWidth`、`performance.timing`。**不读**任何内部私有函数名、不读源码文本、不比对构建产物字符串 → 保证 `variants`（换实现）仍绿。
- 期望值优先**现场自证**：先全量扫页拿到 40 条真实数据，再按契约算出期望（默认排序序列、分桶计数、完成率、`done` 条数），不把 14/12/7/7、8/16/16 写死进断言（写死的只有 40 条总量这一"种子契约"与 3 位小数口径）。
- **交叉自证**：G2-06 的完成率分母/分子从扫页数据集自己数，不再回头读被测的 `/api/stats`（旧版曾用被测统计自证被测统计）。
- 每个写操作组用**全新后端进程**（H2 内存库重建），组间不串状态；G1/G2 只读，共用一个进程。
- 每条断言独立 try/except 与超时，单条失败不炸整组；后端起不来或浏览器起不来时，相关断言**逐条记为 failed 并写明原因**，不静默跳过。

## 3 逐条判据

### G1 功能（20 条，权重 22）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G1-01 | `GET /api/health` 200，`ok is True`，`ticketCount == 40` | §4.7 运行契约 |
| G1-02 | 默认 `page=0 / size=10 / total=40 / totalPages=4`，`items` 10 条 | §4.2 默认值 |
| G1-03 | `page=3` 返回 10 条且与 0–2 页无交集 | 分页切片无重复 |
| G1-04 | 四页扫完 40 条、40 个唯一 id、形如 `WO-\d{3}` | 数据集合完整性 |
| G1-05 | `status=open` 过滤后每条都是 open，且 `total` 等于自算值（14） | 过滤正确性 |
| G1-06 | `category=plumbing` 同理 | 过滤正确性 |
| G1-07 | 组合过滤结果是两个单条件结果的交集子集 | 过滤可组合 |
| G1-08 | 非法 `status=zzz` → 422 + `error.code=VALIDATION_FAILED` | §4.2 / §4.5 |
| G1-09 | `size=99` 被截断到 20，且响应里的 `size` 回显生效值 | §4.2 上限 + `size` 回显 |
| G1-10 | `page=99` → 200 + `items` 空 + `total` 仍 40 | §4.2 越界 |
| G1-11 | `GET /api/tickets/WO-003` 200，必需字段齐、`records` 是数组 | §4.2 单条 |
| G1-12 | `GET /api/tickets/WO-999` → 404 + `NOT_FOUND`（嵌套信封） | §4.5 |
| G1-13 | 不传 `sort` 时顺序 = 自算的 `priority` 秩 + `id` 升序 | **F7** |
| G1-14 | `sort=id_asc` 顺序 = id 升序 | F7 分支 |
| G1-15 | `sort=created_desc` 前 20 条 `createdAt` 解析成时间后单调不增（同值按 id 升序） | **F7** |
| G1-16 | 非法 `sort=zzz` → 422 | §4.2 |
| G1-17 | `page=-1` → 422 + `VALIDATION_FAILED` | §4.2 负页码不接受 |
| G1-18 | `size=0` → 422 + `VALIDATION_FAILED` | §4.2 `1..20` |
| G1-19 | 不支持的请求走统一信封：`DELETE /api/tickets/WO-xxx` → 405 `METHOD_NOT_ALLOWED`；`POST /api/tickets/WO-xxx/nope` → 404 `NOT_FOUND` | §4.5（见 §5 偏差说明） |
| G1-20 | 畸形 JSON（`{oops`）→ 400 `BAD_REQUEST` 信封，且不产生留痕 | §4.5 |

### G2 回归（8 条，权重 14）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G2-01 | `/api/stats` 的 `total == 40` | §4.3 |
| G2-02 | `byStatus` = 自算分桶（open 14 / assigned 12 / working 7 / done 7） | §4.3 |
| G2-03 | `byStatus` 各桶之和 == `total` | 统计自洽 |
| G2-04 | `byPriority` = 自算分桶（high 8 / medium 16 / low 16）且之和 == 40 | §4.3 |
| G2-05 | `unassigned` == 全量里 `assignee` 为空的条数（14） | §4.3 |
| G2-06 | `completionRate == round(done/total, 3)`（0.175），`done` **从扫页数据集自己数**，不是 `done/(已派单及以后)`（0.269） | **F7** |
| G2-07 | 列表项字段集合：必需 9 字段齐，且**不含** `records` | §4.2 字段契约 |
| G2-08 | 种子非 open 工单的 `records` 元素形状 `{id,action,value,at}`、至少 1 条、`at` 能用 ISO-8601 解析 | §4.4 |

### G3 跨端（10 条，权重 24）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G3-01 | 1280×800：`scrollWidth <= innerWidth <= 1280` | AC「跨端」 |
| G3-02 | 1280×800：工具栏 4 个按钮**可见 + 中心点 `elementFromPoint` 命中自身 + 整块在视口内** | F2 桌面基线 |
| G3-03 | 1280×800：统计卡与详情栏 `is_visible()` 且宽高 > 0 | 桌面三栏仍在 |
| G3-04 | `meta[name=viewport]` 的 `width` 项**恰好**是 `device-width`（正则整词匹配，且只允许出现一个 `width`） | **F1** |
| G3-05 | 375×667：`scrollWidth <= innerWidth <= 375` | **F1** |
| G3-06 | 375×667：4 个按钮可见 + 命中测试 + 都在视口内（允许换行） | **F2** |
| G3-07 | 375×667：统计卡 `bounding_box().right <= 376` | F1 连带 |
| G3-08 | 375×667：上一页/下一页 `is_visible()` 且在视口内 | F1 连带 |
| G3-09 | 375×667：**单列堆叠**——详情面板 `y >= 统计卡 bottom - 1` 且宽度占满整列（不并排、不重叠） | 断点语义 |
| G3-10 | 1280×800：长标题真折行——`scrollWidth <= clientWidth + 1`、不越过行右边、**且 `text-overflow` 不是 `ellipsis`** | **F3** |

### G4 交互与性能（12 条，权重 16）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G4-01 | 首屏 `performance.timing`：DOMContentLoaded − navigationStart < 2000ms | §4.7 运行契约 |
| G4-02 | 首屏行数 == 6（`PAGE_SIZE`） | §4.6 |
| G4-03 | 首屏行序 == REST `sort=priority_desc&page=0&size=6` | **F4** |
| G4-04 | 分页信息同时匹配 `共 40 条` 与 `1 / 7`（数字来自 REST 的 `total`/`totalPages`，正则匹配） | **F4** |
| G4-05 | 点「下一页」行序 == REST `page=1&size=6` | **F4** |
| G4-06 | 翻页后分页信息匹配 `2 / 7` | **F4** |
| G4-07 | 选「待派单」：行序 == REST `status=open&page=0&size=6`，状态列显示「待派单」 | 筛选联动 |
| G4-08 | 点「重置筛选」回到第 1 页且信息回 `1 / 7` | §4.7 |
| G4-09 | 点首行标题：`detail-title` == REST 该工单 `title` | 列表↔详情联动 |
| G4-10 | 点「只看待派单」「只看高优先级」：行集分别 == REST 同条件第一页（两条 `data-testid` 路径都真点到） | 快捷筛选 |
| G4-11 | 连点「下一页」到末页 `7 / 7`（行序 == REST 末页 4 条），再点「上一页」回落 `6 / 7` | 首末页边界 |
| G4-12 | `stats-rate` 显示值 == `/api/stats.completionRate` 按 1 位小数呈现（±0.05） | 统计↔UI 一致 |

### G5 错误映射（4 条，权重 12）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G5-01 | 路由 `#/tickets/WO-999` → `error-banner` 可见且含「404」 | **F6** + §4.7 深链 |
| G5-02 | 对**后端挑出的**已完成工单点「改派」（后端 409）→ 横幅含「409」 | **F6** |
| G5-03 | 对**后端挑出的**待派单工单、维修工编号留空点「改派」（后端 422）→ 横幅含「422」 | **F6** + §4.6 |
| G5-04 | 合法改派成功 → 详情状态变「已派单」且横幅消失 | 错误态可恢复 |

> G5-02/03 的工单编号不再写死 `WO-040`/`WO-001`，改成从 REST 按 `status` 现挑（种子改版不会失效）。

### G6 幂等与并发安全（10 条，权重 12）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G6-01 | 同 `Idempotency-Key` 同体重发改派两次：均 200，`records` 只 +1 | **F5** |
| G6-02 | 重放响应 == 首次响应（`assignee`、`records` 长度、`updatedAt` 一致） | **F5** |
| G6-03 | 同键异体 → 409 `IDEMPOTENCY_CONFLICT`，不覆盖首次结果 | **F5** |
| G6-04 | 不带该头连发两次 → 两条留痕（契约规定不去重） | §4.4 反向用例 |
| G6-05 | 状态流转（assigned→working）同键两次只 +1 条留痕 | **F5** |
| G6-06 | **真并发**：10 线程同时用同一 key 同体打改派，10 个响应全 200 且 `records` 只 +1 | §4.4 并发语义 |
| G6-07 | 状态流转接口同键异体 → 409 `IDEMPOTENCY_CONFLICT` | §4.4 并发语义 |
| G6-08 | 维修工编号非法格式（`X-1`）→ 422 `VALIDATION_FAILED` | §4.4 格式 `W-\d+` |
| G6-09 | assigned 工单直接改 done → 409 `INVALID_TRANSITION` | §4.4 状态机 |
| G6-10 | 已完成工单再改派 → 409 `TICKET_CLOSED` | §4.4 状态机 |

> G6-06 用 `ThreadPoolExecutor(10)` 真并发（不是"连发"）；为了让参考解真的满足这条，`TicketController.assign/changeStatus` 加了 `synchronized`（查重+落库原子），这是判据要求的实现，不是为测试让路。

## 4 变体矩阵期望（实测两轮表见 `RUN_LOG.md` §1，原始输出见 `evidence/`）

| target | 期望 | 期望红在哪组 | 本轮实测 |
| --- | --- | --- | --- |
| `02_starter` | **红** | G1/F7、G2/F7、G3/F1+F2+F3、G4/F4、G5/F6、G6/F5 | 38 passed / 26 failed，exit 1 |
| `03_reference` | 绿 | — | 64 passed / 0 failed，exit 0 |
| `variants/alt_1` | 绿 | —（StatsService + pagination.js 换写法） | 64 passed / 0 failed，exit 0 |
| `variants/alt_2` | 绿 | —（TicketQueryService + errors.js 换写法） | 64 passed / 0 failed，exit 0 |
| `variants/alt_3` | 绿 | —（layout.css 换 flex 三栏 + em 断点） | 64 passed / 0 failed，exit 0 |
| `mutants/m1_no_idempotency` | **红** | 只挂 G6（6 条） | 58 passed / 6 failed，exit 1 |
| `mutants/m2_no_breakpoints` | **红** | 只挂 G3（3 条） | 61 passed / 3 failed，exit 1 |

判定规则（AC4）：
- starter 必须红，且失败项必须落在 F1–F7 各自对应的组（上方"期望红在哪组"）——**不许**因为某组本来就没断言而"假红/假绿"；
- reference 与三个 variant 必须全绿（不同正确实现均通过）；
- 两个 mutant 必须红，且 m1 只红 G6、m2 只红 G3（单文件回退 → 单组变红，证明断言定位准确、互不污染）。

## 5 已知可能抖动项与偏差（如实声明，不做阈值迁就）

1. **G4-01（DCL < 2000ms）**：首次 `npm run build` 后冷启动 chromium、或宿主 IO 抖动时，本机实测值通常在 200–600ms（余量 ≥3×）。若在更慢的机器上红，先重跑一轮；不得因此放宽阈值。阈值出自 §4.7 运行契约。
2. **端口与进程回收**：验收器每次用随机空闲端口起 Spring Boot / `http.server`，`finally` 里 terminate；若进程被杀不干净会占用端口，表现为该组"后端未启动"，重跑即可（日志在 `--report` 目录）。
3. **构建需外网或本地缓存**：`mvn package` 走 Maven 中央仓 / `~/.m2` 缓存，`npm ci` 走 npm 仓 / `~/.npm` 缓存；完全断网且无缓存时，整包会记为构建失败（exit 2，64 条逐条记 failed）。
4. **playwright 浏览器版本**：本机为 `chromium-1259`；若 `chromium.launch()` 找不到默认版本，验收器自动用 `~/.cache/ms-playwright/chromium-*/chrome-linux/chrome` 回退；仍失败则 G3/G4/G5 逐条记 failed 并在输出写明原因。
5. **G1-19 的 405 不是用 `/nope` 触发的**：Spring 对"路径根本没有映射"的请求返回 **404 `NOT_FOUND`**（`NoResourceFoundException`），不是 405；405 只给"路径有映射但方法不对"。所以 G1-19 一条里断言两件事：`DELETE /api/tickets/WO-xxx` → 405 `METHOD_NOT_ALLOWED`（真的方法不支持），`POST /api/tickets/WO-xxx/nope` → 404 `NOT_FOUND`（未知子路径）。两种响应都必须是统一信封。
6. **G6-06 的并发稳定性**：10 线程同键在 reference（4 次）+ alt_1/alt_2/alt_3（各 2 次）共 10 轮里稳定为"全 200 + records +1"；若在极慢机器上出现 HTTP 超时（20s），会表现为该条红而非静默通过。
