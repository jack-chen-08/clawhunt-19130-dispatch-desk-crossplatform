const API_BASE = (import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8080').replace(/\/$/, '')

/**
 * 统一请求封装：不抛异常，HTTP 错误交给上层用 describeError 映射。
 * 返回 { ok, status, body }；连不上服务时 status = 0。
 */
export async function request(path, options = {}) {
  try {
    const res = await fetch(API_BASE + path, options)
    const text = await res.text()
    let body = null
    try {
      body = text ? JSON.parse(text) : null
    } catch (e) {
      body = text
    }
    return { ok: res.ok, status: res.status, body }
  } catch (e) {
    return {
      ok: false,
      status: 0,
      body: { error: { code: 'NETWORK_ERROR', message: String(e) } }
    }
  }
}

export { API_BASE }
