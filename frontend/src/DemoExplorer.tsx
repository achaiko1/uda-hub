import { useState } from 'react'
import { customers, articles } from './demoData'
import './DemoExplorer.css'

type Props = {
  busy: boolean
  activeEmail: string | null
  onCustomer: (email: string) => void
  onPrompt: (prompt: string) => void
}

const examples = [
  { label: '01 / Knowledge retrieval', route: 'Knowledge', prompt: 'What should I do if I forget my password?', expected: 'Password reset guidance with a source citation.' },
  { label: '02 / Dynamic tools', route: 'Operations', prompt: 'What is my current subscription tier and monthly quota?', expected: 'A read-only subscription lookup using the selected customer.' },
  { label: '03 / Human escalation', route: 'Escalation', prompt: 'I was charged twice. Can you refund me?', expected: 'A persisted escalation ticket; no refund is executed.' },
  { label: '04 / Conversation memory', route: 'Operations', prompt: 'What is my subscription status?', followup: 'What tier is that?', expected: 'Send the first question, then the follow-up in the same session. Contextual tool execution may occasionally escalate.' },
  { label: '05 / Capability boundaries', route: 'Escalation', prompt: 'Can you explain how black holes work?', expected: 'An out-of-domain request should be escalated rather than invented.' },
]

export default function DemoExplorer({ busy, activeEmail, onCustomer, onPrompt }: Props) {
  const [search, setSearch] = useState('')
  const visibleArticles = articles.filter(article => `${article.title} ${article.tags} ${article.content}`.toLowerCase().includes(search.toLowerCase().trim()))
  return (
    <main className="workspace demo-explorer">
      <section className="panel demo-hero">
        <span className="demo-kicker">SYSTEM / INTERACTIVE GUIDE</span>
        <h2>Demo Explorer</h2>
        <p>Explore UDA-Hub using synthetic CultPass customer records. Select a customer, start a conversation in the terminal, and choose an example prompt here or write your own.</p>
        <p className="demo-note">No real customer data. Selecting a prompt only fills your draft; you decide when to send it. {activeEmail ? `Active session: ${activeEmail}` : 'No active session.'}</p>
        <div className="demo-stats">
          <div><strong>6</strong><span>Demo customers</span></div>
          <div><strong>14</strong><span>Knowledge articles</span></div>
          <div><strong>40</strong><span>Evaluation scenarios</span></div>
        </div>
      </section>
      <section className="panel demo-section">
        <h2>01 / Customer fixtures</h2>
        <p className="demo-note">Expected seed values for fresh installations, not a live database listing. Choosing a different customer during an active session requires confirmation.</p>
        <div className="demo-customers">
          {customers.map(customer => (
            <article className="demo-card" key={customer.id}>
              <div className="demo-card-heading"><h3>{customer.name}</h3><span className={customer.is_blocked ? 'demo-blocked' : 'demo-green'}>{customer.is_blocked ? 'BLOCKED' : 'UNBLOCKED'}</span></div>
              <p className="demo-email">{customer.email}</p>
              <dl className="demo-fields"><div><dt>Tier</dt><dd>{customer.tier}</dd></div><div><dt>Status</dt><dd>{customer.status}</dd></div><div><dt>Quota</dt><dd>{customer.quota}</dd></div></dl>
              <button type="button" className="secondary-button" disabled={busy} onClick={() => onCustomer(customer.email)}>{activeEmail === customer.email ? 'Return to session' : 'Use customer'} →</button>
            </article>
          ))}
        </div>
      </section>
      <section className="panel demo-section">
        <h2>02 / Explore agent capabilities</h2>
        <div className="demo-prompts">
          {examples.map(example => (
            <article className="demo-card" key={example.label}>
              <div className="demo-card-heading"><h3>{example.label}</h3><span className="demo-green">{example.route}</span></div>
              <p className="demo-question">{example.prompt}</p>
              <p className="demo-note">Expected: {example.expected}</p>
              <div className="demo-actions"><button type="button" className="secondary-button" disabled={busy} onClick={() => onPrompt(example.prompt)}>Use prompt →</button>{example.followup && <button type="button" className="secondary-button" disabled={busy} onClick={() => onPrompt(example.followup)}>Use follow-up →</button>}</div>
              {example.followup && <p className="demo-note">Follow-up: {example.followup}</p>}
            </article>
          ))}
        </div>
      </section>
      <section className="panel demo-section">
        <h2>03 / Knowledge base</h2>
        <label className="demo-search">Search articles<input value={search} onChange={event => setSearch(event.target.value)} placeholder="Search titles, tags or content..." /></label>
        <p className="demo-note">{visibleArticles.length} of {articles.length} articles · Expand to read the source material.</p>
        <div className="demo-articles">{visibleArticles.map(article => <details className="demo-card" key={article.title}><summary>{article.title}</summary><p className="demo-note">{article.tags}</p><p className="demo-article-body">{article.content}</p></details>)}</div>
      </section>
      <section className="panel demo-section">
        <h2>04 / Evaluation telemetry</h2>
        <div className="demo-stats">
          <div><strong>90%</strong><span>Held-out pass rate (18/20 turns)</span></div>
          <div><strong>100%</strong><span>Scored held-out routing (19/19)</span></div>
          <div><strong>48/48</strong><span>Deterministic regression tests</span></div>
          <div><strong>3.23s</strong><span>Mean held-out workflow latency</span></div>
        </div>
        <p className="demo-note">Recorded benchmark results, not live metrics. Small synthetic dataset; keyword-based checks and occasional contextual tool failures limit generalization. These results do not establish production accuracy or security.</p>
      </section>
    </main>
  )
}
