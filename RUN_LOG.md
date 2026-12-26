# RUN_LOG — 19130 社区维修工单调度台·四态交付包（构建 / 验收 / 复核整改记录）

所有命令都在本机真跑；`evidence/` 下是原始 stdout/stderr（带 `exit` 与日期壳）。时间 = 本机（WSL，`+08:00`），2026-12-26。

## 1 全矩阵两轮（7 target × 2 轮 = 14 次真跑）

> 为让交付包干净，**整包复制到 `/tmp/t19130` 副本后在副本内构建与运行**（`mvn -q -DskipTests package` + `npm ci && npm run build`），
> 跑完删副本；`evidence/` 首行的 `target=/tmp/t19130/...` 与 `# cmd` 就是这次副本运行的真路径。

| target | 期望 | 第一轮 | 第二轮 | exit | 红在哪 |
| --- | --- | --- | --- | --- | --- |
| `02_starter` | 红 | 38 passed / 26 failed | 38 passed / 26 failed | 1 | G1-13/15、G2-06（F7）、G3-04/05/06/08/09/10（F1/F2/F3）、G4-03/04/06/07/08/09/10/11（F4）、G5-01/02/03（F6）、G6-01/02/03/05/06/07（F5） |
| `03_reference` | 绿 | 64 / 0 | 64 / 0 | 0 | — |
| `variants/alt_1` | 绿 | 64 / 0 | 64 / 0 | 0 | — |
| `variants/alt_2` | 绿 | 64 / 0 | 64 / 0 | 0 | — |
| `variants/alt_3` | 绿 | 64 / 0 | 64 / 0 | 0 | — |
| `mutants/m1_no_idempotency` | 红 | 58 / 6 | 58 / 6 | 1 | G6-01/02/03/05/06/07（只把 `IdempotencyService` 回退成 starter 版） |
| `mutants/m2_no_breakpoints` | 红 | 61 / 3 | 61 / 3 | 1 | G3-05/08/09（只把 `layout.css` 回退成 starter 版） |

- 两轮**逐条编号一致**（14 份 evidence 都是 `expected=64 recorded=64`），说明结果不是偶然。
- 空白/缺项会被抓：每份输出都有 `expected=N recorded=M`，漏跑任何一条就直接 `exit 1`（见 §7 S6）。

## 2 断言分布（64 条，权重合计 100，详见 `04_verifier/rubric.md`）

| 组 | 主题 | 条数 | 权重 | 每条 | 覆盖缺陷 |
| --- | --- | --- | --- | --- | --- |
| G1 | 功能：分页 / 筛选 / 排序 + REST 负向与信封 | 20 | 22 | 1.1 | F4（API 侧）、F7 |
| G2 | 统计与既有行为回归 | 8 | 14 | 1.75 | F7 |
| G3 | 跨端：两档视口几何 | 10 | 24 | 2.4 | F1、F2、F3 |
| G4 | 交互、筛选按钮、末页翻页、首屏性能 | 12 | 16 | 1.333 | F4（UI 侧） |
| G5 | 错误映射与深链 | 4 | 12 | 3.0 | F6 |
| G6 | 幂等与并发安全 | 10 | 12 | 1.2 | F5 |
| 合计 | — | **64** | **100** | — | F1–F7 |

> 总数不是手写常量：编号清单 `G1_IDS…G6_IDS` 是唯一真源，`verifier.py` 里 `TOTAL_CHECKS = len(ALL_IDS) = 64`；
> `verifier_api.COUNTS` / `verifier_ui.COUNTS` 同步导出分组件条数（G1 20 / G2 8 / G6 10 / G3 10 / G4 12 / G5 4）。

## 3 本轮改了什么（对照 `FIX_19130_review.md`，逐条见 §7）

- 需求侧：`01_requirement/需求说明.md` 补 §4.7 运行契约（health `ok`、hash 深链与 404 横幅、重置/改条件回第 1 页、首屏 DOMContentLoaded < 2000ms 阈值与量法、`--no-build` 端口来源），§4.2 补 `size` 回显语义，§4.4 补同键并发语义，§4.6 补「btn-assign 不得禁用/隐藏」，§3 F3 补「不许 `text-overflow: ellipsis`」。
- 断言侧：51 → **64** 条（新增 G1-17/18/19/20、G3-09、G4-10/11/12、G6-06/07/08/09/10），G3-10 加 `ellipsis` 判据，G3-02/06 改 `elementFromPoint` 命中测试。
- 目标侧：新增 `variants/alt_3`（布局侧换实现：flex 三栏 + `em` 断点，64/64 绿）；`TicketController` 两个写方法加 `synchronized` 使"查重+落库"原子、`/api/health` 补 `ok: true`（同步到 starter / alt_1 / alt_2 / m1 / m2 / alt_3 全部 7 份）。
- 工具链：`--no-build` 复用 `dist/assets/*.js` 注入的端口；构建失败时逐条记 64 条失败（不再出现空 rows）；`summary()` 打 `expected/recorded` 并列缺项编号；`detail` 行内保留全文（≤1500 字）、打印截 200 字。

## 4 过程中遇到的问题与处置（如实记录）

1. **H2 2.x 保留字**：`history` 表列名 `value` 建表报语法错。处置：列名改 `act` / `rec_value` / `rec_at`，对外 JSON 字段名仍是 `action` / `value` / `at`。
2. **F3 一度测不出来**：`.table { overflow: hidden }` 把溢出长标题裁掉，1280 下 `scrollWidth` 不增长。处置：去掉 `overflow: hidden`，并直接量标题单元格 `scrollWidth <= clientWidth` 与右边界（现 G3-10）。
3. **F4 的 `pageCount` 缺陷一度不可达**：`App.vue` 原先优先用后端 `totalPages`，`Math.floor` 的错被盖住。处置：总页数改由前端 `pagination.js` 算，starter 才暴露 `1 / 6 页`（G4-04/06 现红）。
4. **viewport `width=1280` 会把 `innerWidth` 变成 1280**：只比 `scrollWidth <= innerWidth` 会误判"没溢出"。处置：G3-01/G3-05 同时断言 `innerWidth <= 视口宽 + 1`。
5. **`pkill -f dispatch-desk.jar` 会杀掉自己的 shell**（模式自匹配）。处置：验收器用 `Popen.terminate()`，不 `pkill`。
6. **幂等不是并发的**：参考解原来"先查后写"，10 线程同键会落多条。处置：`assign`/`changeStatus` 加 `synchronized`（查重+落库原子），G6-06 才敢断言"10 线程同键只 +1 且全 200"；m1（幂等回退）在此条必红。
7. **`POST /api/tickets/{id}/nope` 实际是 404 不是 405**（Spring 的 `NoResourceFoundException`）。处置见 §7.2 偏差 1。

## 5 交包前清理与自校验

- 删除 `target/`、`node_modules/`、`dist/`、`__pycache__/`、`*.log`；`.gitignore` 已列全。
- `source-manifest.json`：逐文件 `path / role / bytes / sha256`，带 `file_count` 与 `total_bytes`（本轮重算，新增 `variants/alt_3` 与 `evidence/verifier_alt3.txt`）。
- `python3 verify_sources.py`：核对清单↔磁盘（元数据 / 字节 / sha256 / 漏登记 / 排除目录残留），输出 `MANIFEST OK`、exit 0；原始输出落 `evidence/verify_sources.txt`。
- 交包体量：**270 个文件、865233 字节（≈0.83MB；`du` 的 2.x M 是 4K 块对齐）**，低于 3MB 上限。

## 6 复跑命令（七条，逐条真跑）

```bash
cd /home/ubuntuuser/work/b5/won/19130/pkg/04_verifier
python3 verifier.py --target ../02_starter              ; echo "exit=$?"   # 38 passed / 26 failed, exit 1
python3 verifier.py --target ../03_reference            ; echo "exit=$?"   # 64 passed / 0 failed,  exit 0
python3 verifier.py --target ../variants/alt_1          ; echo "exit=$?"   # 64 passed / 0 failed,  exit 0
python3 verifier.py --target ../variants/alt_2          ; echo "exit=$?"   # 64 passed / 0 failed,  exit 0
python3 verifier.py --target ../variants/alt_3          ; echo "exit=$?"   # 64 passed / 0 failed,  exit 0
python3 verifier.py --target ../mutants/m1_no_idempotency ; echo "exit=$?" # 58 passed / 6 failed,  exit 1
python3 verifier.py --target ../mutants/m2_no_breakpoints ; echo "exit=$?" # 61 passed / 3 failed,  exit 1
```

> 复跑会在 target 内重新生成 `target/`、`node_modules/`、`dist/`。**再次交包前务必清掉这三类目录**（`verify_sources.py` 会一眼报出来）。

## 7 独立复核意见逐条整改对照（4 阻断 + 10 重要 + 7 建议 = 21 条）

### 7.1 逐条落地

| # | 复核意见 | 处置 | 落在哪 |
| --- | --- | --- | --- |
| B1 | `/api/health` 契约无出处 | §4.7 写 `200 + {"ok":true,…,"ticketCount":40}`；G1-01 增 `ok is True`；后端 health 补 `ok:true` | 需求 §4.7；G1-01；`TicketController.health` |
| B2 | hash 深链 `#/tickets/{id}` 无出处 | §4.7 写深链契约 + 不存在时出 `error-banner` 含 404（G5-01/02/03 的判据来源） | 需求 §4.7；G5-01/02/03 |
| B3 | "重置筛选回第 1 页"无出处 | §4.6 与 §4.7 都写明：重置清空筛选回第 1 页、条件改动回第 1 页 | 需求 §4.6/§4.7；G4-04/06/08 |
| B4 | `TOTAL_CHECKS=50` 硬编码 | 改由编号清单算出：`G*_IDS` → `len(ALL_IDS)=64`；summary 打 `expected/recorded` 并对账 | `verifier.py`；`verifier_api/verifier_ui.py` |
| I1 | G2-06 拿 `/api/stats` 自证 | 期望值改从 `sweep` 数据集独立数 `status=done` 条数再算比率 | G2-06 |
| I2 | 组名写"并发"却没有并发断言 | 新增 G6-06（10 线程同键同体：全 200 且 `records` 只 +1）、G6-07（status 同键异体 → 409 `IDEMPOTENCY_CONFLICT`）；后端写方法 `synchronized`；§4.4 写并发语义 | G6-06/07；`TicketController`；需求 §4.4 |
| I3 | REST 负向偏少 | 新增 G1-17（`page=-1`→422）、G1-18（`size=0`→422）、G6-08（`assignee=X-1`→422）、G6-09（assigned→done→409 `INVALID_TRANSITION`）、G6-10（done 单改派→409 `TICKET_CLOSED`） | 同上 5 条 |
| I4 | `_btn_boxes` 只看 `is_visible`，被 `overflow:hidden` 骗 | 改 `elementFromPoint` 命中测试（中心点必须打到按钮自身/子节点）+ 整块落在视口内 + 宽高>0 | G3-02/06（`HIT_JS`） |
| I5 | 缺单列堆叠断言 / 缺第二个等价变体 / 允许 ellipsis 蒙混 | 新增 G3-09（375 下详情面板在统计卡下方且同宽）；新增 `variants/alt_3`（flex + em 断点，64/64 绿）；G3-10 增 `textOverflow == ellipsis` 判失败，需求 §3 F3 同步写明 | G3-09/10；`variants/alt_3`；需求 §3 |
| I6 | 首屏 DOMContentLoaded 2000ms 无出处 | §4.7 写明阈值、量法（`performance.timing.domContentLoadedEventEnd`）与视口 | 需求 §4.7；G4-01 |
| I7 | "前端不得禁用按钮"无出处 | §4.6 写明 `btn-assign` 任何状态不得禁用/隐藏，错误经 `error-banner` 现后端状态码 | 需求 §4.6；G5-02/03 |
| I8 | 有 testid 路径没被断言覆盖 | 新增 G4-10（`btn-open-only`/`btn-high-only` 真点，行序与 REST 同条件首页对拍）、G4-11（翻到 `7 / 7` 末页 4 条 + 上一页回 `6 / 7`）、G4-12（`stats-rate` 文本数值 == `/api/stats.completionRate×100` 一位小数） | G4-10/11/12 |
| I9 | `--no-build` 时端口写死 | `dist_api_port()` 从 `dist/assets/*.js` 回读注入的 `http://127.0.0.1:<port>`；取不到就报错 exit 2，不猜 | `verifier.py` |
| I10 | G5 硬编码 `WO-040`/`WO-001` | 改 `pick(status)`：按状态从 REST 现取（done / open），数据集改版也不失效 | G5-02/03/04 |
| S1 | `size` 回显未写进契约 | §4.2 写明"实际生效值"；G1-09 改名为"截断到 20 且回显 20" | 需求 §4.2；G1-09 |
| S2 | G3-04 正则太松（`in` 子串） | 拆逗号 + `^width\s*=\s*device-width$` 严格匹配，且 `width=` 只能出现一次 | G3-04 |
| S3 | G1-15 时间戳按字符串比 | 改 `datetime.fromisoformat`（去 `Z`）比较，非降序 || 序列化并列判定 | G1-15 |
| S4 | 文案断言用子串易脆 | `wait_re` 正则 + 条数由 REST `total`/`totalPages` 算出后拼进正则（G4-04/06/08） | `helpers.wait_re`；G4-04/06/08 |
| S5 | 缺 405/400 信封断言；`records.at` 未校 ISO；G3 编号跳号 | 新增 G1-19（不支持的请求走统一信封）、G1-20（畸形 JSON → 400 信封）；G2-08 增 `records[].at` ISO 可解析；G3 编号按出现顺序重排无空号（375 组保持 05/06/07/08） | G1-19/20、G2-08、G3 全组 |
| S6 | summary 不报 expected/recorded；构建失败 rows 空 | summary 增 `expected=N recorded=M` + 缺项/多余编号清单；构建失败按 64 条逐条记失败并 `exit 2` | `helpers.Recorder`；`verifier.py` |
| S7 | `detail` 硬截断 300 字也影响 `--json` | `rows` 保留完整 detail（≤1500 字），只在终端打印截 200 字；列表类详情走 `short()`（前 6 条 + 总数） | `helpers.Recorder` / `helpers.short` |

### 7.2 两处有意"不照字面改"（理由）

1. **`POST /api/tickets/{id}/nope` 是 404 不是 405**：Spring 对未匹配子路径抛 `NoResourceFoundException` → 统一信封 `404 NOT_FOUND`（这正是它该有的语义）；
   405 的契约改由真正"方法不支持"的请求触发：`DELETE /api/tickets/WO-001`（该路径只有 GET）→ `405 METHOD_NOT_ALLOWED`。
   两条都断言进**同一条 G1-19**（既验 405 信封，也验未知子路径 404 信封且带 `error` 体），所以断言总数仍是 64。
2. **G3 编号**：I4 要求保留 375 组的 05/06/08，S5 要求重排不留空号 → 最终 375 组 = 05/06/07/08，原"长标题"项顺延为 G3-10，新增的堆叠项为 G3-09（两者都在 1280 与 375 两档真量）。

## 8 存疑与声明

- `evidence/` 是原始 stdout/stderr 未删改；每份首尾的 `# target/# cmd/# date -Is/# exit` 是跑完后统一加的壳，日期取自该轮 `build_backend.log`（起）与输出文件（止）的 mtime。
- 未做的事：没有 `git push`、没有调用 `clawhunt.store` 任何 API、没有提交 solution、没有改动只读目录 `clawhunt-bid-playbook` 与 `won/19130/repo`。
- 单目标构建耗时（本机，Maven 与 npm 缓存已热）：reference ≈18s，starter ≈110s（首次拉依赖），m1/m2 ≈20s，alt ≈20s/轮。
- G6-06 是真并发（10 线程 `ThreadPoolExecutor`）：reference 与三个 alt 合计 **10 轮**（含预跑）都是"只 +1 条留痕、全部 200"，没有退化成"连发"；m1（幂等回退）在该条必红。

### 7.3 提交后补记（2026-12-26 21:55，第一版提交后发现的 3 处）

- `LICENSE` 缺失：正文与 `README.md` 都声明 MIT，但仓库根无许可正文 → 补 MIT 全文（`LICENSE`，1080 B），登记进 `source-manifest.json`（file_count 270 → 271）。
- `verify_sources.py` 未排除 `.git/`：在 git 工作副本里跑会报「漏登记 `.git/...`」与「残留构建/缓存目录：.git/」，而验收人正是 clone 下来跑 → 已把 `.git` 加进 `EVIDENCE_DIRS`（遍历与残留两处），`excluded` 列表同步加 `.git`。
- `pkg/04_verifier/__pycache__/` 残留（本机跑校验时生成）→ 已清；`pkg` 与 `repo` 两侧 `verify_sources.py --quiet` 均为 `MANIFEST OK`（exit 0，271 件 / 866,326 B）。
