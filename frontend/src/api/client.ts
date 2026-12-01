export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export type QueryParams = Record<string, string | number | boolean | null | undefined>

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: QueryParams
  headers?: HeadersInit
  signal?: AbortSignal
}

export class ApiError extends Error {
  readonly status: number
  readonly statusText: string
  readonly details?: unknown

  constructor(message: string, status: number, statusText: string, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.statusText = statusText
    this.details = details
  }
}

function buildUrl(path: string, query?: QueryParams): string {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  const baseUrl = `${API_BASE_URL}${normalizedPath}`

  if (!query) {
    return baseUrl
  }

  const searchParams = new URLSearchParams()
  for (const [key, value] of Object.entries(query)) {
    if (value !== null && value !== undefined) {
      searchParams.set(key, String(value))
    }
  }

  const queryString = searchParams.toString()
  return queryString ? `${baseUrl}?${queryString}` : baseUrl
}

function extractErrorMessage(payload: unknown, fallback: string): string {
  if (typeof payload !== 'object' || payload === null || !('detail' in payload)) {
    return fallback
  }

  const detail = (payload as { detail: unknown }).detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => {
        if (typeof item !== 'object' || item === null || !('msg' in item)) {
          return ''
        }
        const msg = (item as { msg: unknown }).msg
        if (typeof msg !== 'string' || !msg.trim()) {
          return ''
        }
        const loc =
          'loc' in item && Array.isArray((item as { loc: unknown }).loc)
            ? (item as { loc: unknown[] }).loc.map(String).join('.')
            : ''
        return loc ? `${loc}: ${msg}` : msg
      })
      .filter(Boolean)

    if (messages.length > 0) {
      return messages.join('; ')
    }
  }

  return fallback
}

export async function request<TResponse>(
  path: string,
  options: RequestOptions = {},
): Promise<TResponse> {
  const { method = 'GET', body, query, headers: customHeaders, signal } = options
  const headers = new Headers(customHeaders)

  if (!headers.has('Accept')) {
    headers.set('Accept', 'application/json')
  }

  let serializedBody: string | undefined
  if (body !== undefined) {
    if (!headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }
    serializedBody = JSON.stringify(body)
  }

  let response: Response
  try {
    response = await fetch(buildUrl(path, query), {
      method,
      headers,
      body: serializedBody,
      signal,
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw error
    }
    throw new ApiError(
      'Nie udało się połączyć z API. Sprawdź, czy backend jest uruchomiony.',
      0,
      'Network Error',
      error,
    )
  }

  if (response.status === 204) {
    return undefined as TResponse
  }

  const contentType = response.headers.get('content-type') ?? ''
  let data: unknown
  try {
    data = contentType.includes('application/json')
      ? await response.json()
      : await response.text()
  } catch {
    data = undefined
  }

  if (!response.ok) {
    throw new ApiError(
      extractErrorMessage(data, `Błąd API (${response.status})`),
      response.status,
      response.statusText,
      data,
    )
  }

  return data as TResponse
}

export const apiClient = {
  get<TResponse>(path: string, options?: Omit<RequestOptions, 'method' | 'body'>) {
    return request<TResponse>(path, { ...options, method: 'GET' })
  },
  post<TResponse>(
    path: string,
    body?: unknown,
    options?: Omit<RequestOptions, 'method' | 'body'>,
  ) {
    return request<TResponse>(path, { ...options, method: 'POST', body })
  },
  put<TResponse>(
    path: string,
    body?: unknown,
    options?: Omit<RequestOptions, 'method' | 'body'>,
  ) {
    return request<TResponse>(path, { ...options, method: 'PUT', body })
  },
  patch<TResponse>(
    path: string,
    body?: unknown,
    options?: Omit<RequestOptions, 'method' | 'body'>,
  ) {
    return request<TResponse>(path, { ...options, method: 'PATCH', body })
  },
  delete<TResponse>(path: string, options?: Omit<RequestOptions, 'method' | 'body'>) {
    return request<TResponse>(path, { ...options, method: 'DELETE' })
  },
}
