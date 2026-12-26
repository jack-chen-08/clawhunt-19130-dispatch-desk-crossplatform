/** 前端每页条数（与后端 size 参数同名同值，写死 6 是为了让 40 条不能整除） */
export const PAGE_SIZE = 6

/**
 * UI 页码（1 起）→ 后端 page（0 起）。
 * F4 修复点：这里少减 1，首屏就会跳过第一页数据。
 */
export function toApiPage(uiPage) {
  return Math.max(0, uiPage - 1)
}

/** 总页数：向上取整，最小 1 */
export function pageCount(total) {
  return Math.max(1, Math.ceil(total / PAGE_SIZE))
}
