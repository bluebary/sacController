const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''

interface RequestConfig {
  params?: Record<string, unknown>
  headers?: Record<string, string>
  signal?: AbortSignal
  onUploadProgress?: (e: { loaded: number; total: number }) => void
}

interface ApiResponse<T = unknown> {
  data: T
  status: number
  headers: Headers
}

class ApiError extends Error {
  response: { status: number; data: unknown }
  constructor(status: number, data: unknown) {
    super(`HTTP ${status}`)
    this.response = { status, data }
  }
}

function buildUrl(url: string, params?: Record<string, unknown>): string {
  const full = `${BASE_URL}${url}`
  if (!params || Object.keys(params).length === 0) return full
  const qs = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') qs.append(k, String(v))
  }
  const qsStr = qs.toString()
  return qsStr ? `${full}?${qsStr}` : full
}

function getAuthHeader(): Record<string, string> {
  const token = localStorage.getItem('access_token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

let isRefreshing = false
let waitQueue: Array<(token: string) => void> = []

async function refreshTokens(): Promise<string> {
  const refreshToken = localStorage.getItem('refresh_token')
  if (!refreshToken) throw new Error('no refresh token')
  const res = await fetch(`${BASE_URL}/api/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  })
  if (!res.ok) throw new Error('refresh failed')
  const data = await res.json()
  return data.access_token as string
}

async function request<T>(
  method: string,
  url: string,
  body?: unknown,
  config: RequestConfig = {},
): Promise<ApiResponse<T>> {
  const { params, headers: extraHeaders = {}, signal, onUploadProgress } = config

  // XHR path for upload progress
  if (onUploadProgress) {
    return xhrUpload<T>(method, url, body, { params, headers: extraHeaders, signal, onUploadProgress })
  }

  const fetchHeaders: Record<string, string> = {
    ...getAuthHeader(),
    ...extraHeaders,
  }

  let bodyPayload: BodyInit | undefined
  if (body instanceof FormData) {
    // Let browser set Content-Type with boundary
    delete fetchHeaders['Content-Type']
    bodyPayload = body
  } else if (body !== undefined) {
    fetchHeaders['Content-Type'] = 'application/json'
    bodyPayload = JSON.stringify(body)
  }

  const resp = await fetch(buildUrl(url, params), {
    method,
    headers: fetchHeaders,
    body: bodyPayload,
    signal,
  })

  if (resp.status === 401) {
    return handle401<T>(method, url, body, config, resp)
  }

  if (!resp.ok) {
    let errData: unknown
    try { errData = await resp.json() } catch { errData = null }
    throw new ApiError(resp.status, errData)
  }

  const contentType = resp.headers.get('content-type') ?? ''
  let data: T
  if (contentType.includes('application/json')) {
    data = (await resp.json()) as T
  } else {
    data = (await resp.text()) as unknown as T
  }

  return { data, status: resp.status, headers: resp.headers }
}

async function handle401<T>(
  method: string,
  url: string,
  body: unknown,
  config: RequestConfig,
  _resp: Response,
): Promise<ApiResponse<T>> {
  const refreshToken = localStorage.getItem('refresh_token')
  if (!refreshToken) {
    if (window.location.pathname !== '/login') {
      localStorage.clear()
      window.location.href = '/login'
    }
    throw new ApiError(401, null)
  }

  if (isRefreshing) {
    return new Promise((resolve, reject) => {
      waitQueue.push(async (token) => {
        try {
          resolve(await request<T>(method, url, body, {
            ...config,
            headers: { ...(config.headers ?? {}), Authorization: `Bearer ${token}` },
          }))
        } catch (e) { reject(e) }
      })
    })
  }

  isRefreshing = true
  try {
    const accessToken = await refreshTokens()
    localStorage.setItem('access_token', accessToken)
    waitQueue.forEach((cb) => cb(accessToken))
    waitQueue = []
    return await request<T>(method, url, body, {
      ...config,
      headers: { ...(config.headers ?? {}), Authorization: `Bearer ${accessToken}` },
    })
  } catch {
    localStorage.clear()
    window.location.href = '/login'
    throw new ApiError(401, null)
  } finally {
    isRefreshing = false
  }
}

function xhrUpload<T>(
  method: string,
  url: string,
  body: unknown,
  config: RequestConfig,
): Promise<ApiResponse<T>> {
  return new Promise((resolve, reject) => {
    const { params, headers: extraHeaders = {}, signal, onUploadProgress } = config
    const xhr = new XMLHttpRequest()
    xhr.open(method, buildUrl(url, params))

    const authHeader = getAuthHeader()
    for (const [k, v] of Object.entries(authHeader)) xhr.setRequestHeader(k, v)
    for (const [k, v] of Object.entries(extraHeaders)) {
      if (k.toLowerCase() !== 'content-type') xhr.setRequestHeader(k, v)
    }

    if (signal) {
      signal.addEventListener('abort', () => xhr.abort())
    }

    if (onUploadProgress) {
      xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) onUploadProgress({ loaded: e.loaded, total: e.total })
      })
    }

    xhr.onload = () => {
      let data: T
      try { data = JSON.parse(xhr.responseText) as T } catch { data = xhr.responseText as unknown as T }
      if (xhr.status >= 200 && xhr.status < 300) {
        const headers = new Headers()
        xhr.getAllResponseHeaders().trim().split(/\r?\n/).forEach((line) => {
          const idx = line.indexOf(':')
          if (idx > 0) headers.append(line.slice(0, idx).trim(), line.slice(idx + 1).trim())
        })
        resolve({ data, status: xhr.status, headers })
      } else {
        reject(new ApiError(xhr.status, data))
      }
    }
    xhr.onerror = () => reject(new ApiError(0, null))
    xhr.send(body instanceof FormData ? body : body !== undefined ? JSON.stringify(body) : undefined)
  })
}

const client = {
  defaults: { baseURL: BASE_URL },
  get<T = unknown>(url: string, config?: RequestConfig) {
    return request<T>('GET', url, undefined, config)
  },
  post<T = unknown>(url: string, data?: unknown, config?: RequestConfig) {
    return request<T>('POST', url, data, config)
  },
  put<T = unknown>(url: string, data?: unknown, config?: RequestConfig) {
    return request<T>('PUT', url, data, config)
  },
  patch<T = unknown>(url: string, data?: unknown, config?: RequestConfig) {
    return request<T>('PATCH', url, data, config)
  },
  delete<T = unknown>(url: string, config?: RequestConfig) {
    return request<T>('DELETE', url, undefined, config)
  },
}

export default client
