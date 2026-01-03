// src/api.js
export const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'

// 如果你还保留本地 token（Bearer 模式），这里会自动加到请求头；Cookie 模式则忽略。
function authHeaders() {
  const t = localStorage.getItem('token')
  return t ? { Authorization: `Bearer ${t}` } : {}
}

async function req(path, { method = 'GET', body, headers } = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(),
      ...(headers || {}),
    },
    credentials: 'include',              // ✅ Cookie 模式必须；Bearer 模式也不冲突
    body: body ? JSON.stringify(body) : undefined,
  })
  let data = null
  try { data = await res.json() } catch { /* 非 JSON 响应 */ }
  if (!res.ok) {
    const msg = (data && (data.detail || data.message)) || '请求失败'
    throw new Error(msg)
  }
  return data
}

/* -------- Auth -------- */
export const register = (payload) => req('/auth/register', { method: 'POST', body: payload })
// Cookie 模式返回 {user}; Bearer 模式返回 {token, user}
export const login    = (payload) => req('/auth/login',    { method: 'POST', body: payload })
export const logout   = ()           => req('/auth/logout', { method: 'POST' })

/* -------- Lecture flow -------- */
// 注意：后端 Pydantic 目前仍要求 user_id 字段；即使后端不信任，也请前端继续传。
export const startLecture  = (payload) => req('/lecture/start',  { method: 'POST', body: payload })
export const answerLecture = (payload) => req('/lecture/answer', { method: 'POST', body: payload })

/* -------- Records -------- */
export const listRecords = (user_id) => req(`/records/${encodeURIComponent(user_id)}`)
export const getRecord   = (rid)     => req(`/record/${rid}`)

/* -------- Review / Similar -------- */
// 支持按用户和主题过滤的语义搜索
export const searchSimilar = ({ q, k = 5, user_id, topic }) => {
  let url = `/review/similar?q=${encodeURIComponent(q)}&k=${k}`
  if (user_id) url += `&user_id=${user_id}`
  if (topic) url += `&topic=${encodeURIComponent(topic)}`
  return req(url)
}

export const listTopics = (user_id) =>
  req(`/topics/${encodeURIComponent(user_id)}`)
