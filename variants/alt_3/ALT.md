# ALT alt_3（换实现不换行为：布局侧）

## 构成

`variants/alt_3` = `03_reference` 全量 + **1 个文件换成另一套独立写法**，行为与参考解完全一致：

| 文件 | 参考解写法 | alt_3 写法 |
| --- | --- | --- |
| `frontend/src/styles/layout.css` | `.app-shell { display: grid; grid-template-columns: 280px minmax(0,1fr) 340px }` + `@media (max-width: 900px)` | `.app-shell { display: flex }`（左 280px / 中 `flex:1 1 auto` / 右 340px）+ `@media screen and (max-width: 56.25em)`（=900px，em 等价写法） |

## 期望结果

- `python3 verifier.py --target ../variants/alt_3` → **64 passed / 0 failed，exit 0**

## 它证明什么

AC4「不同正确实现均通过」，且专盯**布局侧**：判据只看几何与命中测试（`scrollWidth <= innerWidth`、
按钮中心 `elementFromPoint` 命中、统计卡/详情栏 `bounding_box()` 关系），不认 CSS 写法、不认选择器名。
所以「grid 换 flex」「`max-width: 900px` 换 `max-width: 56.25em`」这类整换写法依然全绿 —— 断言量的是行为不是实现。

顺带也自证了 G3-09（375 单列堆叠）不是靠某个特定布局属性凑出来的：flex 单列同样满足。

## 实测（本机，原始输出见 `evidence/verifier_alt3.txt`）

```
64 passed / 0 failed    exit 0
```
