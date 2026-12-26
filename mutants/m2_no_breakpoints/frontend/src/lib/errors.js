/**
 * F6 修复点：把 (HTTP 状态码, 错误信封) 映射成人能读懂的中文提示，
 * 文案里必须带上状态码数字，便于用户截图反馈。
 */
const BY_CODE = {
  NOT_FOUND: '工单不存在，请核对编号后重试',
  TICKET_CLOSED: '该工单已完成，不能再改派',
  INVALID_TRANSITION: '当前状态不允许这样流转',
  IDEMPOTENCY_CONFLICT: '同一个幂等键提交了不同内容',
  VALIDATION_FAILED: '提交内容不符合校验规则',
  BAD_REQUEST: '请求无法处理',
  METHOD_NOT_ALLOWED: '请求方法不被支持',
  NETWORK_ERROR: '无法连接服务，请稍后重试'
}

export function describeError(status, body) {
  const code = body && body.error && body.error.code ? body.error.code : ''
  const base = BY_CODE[code] || '操作失败'
  if (!status) {
    return `${base}（状态码 0，服务不可达）`
  }
  return `${base}（状态码 ${status}）`
}
