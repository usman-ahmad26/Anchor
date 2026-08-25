export default function RiskMeter({ riskScore }) {
  const pct = Math.round(riskScore * 100)
  const color =
    riskScore < 0.15 ? 'var(--verified)' :
    riskScore < 0.4 ? 'var(--brass)' :
    'var(--alert)'

  return (
    <div className="flex items-center gap-3 w-full max-w-xs">
      <span className="font-mono text-[11px] uppercase tracking-[0.12em]" style={{ color: 'var(--paper-dim)' }}>
        Risk
      </span>
      <div
        className="flex-1 h-2 rounded-full overflow-hidden relative"
        style={{ background: 'var(--panel-border)' }}
        role="meter"
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Hallucination risk score"
      >
        <div
          className="h-full rounded-full transition-all duration-700 ease-out"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
      <span className="font-mono text-sm font-semibold tabular-nums" style={{ color }}>
        {pct}%
      </span>
    </div>
  )
}
