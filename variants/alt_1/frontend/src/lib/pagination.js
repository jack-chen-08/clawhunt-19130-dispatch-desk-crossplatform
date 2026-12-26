/**
 * alt_1 独立写法：页码换算用显式数值校验 + while 累加求总页数，
 * 行为与 03_reference 的 pagination.js 一致（1 基 UI 页 → 0 基后端 page，总页数向上取整）。
 */
export const PAGE_SIZE = 6

export function toApiPage(uiPage) {
  const n = Number(uiPage)
  if (!Number.isFinite(n) || n <= 1) return 0
  return Math.trunc(n) - 1
}

export function pageCount(total) {
  const t = Number(total) || 0
  if (t <= 0) return 1
  let pages = 1
  while (pages * PAGE_SIZE < t) pages += 1
  return pages
}
