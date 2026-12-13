import { useEffect, useState, useRef } from 'react'

import {
  checkHealth,
  createSession,
  sendMessage,
  getSessionHistory,
} from './api'

import type {
  Session,
  SessionMessage,
  ChatResponse,
} from './api'

import {
  saveSession,
  loadSession,
  clearSession,
} from './sessionStorage'

import ExecutionInspector from './ExecutionInspector'
import './App.css'
import DemoExplorer from './DemoExplorer'

function App() {
  const [page, setPage] = useState<'terminal' | 'explorer'>('terminal')
  const [online, setOnline] = useState(false)
  const [email, setEmail] = useState('bob.stone@granite.com')
  const [session, setSession] = useState<Session | null>(null)
  const [creatingSession, setCreatingSession] = useState(false)
  const [restoring, setRestoring] = useState(true)
  const [error, setError] = useState('')

  const [messages, setMessages] = useState<SessionMessage[]>([])
  const [message, setMessage] = useState('')
  const [sending, setSending] = useState(false)
  const [lastResponse, setLastResponse] = useState<ChatResponse | null>(null)

  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    checkHealth()
      .then((result) => setOnline(result.status === 'healthy'))
      .catch(() => setOnline(false))
  }, [])

  useEffect(() => {
    let cancelled = false

    async function restoreSession() {
      try {
        const stored = loadSession()

        if (!stored) return

        const history = await getSessionHistory(stored.session)

        if (cancelled) return

        setSession(stored.session)
        setEmail(stored.email)
        setMessages(history.messages)
        setLastResponse(history.last_response ?? null)
      } catch {
        if (!cancelled) {
          setError(
            'Unable to restore the previous session. ' +
            'Refresh to retry or start a new conversation.',
          )
        }
      } finally {
        if (!cancelled) {
          setRestoring(false)
        }
      }
    }

    void restoreSession()

    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: 'smooth',
      block: 'nearest',
    })
  }, [messages, sending, page])

  async function handleCreateSession() {
    if (!email.trim() || creatingSession || restoring) return

    setCreatingSession(true)
    setError('')

    try {
      const normalizedEmail = email.trim().toLowerCase()
      const newSession = await createSession(normalizedEmail)

      setSession(newSession)
      setEmail(normalizedEmail)
      setMessages([])
      setLastResponse(null)

      try {
        saveSession(newSession, normalizedEmail)
      } catch {
        setError('Session created, but browser recovery is unavailable.')
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to create session',
      )
    } finally {
      setCreatingSession(false)
    }
  }

  function handleNewConversation() {
    if (sending || creatingSession || restoring) return

    try {
      clearSession()
    } catch {
      setError('Unable to clear the saved browser session.')
      return
    }

    setSession(null)
    setMessages([])
    setLastResponse(null)
    setMessage('')
    setError('')
  }

  function selectDemoCustomer(selectedEmail: string) {
    if (sending || creatingSession || restoring) return
    if (session && email !== selectedEmail) {
      if (!window.confirm('Start a new conversation with this demo customer?')) return
      try {
        clearSession()
      } catch {
        setError('Unable to clear the saved browser session.')
        setPage('terminal')
        return
      }
      setSession(null)
      setMessages([])
      setLastResponse(null)
      setMessage('')
    }
    setEmail(selectedEmail)
    setError('')
    setPage('terminal')
  }

  function selectDemoPrompt(prompt: string) {
    if (sending || creatingSession || restoring) return
    setMessage(prompt)
    setPage('terminal')
  }

  async function handleSendMessage() {
    if (!session || !message.trim() || sending) return

    const question = message.trim()

    setMessage('')
    setSending(true)
    setError('')

    setMessages((previous) => [
      ...previous,
      { role: 'user', content: question },
    ])

    try {
      const result = await sendMessage(session, question)

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: result.response,
        },
      ])

      setLastResponse(result)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to send message',
      )
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="dashboard">
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">U</div>

          <div>
            <h1>UDA / HUB</h1>
            <span>Agentic Support Platform</span>
          </div>
        </div>

        <nav className="demo-nav" aria-label="Main navigation">
          <button type="button" className={page === 'terminal' ? 'selected' : ''}
            aria-current={page === 'terminal' ? 'page' : undefined}
            onClick={() => setPage('terminal')}>Terminal</button>
          <button type="button" className={page === 'explorer' ? 'selected' : ''}
            aria-current={page === 'explorer' ? 'page' : undefined}
            onClick={() => setPage('explorer')}>Demo Explorer</button>
        </nav>

        <div className={`system-status ${online ? 'online' : 'offline'}`}>
          <span className="status-dot" />
          {online ? 'API online' : 'API unavailable'}
        </div>
      </header>

      {page === 'explorer' ? (
        <DemoExplorer
          busy={sending || creatingSession || restoring}
          activeEmail={session ? email : null}
          onCustomer={selectDemoCustomer}
          onPrompt={selectDemoPrompt}
        />
      ) : (
      <main className="workspace">
        <section className="metrics-grid">
          <div className="metric">
            <span>Response latency</span>

            <strong>
              {lastResponse?.latency_ms != null
                ? (lastResponse.latency_ms / 1000).toFixed(2) + 's'
                : '—'}
            </strong>

            <small>End-to-end execution</small>
          </div>

          <div className="metric">
            <span>Resolution status</span>

            <strong>
              {sending
                ? 'Processing'
                : lastResponse?.status ?? 'Idle'}
            </strong>

            <small>
              {sending
                ? 'Executing workflow'
                : lastResponse
                  ? 'Latest response'
                  : 'Awaiting request'}
            </small>
          </div>

          <div className="metric">
            <span>Tools executed</span>
            <strong>{lastResponse?.tool_usage.length ?? 0}</strong>
            <small>Dynamic tool selection</small>
          </div>

          <div className="metric">
            <span>Sources cited</span>
            <strong>{lastResponse?.citation_ids.length ?? 0}</strong>
            <small>Hybrid RAG retrieval</small>
          </div>
        </section>

        <div className="main-grid">
          <section className="panel chat-panel">
            <div className="panel-header chat-header">
              <div>
                <h2>Support conversation</h2>

                <span className="muted">
                  {restoring
                    ? 'Restoring session...'
                    : session
                      ? `Session active · ${email}`
                      : 'No active session'}
                </span>
              </div>

              {session && (
                <button
                  className="secondary-button"
                  onClick={handleNewConversation}
                  disabled={sending || restoring}
                >
                  + New conversation
                </button>
              )}
            </div>

            {messages.length === 0 ? (
              <div className="chat-empty">
                <div className="empty-icon">U</div>

                <h2>
                  {restoring
                    ? 'Restoring conversation...'
                    : session
                      ? 'How can we help you?'
                      : 'Intelligent customer support'}
                </h2>

                <p>
                  Multi-agent assistance powered by retrieval,
                  autonomous tools and persistent memory.
                </p>

                <button type="button" className="secondary-button"
                  onClick={() => setPage('explorer')}>Explore demo customers and prompts</button>

                {restoring && (
                  <div className="processing-message">
                    <span className="loading-spinner" />
                    Recovering session
                  </div>
                )}

                {!session && !restoring && (
                  <div className="session-form">
                    <label htmlFor="customer-email">
                      Customer email
                    </label>

                    <input
                      id="customer-email"
                      type="email"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      placeholder="Enter your email address"
                      disabled={creatingSession}
                    />

                    <button
                      onClick={handleCreateSession}
                      disabled={
                        creatingSession ||
                        !online ||
                        !email.trim()
                      }
                    >
                      {creatingSession
                        ? 'Creating session...'
                        : 'Start conversation'}
                    </button>
                  </div>
                )}

                {session && !restoring && (
                  <div className="session-success">
                    Session established successfully
                  </div>
                )}

                {error && (
                  <div className="error-message">{error}</div>
                )}
              </div>
            ) : (
              <div className="chat-messages">
                {messages.map((item, index) => (
                  <div
                    key={index}
                    className={`message-row ${item.role}`}
                  >
                    <div className="message-avatar">
                      {item.role === 'user' ? 'YOU' : 'U'}
                    </div>

                    <div className="message-bubble">
                      <span className="message-author">
                        {item.role === 'user'
                          ? 'You'
                          : 'UDA-Hub'}
                      </span>

                      <p>{item.content}</p>
                    </div>
                  </div>
                ))}

                {sending && (
                  <div className="processing-message">
                    <span className="loading-spinner" />
                    Agents are processing your request...
                  </div>
                )}

                {error && (
                  <div className="error-message">{error}</div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}

            <form
              className="composer"
              onSubmit={(event) => {
                event.preventDefault()
                void handleSendMessage()
              }}
            >
              <input
                value={message}
                onChange={(event) => setMessage(event.target.value)}
                placeholder={
                  session
                    ? 'Ask a question...'
                    : 'Start a session to send your draft...'
                }
                disabled={!session || sending || restoring}
                maxLength={4000}
              />

              <button
                type="submit"
                disabled={
                  !session ||
                  sending ||
                  restoring ||
                  !message.trim()
                }
              >
                {sending ? 'Processing...' : 'Send'}
              </button>
            </form>
          </section>

          <ExecutionInspector
            response={lastResponse}
            sending={sending}
          />
        </div>
      </main>
      )}

      <footer>
        UDA-Hub · LangGraph · FastAPI · React · SQLite
      </footer>
    </div>
  )
}

export default App