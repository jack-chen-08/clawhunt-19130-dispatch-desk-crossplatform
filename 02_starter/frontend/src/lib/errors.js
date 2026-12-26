/**
 * 错误文案映射
 * F6：没写完的空壳实现 —— 任何失败都返回空字符串，
 * 于是 App.vue 里 `v-if="errorText"` 永远为假，用户看不到任何提示。
 */
export function describeError(status, body) {
  return ''
}
