# 验收 rubric（04_verifier）

单一入口：`python3 04_verifier/verifier.py --target <target>`
输出末行 `N passed / M failed`；**全绿 exit 0，任一失败 exit 1**。共 51 条断言。

## 1 分组权重（满分 100）

| 组 | 主题 | 断言数 | 组权重 | 单条分值 | 覆盖缺陷 |
| --- | --- | --- | --- | --- | --- |
| G1 | 功能：分页 / 筛选 / 排序 | 16 | 24 | 1.5 | F4（API 侧）、F7 排序 |
| G2 | 统计与既有行为回归 | 8 | 16 | 2.0 | F7 统计口径 |
| G3 | 跨端：两视口几何 | 9 | 20 | 2.22 | F1、F2、F3 |
| G4 | 交互与首屏性能 | 9 | 18 | 2.0 | F4（UI 侧） |
| G5 | 错误映射 | 4 | 10 | 2.5 | F6 |
| G6 | 写操作幂等 | 5 | 12 | 2.4 | F5 |
| — | **合计** | **51** | **100** | — | F1–F7 全覆盖 |

计分：`得分 = Σ(通过断言的单条分值)`，组内等权；`verifier.py` 只判通过/失败，不做加权输出，分数由本表换算。

## 2 分组设计依据（对应 AC3「独立设计复核」）

- 判据只取**外部可观察量**：REST 响应 JSON、DOM 的 `data-testid`、元素 `bounding_box()`/`is_visible()`、`document.documentElement.scrollWidth`、`performance.timing`。**不读**任何内部私有函数名、不读源码文本、不比对构建产物字符串 → 保证 `variants`（换实现）仍绿。
- 期望值优先**现场自证**：先全量扫页拿到 40 条真实数据，再按契约算出期望（默认排序序列、分桶计数、完成率），不把 14/12/7/7、8/16/16 写死进断言（写死的只有 40 条总量这一"种子契约"与 3 位小数口径）。
- 每个写操作组用**全新后端进程**（H2 内存库重建），组间不串状态；G1/G2 只读，共用一个进程。
- 每条断言独立 try/except 与超时，单条失败不炸整组；后端起不来或浏览器起不来时，相关断言**逐条记为 failed 并写明原因**，不静默跳过。

## 3 逐条判据

### G1 功能（16 条，权重 24）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G1-01 | `GET /api/health` 200，`ticketCount == 40` | 种子数据契约 |
| G1-02 | 默认 `page=0 / size=10 / total=40 / totalPages=4`，`items` 10 条 | §4.2 默认值 |
| G1-03 | `page=3` 返回 10 条且与 0–2 页无交集 | 分页切片无重复 |
| G1-04 | 四页扫完 40 条、40 个唯一 id、形如 `WO-\d{3}` | 数据集合完整性 |
| G1-05 | `status=open` 过滤后每条都是 open，且 `total` 等于自算值（14） | 过滤正确性 |
| G1-06 | `category=plumbing` 同理 | 过滤正确性 |
| G1-07 | 组合过滤结果是两个单条件结果的交集子集 | 过滤可组合 |
| G1-08 | 非法 `status=zzz` → 422 + `error.code=VALIDATION_FAILED` | §4.2 / §4.5 |
| G1-09 | `size=99` 被截断到 20 | §4.2 上限 |
| G1-10 | `page=99` → 200 + `items` 空 + `total` 仍 40 | §4.2 越界 |
| G1-11 | `GET /api/tickets/WO-003` 200，必需字段齐、`records` 是数组 | §4.2 单条 |
| G1-12 | `GET /api/tickets/WO-999` → 404 + `NOT_FOUND`（嵌套信封） | §4.5 |
| G1-13 | 不传 `sort` 时顺序 = 自算的 `priority` 秩 + `id` 升序 | **F7** |
| G1-14 | `sort=id_asc` 顺序 = id 升序 | F7 分支 |
| G1-15 | `sort=created_desc` 前 20 条的 `createdAt` 单调不增（倒序，同值按 id 升序） | **F7** |
| G1-16 | 非法 `sort=zzz` → 422 | §4.2 |

### G2 回归（8 条，权重 16）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G2-01 | `/api/stats` 的 `total == 40` | §4.3 |
| G2-02 | `byStatus` = 自算分桶（open 14 / assigned 12 / working 7 / done 7） | §4.3 |
| G2-03 | `byStatus` 各桶之和 == `total` | 统计自洽 |
| G2-04 | `byPriority` = 自算分桶（high 8 / medium 16 / low 16）且之和 == 40 | §4.3 |
| G2-05 | `unassigned` == 全量里 `assignee` 为空的条数（14） | §4.3 |
| G2-06 | `completionRate == round(done/total, 3)`（0.175），不是 `done/(已派单及以后)`（0.269） | **F7** |
| G2-07 | 列表项字段集合：必需 9 字段齐，且**不含** `records` | §4.2 字段契约 |
| G2-08 | 种子非 open 工单的 `records` 元素形状 `{id,action,value,at}` 且至少 1 条 | §4.4 |

### G3 跨端（9 条，权重 20）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G3-01 | 1280×800：`scrollWidth <= innerWidth <= 1280` | AC「跨端」 |
| G3-02 | 1280×800：工具栏 4 个按钮 `is_visible()` 且 `bounding_box()` 在视口内 | F2 桌面基线 |
| G3-03 | 1280×800：统计卡与详情栏 `is_visible()` 且宽高 > 0 | 桌面三栏仍在 |
| G3-04 | `meta[name=viewport]` 含 `width=device-width` | **F1** |
| G3-05 | 375×667：`scrollWidth <= innerWidth <= 375` | **F1** |
| G3-06 | 375×667：4 个按钮 `is_visible()` 且在视口内（允许换行） | **F2** |
| G3-07 | 375×667：统计卡 `bounding_box().right <= 376` | F1 连带 |
| G3-08 | 375×667：上一页/下一页 `is_visible()` 且在视口内 | F1 连带 |
| G3-09 | 1280×800：每行标题 `scrollWidth <= clientWidth + 1` 且单元格右边不越过行右边 | **F3** |

### G4 交互与性能（9 条，权重 18）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G4-01 | 首屏 `performance.timing`：DOMContentLoaded − navigationStart < 2000ms | AC3「性能」 |
| G4-02 | 首屏行数 == 6（`PAGE_SIZE`） | §4.6 |
| G4-03 | 首屏行序 == REST `sort=priority_desc&page=0&size=6` | **F4** |
| G4-04 | 分页信息含「共 40 条」与「1 / 7」 | **F4** |
| G4-05 | 点「下一页」行序 == REST `page=1&size=6` | **F4** |
| G4-06 | 翻页后分页信息含「2 / 7」 | **F4** |
| G4-07 | 选「待派单」：行序 == REST `status=open&page=0&size=6`，状态列显示「待派单」 | 筛选联动 |
| G4-08 | 点「重置筛选」回到第 1 页且信息回「1 / 7」 | 交互一致性 |
| G4-09 | 点首行标题：`detail-title` == REST 该工单 `title` | 列表↔详情联动 |

### G5 错误映射（4 条，权重 10）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G5-01 | 路由 `#/tickets/WO-999` → `error-banner` 可见且含「404」 | **F6** |
| G5-02 | 对已完成工单点「改派」（后端 409）→ 横幅含「409」 | **F6** |
| G5-03 | 维修工编号留空点「改派」（后端 422）→ 横幅含「422」 | **F6** + §4.6 |
| G5-04 | 合法改派成功 → 详情状态变「已派单」且横幅消失 | 错误态可恢复 |

### G6 幂等（5 条，权重 12）

| 编号 | 判据 | 依据 |
| --- | --- | --- |
| G6-01 | 同 `Idempotency-Key` 同体重发改派两次：均 200，`records` 只 +1 | **F5** |
| G6-02 | 重放响应 == 首次响应（`assignee`、`records` 长度、`updatedAt` 一致） | **F5** |
| G6-03 | 同键异体 → 409 `IDEMPOTENCY_CONFLICT`，不覆盖首次结果 | **F5** |
| G6-04 | 不带该头连发两次 → 两条留痕（契约规定不去重） | §4.4 反向用例 |
| G6-05 | 状态流转（assigned→working）同键两次只 +1 条留痕 | **F5** |

## 4 变体矩阵期望（实测见 `RUN_LOG.md` §2b，原始输出见 `evidence/`）

| target | 期望 | 期望红在哪组 | 本轮实测 |
| --- | --- | --- | --- |
| `02_starter` | **红** | G1/F7、G2/F7、G3/F1+F2+F3、G4/F4、G5/F6、G6/F5 | 30 passed / 21 failed，exit 1 |
| `03_reference` | 绿 | — | 51 passed / 0 failed，exit 0 |
| `variants/alt_1` | 绿 | —（StatsService + pagination.js 换写法） | 51 passed / 0 failed，exit 0 |
| `variants/alt_2` | 绿 | —（TicketQueryService + errors.js 换写法） | 51 passed / 0 failed，exit 0 |
| `mutants/m1_no_idempotency` | **红** | 只挂 G6（4 条） | 47 passed / 4 failed，exit 1 |
| `mutants/m2_no_breakpoints` | **红** | 只挂 G3（2 条） | 49 passed / 2 failed，exit 1 |

判定规则（AC4）：
- starter 必须红，且失败项必须落在 F1–F7 各自对应的组（上方"期望红在哪组"）——**不许**因为某组本来就没断言而"假红/假绿"；
- reference 与两个 variant 必须全绿（不同正确实现均通过）；
- 两个 mutant 必须红，且 m1 只红 G6、m2 只红 G3（单文件回退 → 单组变红，证明断言定位准确、互不污染）。

## 5 已知可能抖动项（如实声明，不做阈值迁就）

1. **G4-01（DCL < 2000ms）**：首次 `npm run build` 后冷启动 chromium、或宿主 IO 抖动时，本机实测值通常在 200–600ms（余量 ≥3×）。若在更慢的机器上红，先重跑一轮；不得因此放宽阈值。
2. **端口与进程回收**：验收器每次用随机空闲端口起 Spring Boot / `http.server`，`finally` 里 terminate；若进程被杀不干净会占用端口，表现为该组"后端未启动"，重跑即可（日志在 `--report` 目录）。
3. **构建需外网或本地缓存**：`mvn package` 走 Maven 中央仓 / `~/.m2` 缓存，`npm ci` 走 npm 仓 / `~/.npm` 缓存；完全断网且无缓存时，整包会记为构建失败（exit 1），这不是被测工程的缺陷。
4. **playwright 浏览器版本**：本机为 `chromium-1259`；若 `chromium.launch()` 找不到默认版本，验收器自动用 `~/.cache/ms-playwright/chromium-*/chrome-linux/chrome` 回退；仍失败则 G3/G4/G5 逐条记 failed 并在输出写明原因。
