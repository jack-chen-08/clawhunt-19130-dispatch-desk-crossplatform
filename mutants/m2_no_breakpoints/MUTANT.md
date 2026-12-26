# MUTANT m2_no_breakpoints（跨端组探针）

## 构成

`mutants/m2_no_breakpoints` = `03_reference` **全量** + 仅一处换回 `02_starter` 的版本：

| 唯一改动的文件 | 来自 |
| --- | --- |
| `frontend/src/styles/layout.css` | `02_starter/frontend/src/styles/layout.css`（桌面固定三栏，无 `@media` 断点） |

注意：`index.html` 的 viewport meta 仍是修好的 `width=device-width`，`toolbar.css` 仍是修好的可换行版本。
所以这个 mutant 只把"断点"这一处打断，其余 F1–F7 修复都还在。

## 期望结果

- `python3 verifier.py --target ../mutants/m2_no_breakpoints` → **exit 1**
- 失败项必须**全部落在 G3 跨端组**：`G3-05`（375×667 页面横向溢出，实测 `scrollWidth≈1148 > innerWidth=375`）、`G3-08`（375 宽下上一页/下一页被挤出视口）、`G3-09`（单列堆叠不成立：375 宽下统计卡仍只有 280px 宽，详情面板没有排到它下方占满整列）
- `G3-06`（工具栏按钮在视口内）在本 mutant 上应当**通过**：因为 `toolbar.css` 已经是可换行的修复版，按钮组在 280px 侧栏内自动换行 —— 这条区分了 F1 与 F2 两个缺陷
- 其它 61 条断言必须全绿

## 它证伪的是什么

「G3 组是不是真的在量几何」。这个 mutant 的 DOM 结构和 `03_reference` 完全一样、只是 CSS 少了断点，
如果 G3 还能绿，说明断言写成了"元素存在就算过"，而不是用 `scrollWidth <= innerWidth`、`bounding_box()`、`is_visible()` 量真实坐标。

## 实测（本机，原始输出见 `evidence/verifier_m2.txt`）

```
61 passed / 3 failed    exit 1
FAIL G3-05（scrollWidth=1148 innerWidth=375）/ G3-08（prev.x=312, next.x≈502）/ G3-09（stats 宽 280）
```
