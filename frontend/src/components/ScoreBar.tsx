function colorFor(score: number): string {
  if (score >= 70) return 'bg-brand'
  if (score >= 40) return 'bg-amber-500'
  return 'bg-red-500'
}

function borderTextColorFor(score: number): string {
  if (score >= 70) return 'border-brand text-brand'
  if (score >= 40) return 'border-amber-500 text-amber-600'
  return 'border-red-500 text-red-600'
}

export function ScoreBar({ label, score }: { label: string; score: number }) {
  return (
    <div className="flex flex-col gap-1">
      <div className="flex items-center justify-between text-xs text-ink-muted">
        <span>{label}</span>
        <span className="font-semibold text-ink">{score}</span>
      </div>
      <div className="h-2 w-full border border-border bg-surface-muted">
        <div className={`h-full ${colorFor(score)}`} style={{ width: `${score}%` }} />
      </div>
    </div>
  )
}

export function OverallScore({ score }: { score: number }) {
  return (
    <div className="flex items-center gap-4 border border-border bg-surface-muted p-4">
      <div className={`flex h-16 w-16 shrink-0 items-center justify-center border-2 text-xl font-bold ${borderTextColorFor(score)}`}>
        {score}
      </div>
      <span className="text-sm text-ink-muted">Overall score</span>
    </div>
  )
}

// A compact badge for inline rows (next to Diagnose/Match) — same semantics
// as OverallScore (green/amber/red threshold), sized to match the 44px
// touch-target row it sits in.
export function ScoreBadge({ score }: { score: number }) {
  return (
    <div
      title="Overall score"
      className={`flex h-11 w-11 shrink-0 items-center justify-center border-2 text-sm font-bold ${borderTextColorFor(score)}`}
    >
      {score}
    </div>
  )
}
