# MUTANT m1_no_idempotency（幂等组探针）

## 构成

`mutants/m1_no_idempotency` = `03_reference` **全量** + 仅一处换回 `02_starter` 的版本：

| 唯一改动的文件 | 来自 |
| --- | --- |
| `backend/src/main/java/com/example/dispatch/service/IdempotencyService.java` | `02_starter/…/IdempotencyService.java` |

其余 33 个文件与 `03_reference` 逐字节一致（可用 `diff -r` 自证）。

## 期望结果

- `python3 verifier.py --target ../mutants/m1_no_idempotency` → **exit 1**
- 失败项必须**全部落在 G6 幂等组**：`G6-01`（同 key 两次只 +1 条留痕）、`G6-02`（重放与首次一致）、`G6-03`（同 key 异体 → 409）、`G6-05`（状态流转同理）、`G6-06`（10 线程同键并发只 +1）、`G6-07`（状态接口同键异体 → 409）
- 其它 58 条断言必须仍然全绿 —— 若 G1–G5 也红了，说明改动串味或断言互相污染，要回去查

## 它证伪的是什么

「G6 组是不是真的在盯 F5」。如果这个 mutant 还能绿，说明 G6 的断言写成了对实现的自我复述（比如只检查状态码不检查 `records` 条数），那就白守了。
G6-04（不带 `Idempotency-Key` 连发两次 → 两条留痕）在本 mutant 上依然**通过**，这是设计使然：契约明确"无 key 不去重"，所以它不是缺陷。

## 实测（本机，原始输出见 `evidence/verifier_m1.txt`）

```
58 passed / 6 failed    exit 1
FAIL G6-01 / G6-02 / G6-03 / G6-05 / G6-06 / G6-07
```
