/** 前端每页条数 */
export const PAGE_SIZE = 6

/** UI 页码（1 起）→ 后端 page（0 起）
 *  F4：忘了减 1，首屏会直接跳到后端第二页 */
export function toApiPage(uiPage) {
  return uiPage
}

/** 总页数
 *  F4：用了向下取整，40 条 / 每页 6 条会少算一页（末页被藏起来） */
export function pageCount(total) {
  return Math.max(1, Math.floor(total / PAGE_SIZE))
}
