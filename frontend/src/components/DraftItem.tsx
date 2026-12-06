import { useState } from 'react'
import * as api from '../api'
import { DIMENSION_LABELS } from '../constants'
import type { Deliverable, Draft, Flag, Match } from '../types'
import { Button, Card, Pill } from './Card'
import { MatchModal } from './MatchModal'
import { PreviewModal } from './PreviewModal'
import { Roadmap } from './Roadmap'
import { ScoreBadge, ScoreBar } from './ScoreBar'
import { Spinner } from './Spinner'

export type ItemUIState = {
  diagnosing: boolean
  flags: Flag[]
  matches: Match[] | null
  matchesLoading: boolean
  composingDesignerId: number | null
  messageText: string
  additionalComments: string
  sketches: File[]
  deliverable: Deliverable | null
  error: string | null
}

export function DraftItem({
  draft,
  index,
  ui,
  onPatchUi,
  onDiagnose,
  onFetchMatches,
  onStartCompose,
  onConfirmSelect,
  onRefresh,
}: {
  draft: Draft
  index: number
  ui: ItemUIState
  onPatchUi: (patch: Partial<ItemUIState>) => void
  onDiagnose: () => void
  onFetchMatches: () => void
  onStartCompose: (designerId: number) => void
  onConfirmSelect: () => void
  onRefresh: () => void
}) {
  const [showFinal, setShowFinal] = useState(false)
  const [previewOpen, setPreviewOpen] = useState(false)
  const [breakdownOpen, setBreakdownOpen] = useState(false)
  const [matchModalOpen, setMatchModalOpen] = useState(false)
  const delivered = draft.status === 'delivered'
  const imageUrl = showFinal && delivered ? api.deliverableFileUrl(draft.id) : api.draftFileUrl(draft.id)

  function handleMatchClick() {
    setMatchModalOpen(true)
    if (ui.matches === null) onFetchMatches()
  }

  return (
    <Card label={`Item ${index + 1}`}>
      <div className="flex flex-col gap-3">
        <Roadmap status={draft.status} />

        {ui.error && <div className="border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">{ui.error}</div>}

        <div className="flex flex-wrap items-center gap-3">
          <button onClick={() => setPreviewOpen(true)} className="h-28 w-28 shrink-0 border border-border">
            <img src={imageUrl} alt="Draft" className="h-full w-full object-cover" />
          </button>

          <div className="flex">
            <Pill active={!showFinal} onClick={() => setShowFinal(false)}>
              Preview
            </Pill>
            <Pill active={showFinal} disabled={!delivered} onClick={() => setShowFinal(true)}>
              Final
            </Pill>
          </div>

          <Button onClick={onDiagnose} disabled={ui.diagnosing}>
            {ui.diagnosing ? <Spinner /> : 'Diagnose'}
          </Button>

          {draft.overall_score != null && (
            <>
              <ScoreBadge score={draft.overall_score} />
              <Button variant="secondary" onClick={() => setBreakdownOpen((v) => !v)}>
                {breakdownOpen ? 'Hide breakdown' : 'Show breakdown'}
              </Button>
              <Button onClick={handleMatchClick}>Match</Button>
            </>
          )}
        </div>

        {breakdownOpen && draft.overall_score != null && (
          <div className="flex flex-col gap-3 border-t border-border pt-3">
            <div className="grid grid-cols-2 gap-3">
              {Object.entries(draft.dimension_scores ?? {}).map(([key, score]) => (
                <ScoreBar key={key} label={DIMENSION_LABELS[key] ?? key} score={score} />
              ))}
            </div>
            {ui.flags.length > 0 && (
              <ul className="flex flex-col gap-1 text-sm text-ink-muted">
                {ui.flags.map((flag) => (
                  <li key={flag.id}>
                    <span className="font-semibold text-ink">{flag.flag_type}</span> — {flag.detail}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {draft.selected_designer_id != null && (
          <div className="flex flex-col gap-2 border-t border-border pt-3">
            {draft.status === 'pending_review' && (
              <div className="border border-amber-500 bg-amber-50 p-3 text-sm text-amber-700">
                Held for a Fiverr team member to review before the freelancer is paid.
              </div>
            )}
            {ui.deliverable && (
              <div className="border-2 border-brand bg-brand/5 p-4 text-sm text-brand">
                {ui.deliverable.verified_badge && <div className="mb-1 font-bold">✓ Verified human-made</div>}
                {ui.deliverable.final_file_path.split('/').pop()}
              </div>
            )}
            <Button variant="secondary" onClick={onRefresh}>
              Refresh
            </Button>
          </div>
        )}
      </div>

      {previewOpen && <PreviewModal src={imageUrl} onClose={() => setPreviewOpen(false)} />}

      {matchModalOpen && (
        <MatchModal
          matches={ui.matches}
          matchesLoading={ui.matchesLoading}
          selectedDesignerId={draft.selected_designer_id}
          composingDesignerId={ui.composingDesignerId}
          messageText={ui.messageText}
          additionalComments={ui.additionalComments}
          sketches={ui.sketches}
          onStartCompose={onStartCompose}
          onMessageTextChange={(value) => onPatchUi({ messageText: value })}
          onAdditionalCommentsChange={(value) => onPatchUi({ additionalComments: value })}
          onSketchesChange={(files) => onPatchUi({ sketches: files })}
          onConfirmSelect={onConfirmSelect}
          onClose={() => setMatchModalOpen(false)}
        />
      )}
    </Card>
  )
}
