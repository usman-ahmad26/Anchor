const VERDICT_CONFIG = {
  SUPPORTED: {
    label: 'Supported',
    color: 'var(--verified)',
    dim: 'var(--verified-dim)',
    rotate: '-4deg',
  },
  CONTRADICTED: {
    label: 'Contradicted',
    color: 'var(--alert)',
    dim: 'var(--alert-dim)',
    rotate: '3deg',
  },
  UNVERIFIABLE: {
    label: 'Unverifiable',
    color: 'var(--muted)',
    dim: 'var(--muted-dim)',
    rotate: '-2deg',
  },
}

export default function VerdictStamp({ verdict }) {
  const config = VERDICT_CONFIG[verdict] ?? VERDICT_CONFIG.UNVERIFIABLE

  return (
    <div
      className="inline-flex items-center justify-center shrink-0 select-none"
      style={{ transform: `rotate(${config.rotate})` }}
      aria-label={`Verdict: ${config.label}`}
    >
      <div
        className="font-mono text-[11px] font-semibold tracking-[0.12em] uppercase px-3 py-1.5 rounded-sm"
        style={{
          color: config.color,
          border: `1.5px solid ${config.color}`,
          boxShadow: `0 0 0 1px ${config.dim} inset, 0 0 12px -4px ${config.color}`,
          background: 'rgba(0,0,0,0.15)',
        }}
      >
        {config.label}
      </div>
    </div>
  )
}
