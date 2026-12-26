# ALT alt_2（换实现不换行为）

## 构成

`variants/alt_2` = `03_reference` 全量 + **2 个文件换成另一套独立写法**，行为与参考解完全一致：

| 文件 | 参考解写法 | alt_2 写法 |
| --- | --- | --- |
| `backend/src/main/java/com/example/dispatch/service/TicketQueryService.java` | `Set.of` 白名单 + `Comparator.comparingInt(...).thenComparing(...)` 流式排序 | `List` 白名单 + `Arrays.sort` 显式比较器 + `RANK_ORDER.indexOf` 秩表，校验用统一的 `requireIn` |
| `frontend/src/lib/errors.js` | 对象字面量表 `BY_CODE` + 模板串 | `Map` 表 + 字符串拼接，**文案措辞整体换了一套** |

## 期望结果

- `python3 verifier.py --target ../variants/alt_2` → **64 passed / 0 failed，exit 0**

## 它证明什么

两条独立的解耦证据：

1. **排序**：G1-13/14/15 只比对"按契约算出来的期望序列"，不关心你是流式比较器还是 `Arrays.sort`；
   非法 `sort` 的 422（G1-16）也不关心你用 `Set.contains` 还是 `List.contains`。
2. **错误文案**：G5-01/02/03 只要求 `error-banner` 可见且**含状态码数字**，不比对具体中文措辞。
   alt_2 把「工单不存在…（状态码 404）」换成「找不到这条工单（状态码 404）」，仍然是绿的 —— 说明断言没有把文案写死成"对字符串"。

## 实测（本机，原始输出见 `evidence/verifier_alt2.txt`）

```
64 passed / 0 failed    exit 0
```
