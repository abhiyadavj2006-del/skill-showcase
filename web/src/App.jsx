import { useEffect, useState } from 'react'
import './App.css'

// API base URL comes from the environment, never hardcoded to a deployment.
// Local dev: create web/.env with VITE_API_URL=http://localhost:5000
// (see .env.example). When the variable is absent, localhost:5000 is used.
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

const SUGGESTED_QUESTIONS = [
  "What is Microsoft's total revenue in 2025?",
  "How has Tesla's net income changed over the last year?",
  "Which company had the highest revenue in 2025?",
  "What is Apple's net margin in 2025?",
]

function fmtMillions(value) {
  return `$${Number(value).toLocaleString('en-US')}m`
}

function Bar({ label, value, max, suffix = ' min' }) {
  return (
    <div className="bar-row">
      <span className="bar-label">{label}</span>
      <div className="bar-track">
        <div
          className="bar-fill"
          style={{ width: `${max > 0 ? (value / max) * 100 : 0}%` }}
        />
      </div>
      <span className="bar-value">
        {value}
        {suffix}
      </span>
    </div>
  )
}

function DowntimeView() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [factory, setFactory] = useState('')

  useEffect(() => {
    const url = factory
      ? `${API_URL}/api/downtime?factory=${encodeURIComponent(factory)}`
      : `${API_URL}/api/downtime`
    setError(null)
    fetch(url)
      .then((r) => {
        if (!r.ok) throw new Error(`API returned ${r.status}`)
        return r.json()
      })
      .then(setData)
      .catch((e) => setError(e.message))
  }, [factory])

  if (error) return <p className="error">Could not load downtime data: {error}. Is the API running at {API_URL}?</p>
  if (!data) return <p>Loading downtime data…</p>

  const maxFactory = Math.max(...data.by_factory.map((f) => f.minutes), 1)
  const maxDevice = Math.max(...data.by_device.map((d) => d.minutes), 1)
  const factories = ['Seiko', 'Shenzhen', 'Meiyo', 'Berlin']

  return (
    <div>
      <p className="lede">
        Total downtime <strong>{data.total_minutes} minutes</strong> across{' '}
        {data.unhealthy_pings} unhealthy pings.
      </p>
      <p className="note">{data.method}</p>

      <div className="filter-row">
        <button className={factory === '' ? 'active' : ''} onClick={() => setFactory('')}>
          All factories
        </button>
        {factories.map((f) => (
          <button key={f} className={factory === f ? 'active' : ''} onClick={() => setFactory(f)}>
            {f}
          </button>
        ))}
      </div>

      <h3>Down time per factory</h3>
      {data.by_factory.map((f) => (
        <Bar key={f.factory} label={`${f.factory} (${f.location})`} value={f.minutes} max={maxFactory} />
      ))}

      <h3>Down time per device type</h3>
      {data.by_device.map((d) => (
        <Bar key={d.device} label={d.device} value={d.minutes} max={maxDevice} />
      ))}

      <h3>Findings</h3>
      <ul>
        {data.findings.map((f) => (
          <li key={f}>{f}</li>
        ))}
      </ul>
      <p className="note">{data.source}</p>
    </div>
  )
}

function FinancialsView() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [company, setCompany] = useState('Microsoft')

  useEffect(() => {
    setError(null)
    fetch(`${API_URL}/api/financials`)
      .then((r) => {
        if (!r.ok) throw new Error(`API returned ${r.status}`)
        return r.json()
      })
      .then(setData)
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <p className="error">Could not load financial data: {error}. Is the API running at {API_URL}?</p>
  if (!data) return <p>Loading financial data…</p>

  const companies = Object.keys(data.companies)
  const info = data.companies[company]
  const years = Object.keys(info.years).sort()

  return (
    <div>
      <div className="filter-row">
        {companies.map((c) => (
          <button key={c} className={company === c ? 'active' : ''} onClick={() => setCompany(c)}>
            {c}
          </button>
        ))}
      </div>
      <p className="note">
        {company} — fiscal year ends {info.fiscal_year_end}. All figures in $ millions.
      </p>
      <table>
        <thead>
          <tr>
            <th>Year</th>
            <th>Revenue</th>
            <th>Net income</th>
            <th>Net margin</th>
            <th>Revenue growth</th>
            <th>Net income growth</th>
            <th>Equity</th>
            <th>ROA</th>
          </tr>
        </thead>
        <tbody>
          {years.map((y) => {
            const row = info.years[y]
            return (
              <tr key={y}>
                <td>{y}</td>
                <td>{fmtMillions(row.revenue)}</td>
                <td>{fmtMillions(row.net_income)}</td>
                <td>{row.net_margin_pct}%</td>
                <td>{row.revenue_growth_pct !== undefined ? `${row.revenue_growth_pct}%` : '—'}</td>
                <td>{row.net_income_growth_pct !== undefined ? `${row.net_income_growth_pct}%` : '—'}</td>
                <td>{fmtMillions(row.equity)}</td>
                <td>{row.roa_pct}%</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="note">{data.source}</p>
    </div>
  )
}

function ChatView() {
  const [messages, setMessages] = useState([
    {
      from: 'bot',
      text: 'Hi! Ask me about Microsoft, Tesla or Apple revenue, net income, margins or growth for 2023–2025.',
    },
  ])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)

  async function send(text) {
    const question = (text ?? input).trim()
    if (!question || busy) return
    setInput('')
    setBusy(true)
    setMessages((m) => [...m, { from: 'user', text: question }])
    try {
      const r = await fetch(`${API_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: question }),
      })
      if (!r.ok) throw new Error(`API returned ${r.status}`)
      const body = await r.json()
      setMessages((m) => [...m, { from: 'bot', text: body.reply }])
    } catch (e) {
      setMessages((m) => [
        ...m,
        { from: 'bot', text: `Could not reach the chatbot API at ${API_URL}: ${e.message}` },
      ])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <div className="chat-log">
        {messages.map((m, i) => (
          <div key={i} className={`chat-msg ${m.from}`}>
            {m.text}
          </div>
        ))}
      </div>
      <div className="chips">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button key={q} onClick={() => send(q)}>
            {q}
          </button>
        ))}
      </div>
      <form
        className="chat-form"
        onSubmit={(e) => {
          e.preventDefault()
          send()
        }}
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about revenue, net income, margins…"
          aria-label="Chat message"
        />
        <button type="submit" disabled={busy}>
          Send
        </button>
      </form>
      <p className="note">
        Rule-based prototype: keyword matching over the 2023–2025 10-K figures. No ML, no live data.
      </p>
    </div>
  )
}

const PHISH_SAMPLE = {
  sender: 'Mastercard IT Service Desk <support@mastercard-secure-login.com>',
  subject: 'URGENT: Your account will be suspended - verify now',
  body: 'Dear Customer, your account will be closed unless you act now. Click the link below to verify and enter your password.',
  links: 'https://bit.ly/verify-now',
  attachments: 'invoice.exe',
}

const LEGIT_SAMPLE = {
  sender: 'Abhi Yadav <abhiyadavj2006@gmail.com>',
  subject: 'Hackathon Rivals - weekly update',
  body: "Hi team, here are this week's updates from the hackathon platform. No action needed - see you at the next meetup.",
  links: '',
  attachments: '',
}

function PhishingView() {
  const [form, setForm] = useState({ sender: '', subject: '', body: '', links: '', attachments: '' })
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)

  function set(field, value) {
    setForm((f) => ({ ...f, [field]: value }))
  }

  function splitLines(value) {
    return value
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
  }

  async function analyse(e) {
    e.preventDefault()
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const r = await fetch(`${API_URL}/api/phishing/analyse`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sender: form.sender,
          subject: form.subject,
          body: form.body,
          links: splitLines(form.links),
          attachments: splitLines(form.attachments),
        }),
      })
      const body = await r.json()
      if (!r.ok) throw new Error(body.detail || `API returned ${r.status}`)
      setResult(body)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <p className="lede">
        Paste an email in and get a phishing-risk score (0–100) with the reasons behind it.
        Rule-based checks: urgency, sender mismatch, suspicious links, risky attachments.
      </p>
      <div className="filter-row">
        <button type="button" onClick={() => setForm(PHISH_SAMPLE)}>
          Load obvious phish sample
        </button>
        <button type="button" onClick={() => setForm(LEGIT_SAMPLE)}>
          Load legitimate sample
        </button>
      </div>
      <form onSubmit={analyse}>
        <div className="form-field">
          <label htmlFor="phish-sender">Sender</label>
          <input
            id="phish-sender"
            value={form.sender}
            onChange={(e) => set('sender', e.target.value)}
            placeholder="Display Name <user@example.com>"
            required
          />
        </div>
        <div className="form-field">
          <label htmlFor="phish-subject">Subject</label>
          <input
            id="phish-subject"
            value={form.subject}
            onChange={(e) => set('subject', e.target.value)}
            required
          />
        </div>
        <div className="form-field">
          <label htmlFor="phish-body">Body</label>
          <textarea
            id="phish-body"
            rows={5}
            value={form.body}
            onChange={(e) => set('body', e.target.value)}
            required
          />
        </div>
        <div className="form-field">
          <label htmlFor="phish-links">Links (one per line)</label>
          <textarea
            id="phish-links"
            rows={2}
            value={form.links}
            onChange={(e) => set('links', e.target.value)}
            placeholder="https://example.com/verify"
          />
        </div>
        <div className="form-field">
          <label htmlFor="phish-attachments">Attachments (one per line)</label>
          <textarea
            id="phish-attachments"
            rows={2}
            value={form.attachments}
            onChange={(e) => set('attachments', e.target.value)}
            placeholder="invoice.pdf"
          />
        </div>
        <button type="submit" disabled={busy}>
          {busy ? 'Analysing…' : 'Analyse email'}
        </button>
      </form>
      {error && <p className="error">Could not analyse: {error}</p>}
      {result && (
        <div>
          <div className="score-line">
            <span className="score">{result.score} / 100</span>
            <span className={`level level-${result.level.toLowerCase()}`}>{result.level} risk</span>
          </div>
          <h3>Why this score</h3>
          {result.reasons.length === 0 ? (
            <p>No phishing signals found.</p>
          ) : (
            <ul>
              {result.reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          )}
          <h3>What to do — Stop, Check, Report</h3>
          <ul>
            {result.advice.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

function DataScienceView() {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    fetch(`${API_URL}/api/datascience`)
      .then((r) => {
        if (!r.ok) throw new Error(`API returned ${r.status}`)
        return r.json()
      })
      .then(setData)
      .catch((e) => setError(e.message))
  }, [])

  if (error)
    return (
      <p className="error">
        Could not load data-science findings: {error}. Is the API running at {API_URL}?
      </p>
    )
  if (!data) return <p>Loading data-science findings…</p>

  const m = data.metrics
  return (
    <div>
      <p className="lede">
        {data.task} — model: <strong>{data.model}</strong>
      </p>
      <p className="note">
        Dataset: {data.dataset.rows_clean.toLocaleString('en-US')} cleaned rows (
        {data.dataset.rows_raw.toLocaleString('en-US')} raw), {data.dataset.features} features;
        train {data.dataset.train_rows.toLocaleString('en-US')} / test{' '}
        {data.dataset.test_rows.toLocaleString('en-US')}.
      </p>
      <table>
        <thead>
          <tr>
            <th>Metric (test set)</th>
            <th>Value</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Accuracy</td>
            <td>{m.accuracy_pct}%</td>
          </tr>
          <tr>
            <td>Precision</td>
            <td>{m.precision_pct}%</td>
          </tr>
          <tr>
            <td>Recall</td>
            <td>{m.recall_pct}%</td>
          </tr>
          <tr>
            <td>F1 score</td>
            <td>{m.f1}</td>
          </tr>
          <tr>
            <td>ROC-AUC</td>
            <td>{m.roc_auc}</td>
          </tr>
        </tbody>
      </table>
      <h3>Top features</h3>
      <ul>
        {data.top_features.map((f) => (
          <li key={f}>
            <code>{f}</code>
          </li>
        ))}
      </ul>
      <p className="warning">
        <strong>{data.recommendation}.</strong> {data.recommendation_reason}
      </p>
      <p className="note">{data.source}</p>
    </div>
  )
}

export default function App() {
  const [view, setView] = useState('downtime')
  return (
    <div className="app">
      <header>
        <h1>Skill Showcase</h1>
        <p>
          A working demo of the skills behind my certificates — telemetry downtime analysis, 10-K
          financials, a rule-based chatbot, a phishing-risk checker and a data-science model
          review. By Abhi Yadav.
        </p>
      </header>
      <nav className="tabs">
        <button className={view === 'downtime' ? 'active' : ''} onClick={() => setView('downtime')}>
          Downtime
        </button>
        <button className={view === 'financials' ? 'active' : ''} onClick={() => setView('financials')}>
          Financials
        </button>
        <button className={view === 'chat' ? 'active' : ''} onClick={() => setView('chat')}>
          Chatbot
        </button>
        <button className={view === 'phishing' ? 'active' : ''} onClick={() => setView('phishing')}>
          Phishing Check
        </button>
        <button
          className={view === 'datascience' ? 'active' : ''}
          onClick={() => setView('datascience')}
        >
          Data Science
        </button>
      </nav>
      <main>
        {view === 'downtime' && <DowntimeView />}
        {view === 'financials' && <FinancialsView />}
        {view === 'chat' && <ChatView />}
        {view === 'phishing' && <PhishingView />}
        {view === 'datascience' && <DataScienceView />}
      </main>
      <footer>
        <p>
          API: <code>{API_URL}</code> — set <code>VITE_API_URL</code> to point at a deployed API.
          Data is static, computed from my own simulation work (see the repo README).
        </p>
      </footer>
    </div>
  )
}
