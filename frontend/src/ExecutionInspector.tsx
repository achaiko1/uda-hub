import type { ChatResponse } from './api'

interface Props {
  response: ChatResponse | null
  sending: boolean
}

export default function ExecutionInspector({
  response,
  sending,
}: Props) {
  const activeAgent =
    response?.status === 'escalated'
      ? 'escalation'
      : response?.classification

  const traces = response?.execution_trace ?? []
  const sources = response?.sources ?? []

  const totalToolLatency = traces.reduce(
    (total, trace) => total + trace.latency_ms,
    0,
  )

  const successfulCalls = traces.filter(
    (trace) => trace.success,
  ).length

  return (
    <aside className="panel inspector-panel">
      <div className="panel-header">
        <h2>Execution inspector</h2>
        <span className="muted">
          {sending
            ? 'Workflow processing...'
            : response
              ? 'Latest completed execution'
              : 'Agent orchestration'}
        </span>
      </div>

      <div className="inspector-content">
        <h3>AGENT ARCHITECTURE</h3>

        <div className={`agent-node supervisor ${
          sending ? 'processing-node' : ''
        }`}>
          Supervisor
        </div>

        <div className="connector">↓</div>

        <div className="agent-grid">
          {['knowledge', 'operations', 'escalation'].map(
            (agent) => (
              <div
                key={agent}
                className={`agent-node ${
                  !sending && activeAgent === agent
                    ? 'active-agent'
                    : ''
                }`}
              >
                {agent.charAt(0).toUpperCase() + agent.slice(1)}
              </div>
            ),
          )}
        </div>

        <hr />

        <h3>EXECUTION DETAILS</h3>

        <div className="detail-row">
          <span>Classification</span>
          <span>{response?.classification || '—'}</span>
        </div>

        <div className="detail-row">
          <span>Intent</span>
          <span>{response?.intent || '—'}</span>
        </div>

        <div className="detail-row">
          <span>Resolution status</span>
          <span>{response?.status || '—'}</span>
        </div>

        <div className="detail-row">
          <span>Ticket persisted</span>

          <span className={
            response?.saved_ticket_id ? 'success-text' : ''
          }>
            {response
              ? response.saved_ticket_id ? 'Yes' : 'No'
              : '—'}
          </span>
        </div>

        {response?.saved_ticket_id && (
          <div className="ticket-reference">
            <span>TICKET REFERENCE</span>
            <code>{response.saved_ticket_id}</code>
          </div>
        )}

        {response?.resolution_reason && (
          <div className="decision-reason">
            <span>RESOLUTION REASON</span>
            <p>{response.resolution_reason}</p>
          </div>
        )}

        <hr />

        <h3>TOOL EXECUTION TRACE</h3>

        {traces.length > 0 ? (
          <>
            <div className="telemetry-summary">
              <div>
                <span>Successful calls</span>
                <strong>
                  {successfulCalls}/{traces.length}
                </strong>
              </div>

              <div>
                <span>Total tool latency</span>
                <strong>
                  {totalToolLatency.toFixed(2)} ms
                </strong>
              </div>
            </div>

            <div className="execution-list">
              {traces.map((trace, index) => (
                <div
                  className="trace-card"
                  key={`${trace.tool}-${index}`}
                >
                  <div className="trace-heading">
                    <span className={
                      trace.success
                        ? 'success-text'
                        : 'failure-text'
                    }>
                      ●
                    </span>

                    <code>{trace.tool}</code>

                    <span className={
                      trace.success
                        ? 'success-text'
                        : 'failure-text'
                    }>
                      {trace.success ? 'Success' : 'Failed'}
                    </span>
                  </div>

                  <div className="trace-metrics">
                    <div>
                      <span>Iteration</span>
                      <strong>{trace.iteration}</strong>
                    </div>

                    <div>
                      <span>Execution time</span>
                      <strong>
                        {trace.latency_ms.toFixed(2)} ms
                      </strong>
                    </div>
                  </div>

                  {trace.error && (
                    <p className="trace-error">
                      {trace.error}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </>
        ) : (
          <p className="muted">
            No tool execution traces available.
          </p>
        )}

        <hr />

        <h3>SOURCE CITATIONS</h3>

        {sources.length > 0 ? (
          <div className="execution-list">
            {sources.map((source) => (
              <details
                className="source-card"
                key={source.citation_id}
              >
                <summary>
                  <div className="source-heading">
                    <span className="source-label">
                      SOURCE {source.citation_id}
                    </span>

                    <span className="muted">
                      Expand article
                    </span>
                  </div>

                  <h4>{source.title}</h4>

                  <div className="similarity-label">
                    <span>Semantic similarity</span>
                    <strong>
                      {source.semantic_score.toFixed(3)}
                    </strong>
                  </div>

                  <div className="similarity-track">
                    <div
                      className="similarity-fill"
                      style={{
                        width: `${
                          Math.max(
                            0,
                            Math.min(
                              1,
                              source.semantic_score,
                            ),
                          ) * 100
                        }%`,
                      }}
                    />
                  </div>
                </summary>

                <div className="source-content">
                  <div className="detail-row">
                    <span>Keyword score</span>
                    <span>
                      {source.keyword_score.toFixed(3)}
                    </span>
                  </div>

                  <div className="detail-row">
                    <span>Hybrid score</span>
                    <span>
                      {source.hybrid_score.toFixed(4)}
                    </span>
                  </div>

                  <p>{source.content}</p>
                </div>
              </details>
            ))}
          </div>
        ) : (
          <p className="muted">No sources cited.</p>
        )}
      </div>
    </aside>
  )
}
