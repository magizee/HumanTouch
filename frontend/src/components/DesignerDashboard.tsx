import { useEffect, useState } from 'react'
import * as api from '../api'
import { DIMENSION_LABELS } from '../constants'
import type { CheckResult, Draft } from '../types'
import { Button, Card } from './Card'
import { DropZone } from './DropZone'
import { ScoreBar } from './ScoreBar'

const AWAITING_REVISION_STATUSES = new Set(['matched', 'in_revision', 'needs_revision'])

export function DesignerDashboard({ active }: { active: boolean }) {
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [files, setFiles] = useState<Record<number, File>>({})
  const [evidenceFiles, setEvidenceFiles] = useState<Record<number, File[]>>({})
  const [results, setResults] = useState<Record<number, CheckResult>>({})
  const [error, setError] = useState<string | null>(null)

  async function refresh() {
    setError(null)
    try {
      const all = await api.listDrafts()
      setDrafts(all.filter((d) => AWAITING_REVISION_STATUSES.has(d.status)))
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  // Both dashboards stay mounted (so the User tab keeps its state across
  // switches) — so the inbox has to re-fetch whenever this tab becomes
  // active, not just once on first mount.
  useEffect(() => {
    if (active) refresh()
  }, [active])

  async function handleSubmit(draft: Draft) {
    const file = files[draft.id]
    if (!file || !draft.selected_designer_id) return
    setError(null)
    try {
      const revision = await api.submitRevision(
        draft.id,
        draft.selected_designer_id,
        file,
        evidenceFiles[draft.id] ?? [],
      )
      const result = await api.checkRevision(revision.id)
      setResults((prev) => ({ ...prev, [draft.id]: result }))
      refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  return (
    <div className="flex flex-col gap-4">
      {error && <div className="border border-red-300 bg-red-50 px-4 py-2 text-sm text-red-700">{error}</div>}

      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-ink">Inbox</h2>
        <Button variant="secondary" onClick={refresh}>
          Refresh
        </Button>
      </div>

      {drafts.map((draft) => {
        const wantsHumanMade = draft.authenticity_preference === 'human_made'
        const result = results[draft.id]

        return (
          <Card key={draft.id} label={`Draft ${draft.id}`}>
            <div className="flex flex-col gap-3">
              <button onClick={() => {}} className="h-32 w-32 border border-border">
                <img src={api.draftFileUrl(draft.id)} alt="Draft" className="h-full w-full object-cover" />
              </button>

              {wantsHumanMade && (
                <div className="border border-amber-400 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-700">
                  Buyer wants human-made work verified — upload sketches, layered-file exports, or edit-history
                  screenshots below so it can be checked against your final file.
                </div>
              )}

              {draft.message_text && (
                <div className="whitespace-pre-wrap border border-border bg-surface-muted p-3 text-sm text-ink">
                  {draft.message_text}
                </div>
              )}

              {draft.overall_score != null && (
                <div className="grid grid-cols-2 gap-2">
                  {Object.entries(draft.dimension_scores ?? {}).map(([key, score]) => (
                    <ScoreBar key={key} label={DIMENSION_LABELS[key] ?? key} score={score} />
                  ))}
                </div>
              )}

              <DropZone
                label="Final file"
                onFiles={(files) => setFiles((prev) => ({ ...prev, [draft.id]: files[0] }))}
                fileNames={files[draft.id] ? [files[draft.id].name] : undefined}
              />

              {wantsHumanMade && (
                <DropZone
                  multiple
                  label="Process evidence (sketches, layers, edit history)"
                  onFiles={(files) => setEvidenceFiles((prev) => ({ ...prev, [draft.id]: files }))}
                  fileNames={(evidenceFiles[draft.id] ?? []).map((f) => f.name)}
                />
              )}

              <Button onClick={() => handleSubmit(draft)} disabled={!files[draft.id]}>
                Submit
              </Button>

              {result && (
                <div className="text-sm font-semibold">
                  {result.review_status ? (
                    <span
                      className={
                        result.review_status === 'verified'
                          ? 'text-brand'
                          : result.review_status === 'pending_review'
                            ? 'text-amber-600'
                            : 'text-red-600'
                      }
                    >
                      {result.review_status === 'pending_review'
                        ? 'Held for Fiverr staff review'
                        : result.review_status}
                    </span>
                  ) : (
                    <span className={result.result === 'pass' ? 'text-brand' : 'text-red-600'}>{result.result}</span>
                  )}
                </div>
              )}
            </div>
          </Card>
        )
      })}
    </div>
  )
}
