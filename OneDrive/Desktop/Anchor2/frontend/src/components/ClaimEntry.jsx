import VerdictStamp from './VerdictStamp'

export default function ClaimEntry({ index, claim, verdict, reason }) {
  return (
    <div
      className="flex gap-4 py-5 px-1 items-start"
      style={{ borderBottom: '1px solid var(--panel-border)' }}
    >
      <span
        className="font-mono text-xs pt-1.5 w-6 text-right shrink-0 tabular-nums"
        style={{ color: 'var(--muted)' }}
      >
        {String(index + 1).padStart(2, '0')}
      </span>

      <div className="flex-1 min-w-0">
        <p className="leading-relaxed" style={{ color: 'var(--paper)' }}>
          {claim}
        </p>
        {reason && (
          <p className="mt-1.5 text-sm leading-relaxed" style={{ color: 'var(--paper-dim)' }}>
            <span className="font-mono text-xs mr-1.5" style={{ color: 'var(--muted)' }}>&rarr;</span>
            {reason}
          </p>
        )}
      </div>

      <VerdictStamp verdict={verdict} />
    </div>
  )
}
