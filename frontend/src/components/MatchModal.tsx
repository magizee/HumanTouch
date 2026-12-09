import type { Match } from '../types'
import { Button } from './Card'
import { DropZone } from './DropZone'
import { Spinner } from './Spinner'

export function MatchModal({
  matches,
  matchesLoading,
  selectedDesignerId,
  composingDesignerId,
  messageText,
  additionalComments,
  sketches,
  onStartCompose,
  onMessageTextChange,
  onAdditionalCommentsChange,
  onSketchesChange,
  onConfirmSelect,
  onClose,
}: {
  matches: Match[] | null
  matchesLoading: boolean
  selectedDesignerId: number | null | undefined
  composingDesignerId: number | null
  messageText: string
  additionalComments: string
  sketches: File[]
  onStartCompose: (designerId: number) => void
  onMessageTextChange: (value: string) => void
  onAdditionalCommentsChange: (value: string) => void
  onSketchesChange: (files: File[]) => void
  onConfirmSelect: () => void
  onClose: () => void
}) {
  return (
    <div data-tour="matches-overlay" className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-6" onClick={onClose}>
      <div
        data-tour="matches-dialog"
        role="dialog"
        aria-label="Matched freelancers"
        className="flex max-h-[80vh] w-full max-w-lg flex-col border border-border bg-surface"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-border p-4">
          <h2 className="text-sm font-semibold text-ink">Fiverr Match</h2>
          <Button variant="secondary" onClick={onClose}>
            Close
          </Button>
        </div>

        <div className="flex flex-col gap-3 overflow-y-auto p-4">
          {matchesLoading && (
            <div className="flex items-center justify-center gap-2 py-8 text-sm text-ink-muted">
              <Spinner muted /> Finding designers who match this draft's issues…
            </div>
          )}

          {matches && (
            <ul data-tour="matches-list" className="flex flex-col gap-2">
              {matches.map((match) => (
                <li
                  key={match.designer.id}
                  className="flex items-center justify-between border border-border px-3 py-2 text-sm"
                >
                  <div className="min-w-0 pr-3">
                    <p className="font-semibold">{match.designer.name} · {match.designer.rating.toFixed(1)}★</p>
                    <p className="text-ink-muted">{match.designer.role}</p>
                    <p className="mt-2 text-xs text-ink-muted">{match.explanation}</p>
                  </div>
                  <Button
                    variant="secondary"
                    onClick={() => onStartCompose(match.designer.id)}
                    disabled={selectedDesignerId === match.designer.id}
                  >
                    {selectedDesignerId === match.designer.id ? 'Selected' : 'Select'}
                  </Button>
                </li>
              ))}
            </ul>
          )}

          {composingDesignerId !== null && (
            <div data-tour="match-brief" className="flex flex-col gap-2 border border-border p-3">
              <textarea
                value={messageText}
                onChange={(e) => onMessageTextChange(e.target.value)}
                rows={6}
                className="border border-border p-2 text-sm"
              />
              <DropZone
                multiple
                label="Additional sketches (optional)"
                onFiles={onSketchesChange}
                fileNames={sketches.map((f) => f.name)}
              />
              <textarea
                value={additionalComments}
                onChange={(e) => onAdditionalCommentsChange(e.target.value)}
                placeholder="Additional comments"
                rows={3}
                className="border border-border p-2 text-sm"
              />
              <Button onClick={onConfirmSelect}>Confirm</Button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
