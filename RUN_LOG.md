# RUN_LOG — 19130 交付包构建与验收记录

## 1 环境（实测，非声明）

| 项 | 值 |
| --- | --- |
| 主机 | WSL2 Ubuntu（Windows 宿主），工作目录 `/home/ubuntuuser` |
| JDK | OpenJDK 17（`java -version` 通过） |
| Maven | 3.9.x，`~/.m2` 已缓存 Spring Boot 3.3.5 / H2 2.2.224；构建命令 `mvn -q -DskipTests package`（**不加 `-o`**） |
| Node / npm | Node v22.x，npm 10.x（`npm ci` 走 `~/.npm` 缓存） |
| Python | 3.13，已装 `playwright`；chromium 在 `~/.cache/ms-playwright/chromium-1259` |
| 日期 | 2026-12-26（第一轮 20:09:19→20:11:37，第二轮 20:11:37→20:13:54，+08:00） |

## 2 构建过程（按时间顺序）

| 步 | 做了什么 | 结果 |
| --- | --- | --- |
| 1 | 读交付卡 `BRIEF_19130_no1.md`，第 2 节点名母版 `已投交付/19135_图书室借阅预约与到店取书站_四态版/` | 定范式：四态 + 2 变体 + 2 突变体 + evidence + manifest/verify_sources |
| 2 | 写 `03_reference/backend`（Spring Boot 3.3.5 + H2 内存库 + 40 条合成种子：14 open / 12 assigned / 7 working / 7 done） | `mvn -q -DskipTests package` → `target/dispatch-desk.jar`；`/api/health`、`/api/stats`、`/api/tickets` 冒烟通过 |
| 3 | 写 `03_reference/frontend`（Vue 3 + Vite，三栏：统计+筛选 / 列表 / 详情） | `npm install` 生成 `package-lock.json`，`npm run build` → `dist/` 通过 |
| 4 | 写 `04_verifier`（`verifier.py` 入口 + `helpers.py`/`verifier_api.py`/`verifier_ui.py` + `rubric.md`，51 条断言） | 对 `03_reference` 首跑即 51/0 |
| 5 | 由 `03_reference` 反向做出 `02_starter`（逐个把 F1–F7 的 7 个文件打回缺陷版） | starter 首跑 30/21 |
| 6 | 做 `mutants/m1_no_idempotency`（回退 `IdempotencyService.java`）、`mutants/m2_no_breakpoints`（回退 `layout.css`） | 分别 47/4（只 G6）、49/2（只 G3） |
| 7 | 做 `variants/alt_1`（`StatsService.java` + `pagination.js` 换写法）、`variants/alt_2`（`TicketQueryService.java` + `errors.js` 换写法） | 各 51/0 |
| 8 | 六目标 × 两轮真跑，原始输出落 `evidence/`（`verifier_*.txt` 与 `round2/verifier_*.txt`，每份带 `date -Is` 与 `exit N`） | 见 §2b |
| 9 | 清构建产物（`target/`、`node_modules/`、`dist/`、`__pycache__/`），生成 `source-manifest.json`，跑 `verify_sources.py` | 见 §5 |

## 2b 四态表（六目标 × 两轮，本机真跑，原始输出在 `evidence/`）

| target | 期望 | 第一轮 | 第二轮 | exit | 分组归因（红在哪组） | 原始输出 |
| --- | --- | --- | --- | --- | --- | --- |
| `02_starter` | **红** | 30 passed / 21 failed | 30 / 21 | 1 | G1：G1-13、G1-15（F7 排序）· G2：G2-06（F7 统计）· G3：G3-04、G3-05、G3-08（F1）、G3-06（F2）、G3-09（F3）· G4：G4-03/04/06/07/08/09（F4）· G5：G5-01/02/03（F6）· G6：G6-01/02/03/05（F5） | `evidence/verifier_starter.txt`、`round2/verifier_starter.txt` |
| `03_reference` | **绿** | 51 passed / 0 failed | 51 / 0 | 0 | — | `evidence/verifier_reference.txt`、`round2/verifier_reference.txt` |
| `variants/alt_1` | **绿** | 51 passed / 0 failed | 51 / 0 | 0 | —（换实现：StatsService 用 Stream+BigDecimal；pagination 用 while 累加） | `evidence/verifier_alt1.txt`、`round2/verifier_alt1.txt` |
| `variants/alt_2` | **绿** | 51 passed / 0 failed | 51 / 0 | 0 | —（换实现：TicketQueryService 用 Arrays.sort+秩表；errors.js 换整套文案） | `evidence/verifier_alt2.txt`、`round2/verifier_alt2.txt` |
| `mutants/m1_no_idempotency` | **红** | 47 passed / 4 failed | 47 / 4 | 1 | 只挂 G6：G6-01、G6-02、G6-03、G6-05（F5 幂等） | `evidence/verifier_m1.txt`、`round2/verifier_m1.txt` |
| `mutants/m2_no_breakpoints` | **红** | 49 passed / 2 failed | 49 / 2 | 1 | 只挂 G3：G3-05（375 宽 scrollWidth≈1148）、G3-08（375 宽翻页按钮出视口） | `evidence/verifier_m2.txt`、`round2/verifier_m2.txt` |

各 target 单轮耗时（由 evidence 内 `date -Is` 两行相减）：`02_starter` 60s（冷构建）、其余 15–16s（缓存命中）。整矩阵一轮约 138s。

结论：
- **两轮 12 次运行结果逐条一致**（`N passed / M failed` 与 exit 码完全相同），无 flaky。
- starter 的 21 条失败**覆盖 F1–F7 七条缺陷**，无"某组根本没断言"的假绿；组内失败项与 `03_reference/CHANGES.md` 的映射表一一对应。
- 两个 mutant 各自只让**一个组**变红（m1→G6，m2→G3），说明断言定位准确、组间互不污染。

## 3 断言分布（51 条，权重见 `04_verifier/rubric.md`）

| 组 | 主题 | 条数 | 权重 | 覆盖缺陷 |
| --- | --- | --- | --- | --- |
| G1 | 功能：分页 / 筛选 / 排序 | 16 | 24 | F4（API 侧）、F7 |
| G2 | 统计与既有行为回归 | 8 | 16 | F7 |
| G3 | 跨端：两档视口几何 | 9 | 20 | F1、F2、F3 |
| G4 | 交互与首屏性能 | 9 | 18 | F4（UI 侧） |
| G5 | 错误映射 | 4 | 10 | F6 |
| G6 | 写操作幂等 | 5 | 12 | F5 |
| 合计 | — | **51** | **100** | F1–F7 |

> `verifier.py` 的执行顺序是 G1+G2（同一后端进程，只读）→ G6（新进程）→ G3/G4/G5（新进程 + 浏览器），
> 因此 evidence 里 G6 的行出现在 G3 之前；这是按"每组独立后端起停"的分组策略，不是漏组。

## 4 过程中遇到的问题与处置（如实记录）

1. **H2 2.x 保留字**：`history` 表的列名 `value`（以及 `action`/`at` 风险同类）在建表时报语法错误，进程起不来。
   处置：列名改为 `act` / `rec_value` / `rec_at`，`Database.java` 与 `TicketRepository.java` 同步改；对外 JSON 字段名仍是 `action` / `value` / `at`（契约不变）。
2. **F3 一度"测不出来"**：最初 `.table { overflow: hidden }` 把溢出的长标题裁掉了，导致 1280 宽下 `scrollWidth` 不增长，starter 的 F3 变成假绿。
   处置：① 去掉 `overflow: hidden`；② 新增 G3-09 直接量"标题单元格 `scrollWidth <= clientWidth`、且单元格右边不越过行右边"，不再依赖文档级滚动条。改完 starter 增红 G3-09。
3. **F4 的 `pageCount` 缺陷一度不可达**：`App.vue` 原来优先用后端返回的 `totalPages`，`Math.floor` 的错被后端正确值盖住了。
   处置：把总页数口径统一由前端 `pagination.js` 计算（后端 `totalPages` 仍在契约里，G1-02 继续校验），starter 的 `1 / 6 页` 才暴露出来。改完 starter 增红 G4-04、G4-06。
4. **viewport `width=1280` 会把 `innerWidth` 变成 1280**，单看 `scrollWidth <= innerWidth` 会误判"没溢出"。
   处置：G3-01/G3-05 同时断言 `innerWidth <= 视口宽 + 1`，让"写死 viewport 宽度"这个假修复被抓住。
5. **`pkill -f dispatch-desk.jar` 会杀掉自己的 shell**（命令行本身含该字符串，模式自匹配）。处置：改用 `pgrep`/更精确的匹配，验收器里用 `Popen.terminate()` 而非 `pkill`。

## 5 交包前清理与自校验

- 删除 `target/`、`node_modules/`、`dist/`、`__pycache__/`、`*.log`；`.gitignore` 已列全。
- `source-manifest.json`：逐文件 `path / role / bytes / sha256`，带 `file_count` 与 `total_bytes`。
- `python3 verify_sources.py`：核对清单↔磁盘（元数据 / 字节 / sha256 / 漏登记 / 排除目录残留），输出 `MANIFEST OK` 且 exit 0；原始输出已落 `evidence/verify_sources.txt`。
- 交包体量：**233 个文件、711,157 字节（≈0.71MB，apparent size 745K；`du` 显示 2.0M 是 4K 块对齐所致）**，远低于 3MB 上限。

## 6 复跑命令（六条，逐条真跑）

```bash
cd /home/ubuntuuser/work/b5/won/19130/pkg/04_verifier
python3 verifier.py --target ../02_starter              ; echo "exit=$?"   # 期望 30 passed / 21 failed, exit 1
python3 verifier.py --target ../03_reference            ; echo "exit=$?"   # 期望 51 passed / 0 failed,  exit 0
python3 verifier.py --target ../variants/alt_1           ; echo "exit=$?"  # 期望 51 passed / 0 failed,  exit 0
python3 verifier.py --target ../variants/alt_2           ; echo "exit=$?"  # 期望 51 passed / 0 failed,  exit 0
python3 verifier.py --target ../mutants/m1_no_idempotency; echo "exit=$?"  # 期望 47 passed / 4 failed,  exit 1
python3 verifier.py --target ../mutants/m2_no_breakpoints; echo "exit=$?"  # 期望 49 passed / 2 failed,  exit 1
```

> 复跑会重新在 target 内构建 `target/`、`node_modules/`、`dist/`。**再次交包前务必清掉这三类目录**（`verify_sources.py` 会因此失败，一眼可见）。

## 7 存疑与声明

- `evidence/` 里落的是**原始 stdout/stderr**（未做删改），每份首行是命令、`date -Is`，末行是 `exit N`；`round2/` 是同一批命令的第二轮。
- 未做的事：没有 `git push`、没有调用 `clawhunt.store` 任何 API、没有提交 solution、没有改动母版目录 `clawhunt-bid-playbook`。
- 端到端耗时 15–60s/目标依赖本机 Maven 与 npm 缓存；在无缓存机器上会更慢，但不影响断言结果。
