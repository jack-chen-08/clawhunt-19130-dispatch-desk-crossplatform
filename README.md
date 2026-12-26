# 19130 社区维修工单调度台（Vue 3 + Spring Boot · 跨端适配）四态交付包

一份**可直接真跑**的四态交付包：`02_starter`（带 F1–F7 缺陷）→ 做题人改成 `03_reference`（全绿）→
验收器 `04_verifier` 用 64 条断言判分；再用 `variants/`（换实现仍绿）与 `mutants/`（单文件回退必红）证明断言真的在量东西。

- 场景：物业维修班组的内网调度台。值班室电脑 1280×800 与维修工手机 375×667 **同一份前端代码**都要能用。
- 技术栈：前端 Vue 3 + Vite；后端 Spring Boot 3.3.5 + H2 内存库（自带 40 条**合成**脱敏工单）+ JDK 17；验收器 Python 3 + playwright。
- 判分口径：`python3 04_verifier/verifier.py --target <target>` → 末行 `N passed / M failed`，全绿 exit 0，任一失败 exit 1。

## 目录结构

```
pkg/
├── 01_requirement/需求说明.md          # 唯一任务说明：背景 + F1–F7 现象 + 契约 + data-testid 清单 + 复现命令
├── 02_starter/                         # 可编译可启动、带 7 个缺陷的完整工程（backend/ + frontend/）
├── 03_reference/                       # 参考解；CHANGES.md 逐条对 F1–F7
├── 04_verifier/
│   ├── verifier.py                     # 单一入口（--target / --report / --json）
│   ├── helpers.py                      # 端口/进程/HTTP/构建/浏览器启动
│   ├── verifier_api.py                 # G1 功能、G2 回归、G6 幂等（REST 侧）
│   ├── verifier_ui.py                  # G3 跨端、G4 交互与性能、G5 错误映射（浏览器侧）
│   └── rubric.md                       # 分组权重（满分 100）+ 逐条判据 + 变体矩阵期望
├── 05_license/                         # LICENSE（MIT）+ 来源说明.md（素材/依赖/协议）
├── mutants/
│   ├── m1_no_idempotency/              # = reference + 单文件回退 IdempotencyService（必红，只挂 G6）
│   └── m2_no_breakpoints/              # = reference + 单文件回退 layout.css（必红，只挂 G3）
├── variants/
│   ├── alt_1/                          # 换实现不换行为（StatsService + pagination.js）
│   ├── alt_2/                          # 换实现不换行为（TicketQueryService + errors.js）
│   └── alt_3/                          # 换实现不换行为（layout.css 换 flex 三栏 + em 断点）
├── evidence/                           # 七目标 × 两轮原始输出（verifier_*.txt + round2/）
├── README.md  RUN_LOG.md
├── source-manifest.json  verify_sources.py   # 全量文件清单（字节数 + sha256）与自校验脚本
└── .gitignore                          # node_modules/ target/ dist/ 等
```

## 快速开始

```bash
# 1) 验收一个 target（约 15–60 秒；构建产物落在 target 内，交包前要清）
cd 04_verifier && python3 verifier.py --target ../02_starter ; echo "exit=$?"

# 2) 七目标全矩阵（starter 红 / reference 绿 / alt 绿 / m 红）
python3 verifier.py --target ../03_reference
python3 verifier.py --target ../variants/alt_1
python3 verifier.py --target ../variants/alt_2
python3 verifier.py --target ../variants/alt_3
python3 verifier.py --target ../mutants/m1_no_idempotency
python3 verifier.py --target ../mutants/m2_no_breakpoints

# 3) 交包自校验：清单与磁盘是否一致
cd .. && python3 verify_sources.py
```

手工看现象：

```bash
cd 02_starter/backend && mvn -q -DskipTests package && java -jar target/dispatch-desk.jar --server.port=8080
cd 02_starter/frontend && npm ci && VITE_API_BASE=http://127.0.0.1:8080 npm run build \
  && python3 -m http.server 4173 --directory dist --bind 127.0.0.1
# 浏览器开 1280×800 与 375×667 两个视口，对照 01_requirement/需求说明.md §3
```

## 本机实测（2026-12-26，两轮完全吻合）

| target | 期望 | 第一轮 | 第二轮 | exit | 红在哪组 |
| --- | --- | --- | --- | --- | --- |
| `02_starter` | 红 | 38 passed / 26 failed | 38 / 26 | 1 | G1·G2（F7 排序/口径）、G3（F1/F2/F3）、G4（F4）、G5（F6）、G6（F5） |
| `03_reference` | 绿 | 64 passed / 0 failed | 64 / 0 | 0 | — |
| `variants/alt_1` | 绿 | 64 passed / 0 failed | 64 / 0 | 0 | — |
| `variants/alt_2` | 绿 | 64 passed / 0 failed | 64 / 0 | 0 | — |
| `variants/alt_3` | 绿 | 64 passed / 0 failed | 64 / 0 | 0 | — |
| `mutants/m1_no_idempotency` | 红 | 58 passed / 6 failed | 58 / 6 | 1 | 只挂 G6（G6-01/02/03/05/06/07） |
| `mutants/m2_no_breakpoints` | 红 | 61 passed / 3 failed | 61 / 3 | 1 | 只挂 G3（G3-05、G3-08、G3-09） |

原始输出：`evidence/verifier_*.txt`（第一轮）与 `evidence/round2/verifier_*.txt`（第二轮），每个文件头部带命令与 `date -Is`，尾部带 `exit N`。

## 对应五条验收标准

| AC | 要求 | 本包对应物 |
| --- | --- | --- |
| AC1 | starter 真跑必红，不止一个缺陷 | 26 条失败，覆盖 F1–F7 七条缺陷的全部对应组（见上表与 `03_reference/CHANGES.md`） |
| AC2 | reference 真跑必绿 | 64/64，exit 0 |
| AC3 | 验收器独立设计、断言有依据、有性能项 | `04_verifier/rubric.md`（100 分权重 + 逐条判据 + 解耦声明）；性能项 G4-01（DCL < 2000ms，阈值已写进需求 §4.7） |
| AC4 | 变体绿、突变体红 | `variants/alt_1`、`alt_2`、`alt_3` 分别换 2/2/1 个文件仍 64/64；两个 mutant 各换回 1 个文件，分别只挂 G6/G3 |
| AC5 | 交付物齐、可复现 | 本目录结构 + `RUN_LOG.md` §6 复跑命令 + `source-manifest.json`/`verify_sources.py` |

## 从 19135 参照包带过来的四条经验（已在本包落实）

1. **`--target` 一律给相对路径**（`../02_starter`、`../mutants/m1_no_idempotency`），绝对路径在某些壳层里会被参数解析吃掉。
2. **验收器会在 target 目录内构建**（Maven `target/`、npm `node_modules/` + `dist/`），所以**交包前必须清空**这三类目录，否则体积从几百 KB 涨到十几 MB。
3. **验收器自己的日志不要写进 target**：`--report <包外目录>` 指定即可，默认写当前工作目录下的 `verifier_logs/`（已进 `.gitignore`）。
4. **starter 红不等于"随便红"**：`RUN_LOG.md` §2b 要求把"每组红几条、哪个缺陷对哪条断言"对齐写清，避免某组根本没断言而假绿。

## 独立复核整改（2026-12-26）

独立复核提了 4 条阻断 + 10 条重要 + 7 条建议，逐条落实与偏差说明见 `RUN_LOG.md` §7（其中两条有意识地"不照字面改"并写明理由：`POST /api/tickets/{id}/nope` 在 Spring 里是 404 而非 405，405 契约改用 `DELETE /api/tickets/{id}` 触发，两种都断言进同一条 G1-19）。

## 许可

包内代码与文档：MIT（`05_license/LICENSE`）；依赖协议与素材来源见 `05_license/来源说明.md`。种子数据全部合成，无真实个人信息、无任何凭证。
