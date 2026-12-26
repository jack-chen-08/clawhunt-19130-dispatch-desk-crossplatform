# ALT alt_1（换实现不换行为）

## 构成

`variants/alt_1` = `03_reference` 全量 + **2 个文件换成另一套独立写法**，行为与参考解完全一致：

| 文件 | 参考解写法 | alt_1 写法 |
| --- | --- | --- |
| `backend/src/main/java/com/example/dispatch/service/StatsService.java` | `for` 循环打桶 + `Math.round(x*1000)/1000.0` | Stream `Collectors.groupingBy(counting())` + `BigDecimal.divide(…, 3, HALF_UP)` |
| `frontend/src/lib/pagination.js` | `Math.max(0, uiPage - 1)` + `Math.ceil(total / PAGE_SIZE)` | 显式 `Number.isFinite` 校验 + `Math.trunc`，总页数用 `while` 累加 |

## 期望结果

- `python3 verifier.py --target ../variants/alt_1` → **51 passed / 0 failed，exit 0**

## 它证明什么

AC4「不同正确实现均通过」：验收器对统计口径只断言契约值（`completionRate == round(done/total, 3)`、分桶和 == total），
对分页只断言"UI 1 基 → 后端 0 基"的可观察结果与「第 X / Y 页」文案，**没有读私有函数名、没有比对实现细节**，
所以换成 Stream / BigDecimal / while 累加这些完全不同的写法依然全绿。

## 实测（本机，原始输出见 `evidence/verifier_alt1.txt`）

```
51 passed / 0 failed    exit 0
```
