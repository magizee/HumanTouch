import { useEffect, useState } from 'react'
import * as api from '../api'
import { DIMENSION_LABELS } from '../constants'
import type { Deliverable, Draft, Flag, Match } from '../types'
import { Button, Card, Pill } from './Card'
import { IssueChecklist } from './IssueChecklist'
import { MatchModal } from './MatchModal'
import { PreviewModal } from './PreviewModal'
import { Roadmap } from './Roadmap'
import { ScoreBadge, ScoreBar } from './ScoreBar'
import { tourProgress } from './tourProgress'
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
  onFetchMatches,
  onStartCompose,
  onConfirmSelect,
  onRefresh,
}: {
  draft: Draft
  index: number
  ui: ItemUIState
  onPatchUi: (patch: Partial<ItemUIState>) => void
  onFetchMatches: () => void
  onStartCompose: (designerId: number) => void
  onConfirmSelect: () => void
  onRefresh: () => void
}) {
  const [previewChoice, setPreviewChoice] = useState<boolean | null>(null)
  const [previewSource, setPreviewSource] = useState<string | null>(null)
  const [breakdownOpen, setBreakdownOpen] = useState(false)
  const [matchModalOpen, setMatchModalOpen] = useState(false)
  useEffect(() => {
    function closeAfterSelection(event: Event) {
      if ((event as CustomEvent<string>).detail === 'match') setMatchModalOpen(false)
    }
    window.addEventListener('walkthrough-action', closeAfterSelection)
    return () => window.removeEventListener('walkthrough-action', closeAfterSelection)
  }, [])
  const delivered = draft.status === 'delivered'
  const showFinal = delivered && (previewChoice ?? true)
  const previewScore = showFinal ? draft.dimension_scores.final_overall_score : draft.overall_score
  const previewScores = Object.fromEntries(Object.entries(draft.dimension_scores ?? {})
    .filter(([key]) => showFinal ? key.startsWith('final_') && !['final_ai_generated', 'final_overall_score'].includes(key) : key !== 'ai_generated' && !key.startsWith('final_'))
    .map(([key, value]) => [showFinal ? key.slice(6) : key, value]))
  const imageUrl = showFinal && delivered ? api.deliverableFileUrl(draft.id) : api.draftFileUrl(draft.id)

  function handleMatchClick() {
    setMatchModalOpen(true)
    tourProgress('matches-opened')
    if (ui.matches === null && !ui.matchesLoading) onFetchMatches()
  }

  return (
    <Card label={`Item ${index + 1}`}>
      <div className="flex flex-col gap-3">
        <Roadmap status={draft.status} />
        {draft.customer_name === 'Maria (sample café)' && <div className="border border-border bg-surface-muted p-3 text-sm">
          <p className="font-semibold">Maria’s café · A logo for paper cups</p>
          <p className="mt-1 text-ink-muted">Find a specialist to make the artwork print-ready. Their inbox includes sample revisions to try.</p>
        </div>}

        {ui.error && <div className="border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">{ui.error}</div>}

        <div className="flex items-start gap-4">
          <button onClick={() => setPreviewSource(imageUrl)} className="h-40 w-40 shrink-0 border border-border">
            <img src={imageUrl} alt="Draft" className="h-full w-full object-cover" />
          </button>

          <div className="flex flex-col gap-2">
            <div className="flex">
              <Pill active={!showFinal} onClick={() => setPreviewChoice(false)}>
                Preview
              </Pill>
              <Pill
                active={showFinal}
                disabled={!delivered}
                onClick={() => { setPreviewChoice(true); tourProgress('comparison') }}
                title={delivered ? undefined : 'Available once delivered'}
              >
                Final
              </Pill>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {ui.diagnosing && (
                <span className="flex items-center gap-2 text-sm text-ink-muted">
                  <Spinner muted /> Diagnosing & matching…
                </span>
              )}

              {!ui.diagnosing && previewScore != null && (
                <>
                  <ScoreBadge score={previewScore} />
                  <Button tourId="scores" variant="secondary" onClick={() => { setBreakdownOpen((value) => !value); if (!breakdownOpen) tourProgress('diagnosis') }}>
                    {breakdownOpen ? 'Hide breakdown' : 'Show breakdown'}
                  </Button>
                  {!delivered && <Button tourId="matches" onClick={handleMatchClick}>See my matched freelancers</Button>}
                </>
              )}
            </div>
          </div>
        </div>

        {draft.dimension_scores?.ai_generated != null && (
          <div className="border-t border-border pt-3 text-sm text-ink-muted">
            <p className="font-semibold text-ink">AI detection</p>
            <p>Original draft: {draft.dimension_scores.ai_generated}% AI likelihood</p>
            {draft.dimension_scores.final_ai_generated != null && (
              <p>Final work: {draft.dimension_scores.final_ai_generated}% AI likelihood</p>
            )}

          </div>
        )}

        <p className="text-xs text-ink-muted">Intended size: {draft.use_case_size_mm} mm</p>
        {delivered && <div data-tour="comparison" className="border-t border-border pt-4">
          <h3 className="mb-3 font-semibold">Before & after</h3>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {[{ label: 'Original draft', src: api.draftFileUrl(draft.id), score: draft.overall_score },
              { label: 'Human-finished work', src: api.deliverableFileUrl(draft.id), score: draft.dimension_scores.final_overall_score }].map((item) => <div key={item.label} className="border border-border bg-surface-muted p-3">
                <button className="w-full" onClick={() => setPreviewSource(item.src)}><img src={item.src} alt={item.label} className="h-48 w-full object-contain" /></button>
                <div className="mt-3 flex items-center justify-between gap-2 text-sm"><span>{item.label}</span><span className="font-semibold">{item.score}/100</span></div>
              </div>)}
          </div>
        </div>}
        <IssueChecklist assessment={draft.latest_assessment} />
        {delivered && <p className="border border-brand bg-brand/5 p-3 text-sm text-brand">{draft.latest_assessment?.employee_override ? 'Your artwork was approved by an employee with production warnings on record' : draft.latest_assessment?.production_ready ? 'Your finished artwork passed production checks' : 'Your finished artwork was approved'}{draft.latest_assessment?.review_notes ? ` and was approved by our team: ${draft.latest_assessment.review_notes}` : ' and is ready to use.'}</p>}

        {breakdownOpen && previewScore != null && (
          <div className="flex flex-col gap-3 border-t border-border pt-3">
            <div className="grid grid-cols-2 gap-3 xl:grid-cols-3">
              {Object.entries(previewScores).map(([key, score]) => (
                <ScoreBar key={key} label={DIMENSION_LABELS[key] ?? key} score={score} />
              ))}
            </div>
            {!showFinal && ui.flags.length > 0 && (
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

      {previewSource && <PreviewModal src={previewSource} onClose={() => { setPreviewSource(null); if (delivered) tourProgress('comparison') }} />}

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
          onClose={() => { setMatchModalOpen(false); tourProgress('matches-closed') }}
        />
      )}
    </Card>
  )
}
