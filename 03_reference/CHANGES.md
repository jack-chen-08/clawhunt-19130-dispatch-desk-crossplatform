# CHANGES：03_reference 相对 02_starter 的逐条修复（F1–F7）

七个缺陷各占独立文件/独立函数，因此下面每条都能被 `mutants/` 单文件回退复现。
改动文件清单即 F 编号到文件的映射表，`verifier` 的失败项分组也按这张表对齐（G1/G2=F7、G3=F1/F2/F3、G4=F4、G5=F6、G6=F5）。

| 缺陷 | 改了哪个文件 | 改法（一句话） | 验收器上对应的失败项 |
| --- | --- | --- | --- |
| F1 断点缺失 | `frontend/index.html`、`frontend/src/styles/layout.css` | viewport 改成 `width=device-width, initial-scale=1`；`layout.css` 加 `@media (max-width: 900px)`，三栏变单列、表格行改单列、表头隐藏 | starter 上红 G3-04、G3-05、G3-08、G3-09；m2 只回退 `layout.css`，红 G3-05、G3-08、G3-09 |
| F2 小屏操作不可达 | `frontend/src/styles/toolbar.css` | 按钮组 `flex-wrap: wrap`（原来是 `nowrap` + `min-width:104px`），按钮 `flex: 1 1 auto; min-width: 0` | G3-06 |
| F3 长标题溢出 | `frontend/src/styles/typography.css` | `.ticket-title` 从 `white-space: nowrap; overflow: visible` 改为 `white-space: normal; overflow-wrap: anywhere`（标题在自己单元格内真折行，另外不许用 `text-overflow: ellipsis` 蒙） | G3-10 |
| F4 分页错位 | `frontend/src/lib/pagination.js` | `toApiPage` 补上 `-1`（1 基 → 0 基）；`pageCount` 从 `Math.floor` 改 `Math.ceil`（40/6 → 7 页，末页不再丢） | G4-03、G4-04、G4-06、G4-07、G4-08、G4-09、G4-10、G4-11 |
| F5 幂等缺失 | `backend/src/main/java/com/example/dispatch/service/IdempotencyService.java`（+ `TicketController.assign/changeStatus` 加 `synchronized`） | 从"空壳占位（lookup 永远未命中、store 空转）"改成真表：`ConcurrentHashMap<key, {fingerprint, 首次响应}>`；命中同指纹 → 原样重放；命中异指纹 → `409 IDEMPOTENCY_CONFLICT`；写方法加 `synchronized` 让"查重+落库"原子，同键并发也只生效一次 | G6-01、G6-02、G6-03、G6-05、G6-06、G6-07（m1 回退后就是这六条红） |
| F6 错误态缺失 | `frontend/src/lib/errors.js` | `describeError` 从 `return ''` 改成「错误码 → 中文文案 + （状态码 N）」映射；`App.vue` 用它的返回值渲染 `[data-testid=error-banner]` | G5-01、G5-02、G5-03 |
| F7 排序/统计口径 | `backend/.../service/TicketQueryService.java`（`sort`）、`backend/.../service/StatsService.java`（`completionRate`） | ① `sort` 从"永远按 id 升序"改成按 `priority` 秩（high=0/medium=1/low=2）再按 id，另支持 `id_asc`、`created_desc`；② 完成率分母从「已派单及以后」改回 `total`，`done/total` 三位小数 | G1-13、G1-15、G2-06 |

## 不是缺陷、但一起对齐的地方（同一批文件里的口径统一）

- `backend/.../web/TicketController.java`：`assign`/`status` 两个写接口先查幂等表再查业务校验，保证"重放"先于"再改一次"；两个方法都加了 `synchronized`（查重+落库原子，同键并发也只生效一次，对应 G6-06）。
- `backend/.../web/TicketController.java`：`/api/health` 响应补 `ok: true`（契约 §4.7，对应 G1-01）。
- `backend/.../web/ErrorHandler.java`：统一错误信封 `{"error":{"code","message","details?"}}`，404/405/409/422 都走这里。
- `backend/.../service/Fingerprints.java`：请求指纹 = sha256(kind|id|value)，是 F5 判"同体/异体"的依据（starter 里同样存在，只是没被用上）。

## 自证（本机实测，原始输出见 `evidence/`）

```bash
cd 04_verifier
python3 verifier.py --target ../03_reference   # 64 passed / 0 failed，exit 0
python3 verifier.py --target ../02_starter     # 38 passed / 26 failed，exit 1（失败项覆盖 F1–F7 全部七组）
```
