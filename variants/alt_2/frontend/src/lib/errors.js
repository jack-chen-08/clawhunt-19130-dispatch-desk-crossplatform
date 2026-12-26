/**
 * alt_2 独立写法：用 Map 表 + 前缀文案拼装，措辞与 03_reference 不同但同样带状态码数字。
 * 判据只要求"错误横幅非空且含状态码"，因此换文案不影响行为一致性。
 */
const TABLE = new Map([
  ['NOT_FOUND', '找不到这条工单'],
  ['TICKET_CLOSED', '工单已结单，改派被拒绝'],
  ['INVALID_TRANSITION', '状态机不允许该流转'],
  ['IDEMPOTENCY_CONFLICT', '幂等键被复用到不同内容'],
  ['VALIDATION_FAILED', '入参校验未通过'],
  ['BAD_REQUEST', '请求无法解析'],
  ['NETWORK_ERROR', '接口不可达']
])

export function describeError(status, body) {
  if (!status) return TABLE.get('NETWORK_ERROR') + '（状态码 0）'
  const code = body && body.error && body.error.code ? body.error.code : ''
  const text = TABLE.get(code) || '操作未成功'
  return text + '（状态码 ' + status + '）'
}
