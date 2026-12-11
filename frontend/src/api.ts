export interface HealthResponse {
  status: string
  service: string
  version: string
}

export interface Session {
  session_id: string
  access_token: string
}

export interface ToolExecutionTrace {
  iteration: number
  tool: string
  success: boolean
  latency_ms: number
  error: string | null
}

export interface SourceCitation {
  citation_id: number
  article_id: string
  title: string
  content: string
  semantic_score: number
  keyword_score: number
  hybrid_score: number
}

export interface ChatResponse {
  session_id: string
  response: string
  status: string
  classification: string
  intent: string
  confidence: number
  tool_usage: string[]
  citation_ids: number[]
  resolution_reason: string
  saved_ticket_id: string
  latency_ms: number | null
  execution_trace: ToolExecutionTrace[]
  sources: SourceCitation[]
}

export interface SessionMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface SessionHistory {
  session_id: string
  messages: SessionMessage[]
  message_count: number
  status: string
  classification: string
  saved_ticket_id: string
  last_response: ChatResponse | null
}

async function request<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`/api${path}`, options)

  if (!response.ok) {
    const error = await response.json().catch(() => ({}))

    throw new Error(
      typeof error.detail === 'string'
        ? error.detail
        : `Request failed (${response.status})`,
    )
  }

  return response.json() as Promise<T>
}

export function checkHealth(): Promise<HealthResponse> {
  return request<HealthResponse>('/health')
}

export function createSession(email: string): Promise<Session> {
  return request<Session>('/sessions', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email }),
  })
}

export function sendMessage(
  session: Session,
  message: string,
): Promise<ChatResponse> {
  return request<ChatResponse>('/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${session.access_token}`,
    },
    body: JSON.stringify({
      session_id: session.session_id,
      message,
    }),
  })
}

export function getSessionHistory(
  session: Session,
): Promise<SessionHistory> {
  return request<SessionHistory>(
    `/sessions/${session.session_id}`,
    {
      headers: {
        Authorization: `Bearer ${session.access_token}`,
      },
    },
  )
}
