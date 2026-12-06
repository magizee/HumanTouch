import { ROADMAP_STAGES, roadmapProgress } from '../constants'

export function Roadmap({ status }: { status: string | undefined }) {
  const { currentIndex, complete } = roadmapProgress(status)

  return (
    <div className="flex border border-border bg-surface">
      {ROADMAP_STAGES.map((stage, i) => {
        const done = complete || i < currentIndex
        const active = !complete && i === currentIndex
        return (
          <div
            key={stage}
            className={`flex-1 border-r border-border px-3 py-1.5 text-center text-xs font-semibold last:border-r-0 ${
              complete
                ? 'bg-brand text-white'
                : active
                  ? 'bg-ink text-white'
                  : done
                    ? 'bg-surface-muted text-ink-muted'
                    : 'text-ink-muted/60'
            }`}
          >
            {stage}
          </div>
        )
      })}
    </div>
  )
}
