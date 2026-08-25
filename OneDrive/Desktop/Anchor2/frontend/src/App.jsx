import { useState } from 'react'
import ClaimEntry from './components/ClaimEntry'
import RiskMeter from './components/RiskMeter'

const EXAMPLE_SOURCE = `The Great Wall of China was built over many centuries, starting as early as the 7th century BC. It stretches over 13,000 miles. It was primarily built to protect Chinese states from invasions.`

const EXAMPLE_ANSWER = `The Great Wall of China stretches over 13,000 miles. It was built entirely in the 3rd century BC by the Ming dynasty. It was built to protect against invasions.`

// In local dev, the Vite proxy (vite.config.js) forwards /api to localhost:8000.
// In production, set VITE_API_BASE_URL to your deployed backend's URL.
const API_BASE = import.meta.env.VITE_API_BASE_URL || ''

export default function App() {
  const [source, setSource] = useState('')
  const [answer, setAnswer] = useState('')
  const [status, setStatus] = useState('idle') // idle | loading | done | error
  const [result, setResult] = useState(null)
  const [errorMsg, setErrorMsg] = useState('')

  const loadExample = () => {
    setSource(EXAMPLE_SOURCE)
    setAnswer(EXAMPLE_ANSWER)
  }

  const submit = async (e) => {
    e.preventDefault()
    setStatus('loading')
    setErrorMsg('')
    try {
      const res = await fetch(`${API_BASE}/api/check`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ source, answer }),
      })
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || `Request failed with status ${res.status}`)
      }
      setResult(data)
      setStatus('done')
    } catch (err) {
      setErrorMsg(err.message || 'Something went wrong reaching the verifier.')
      setStatus('error')
    }
  }

  const canSubmit = source.trim().length > 0 && answer.trim().length > 0 && status !== 'loading'

  return (
    <div className="min-h-screen">
      <div className="max-w-5xl mx-auto px-6 py-16">
        {/* Header */}
        <header className="mb-14">
          <div className="flex items-baseline gap-3 mb-2">
            <h1 className="font-display text-4xl font-semibold tracking-tight" style={{ color: 'var(--paper)' }}>
              Anchor
            </h1>
            <span className="font-mono text-[11px] uppercase tracking-[0.15em] px-2 py-0.5 rounded-sm" style={{ color: 'var(--brass)', border: '1px solid var(--brass-dim)' }}>
              v0.1
            </span>
          </div>
          <p className="text-lg" style={{ color: 'var(--paper-dim)' }}>
            Ground every claim to its source. Nothing drifts unchecked.
          </p>
        </header>

        {/* Input desk */}
        <form onSubmit={submit} className="mb-10">
          <div className="grid md:grid-cols-2 gap-5 mb-5">
            <div>
              <label className="font-mono text-[11px] uppercase tracking-[0.12em] mb-2 block" style={{ color: 'var(--brass)' }}>
                Source document
              </label>
              <textarea
                value={source}
                onChange={(e) => setSource(e.target.value)}
                placeholder="Paste the ground-truth document or context here..."
                rows={9}
                className="ledger-lines w-full rounded-md p-4 text-sm leading-7 resize-none focus:outline-none"
                style={{
                  background: 'var(--panel)',
                  border: '1px solid var(--panel-border)',
                  color: 'var(--paper)',
                }}
              />
            </div>
            <div>
              <label className="font-mono text-[11px] uppercase tracking-[0.12em] mb-2 block" style={{ color: 'var(--brass)' }}>
                Answer to verify
              </label>
              <textarea
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
                placeholder="Paste the LLM's answer you want fact-checked against the source..."
                rows={9}
                className="ledger-lines w-full rounded-md p-4 text-sm leading-7 resize-none focus:outline-none"
                style={{
                  background: 'var(--panel)',
                  border: '1px solid var(--panel-border)',
                  color: 'var(--paper)',
                }}
              />
            </div>
          </div>

          <div className="flex items-center gap-4">
            <button
              type="submit"
              disabled={!canSubmit}
              className="font-mono text-[13px] uppercase tracking-[0.1em] font-medium px-6 py-3 rounded-md transition-all disabled:opacity-40 disabled:cursor-not-allowed"
              style={{
                background: canSubmit ? 'var(--brass)' : 'var(--panel-border)',
                color: canSubmit ? 'var(--ink)' : 'var(--muted)',
              }}
            >
              {status === 'loading' ? 'Verifying…' : 'Verify claims →'}
            </button>
            <button
              type="button"
              onClick={loadExample}
              className="font-mono text-[12px] uppercase tracking-[0.1em]"
              style={{ color: 'var(--paper-dim)' }}
            >
              Load example
            </button>
          </div>
        </form>

        {/* Error state */}
        {status === 'error' && (
          <div
            className="rounded-md p-4 mb-10 text-sm"
            style={{ background: 'rgba(193, 84, 60, 0.1)', border: '1px solid var(--alert-dim)', color: 'var(--alert)' }}
          >
            <strong className="font-mono uppercase text-xs tracking-wide">Verification failed —</strong> {errorMsg}
          </div>
        )}

        {/* Results dossier */}
        {status === 'done' && result && (
          <section>
            <div className="flex items-center justify-between mb-6 pb-4" style={{ borderBottom: '1px solid var(--panel-border)' }}>
              <div>
                <h2 className="font-display text-xl font-semibold" style={{ color: 'var(--paper)' }}>
                  Dossier
                </h2>
                <p className="font-mono text-xs mt-1" style={{ color: 'var(--muted)' }}>
                  {result.summary.total} claim{result.summary.total !== 1 ? 's' : ''} examined in {result.elapsed_seconds}s
                </p>
              </div>
              <RiskMeter riskScore={result.summary.risk_score} />
            </div>

            {result.claims.length === 0 ? (
              <p className="text-sm italic" style={{ color: 'var(--muted)' }}>
                No checkable claims were found in that answer.
              </p>
            ) : (
              <div>
                {result.claims.map((c, i) => (
                  <ClaimEntry key={i} index={i} claim={c.claim} verdict={c.verdict} reason={c.reason} />
                ))}
              </div>
            )}
          </section>
        )}

        {/* Footer */}
        <footer className="mt-20 pt-6 font-mono text-[11px]" style={{ borderTop: '1px solid var(--panel-border)', color: 'var(--muted)' }}>
          Verifier model runs on Groq. Grounded checking only — a claim can be true and still read UNVERIFIABLE if the source doesn't say it.
        </footer>
      </div>
    </div>
  )
}
