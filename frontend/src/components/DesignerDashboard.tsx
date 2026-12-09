import { useEffect, useState } from 'react'
import * as api from '../api'
import { AWAITING_REVISION_STATUSES } from '../constants'
import type { Designer, Draft, ReviewSubmission } from '../types'
import { Button, Card, Pill } from './Card'
import { DropZone } from './DropZone'
import { IssueChecklist } from './IssueChecklist'
import { tourProgress } from './tourProgress'
import { PreviewModal } from './PreviewModal'

export function DesignerDashboard({ active }: { active: boolean }) {
  const [designers, setDesigners] = useState<Designer[]>([])
  const [designerId, setDesignerId] = useState<number | null>(null)
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [submissions, setSubmissions] = useState<ReviewSubmission[]>([])
  const [files, setFiles] = useState<Record<number, File>>({})
  const [evidenceFiles, setEvidenceFiles] = useState<Record<number, File[]>>({})
  const [checking, setChecking] = useState<Record<number, boolean>>({})
  const [error, setError] = useState<string | null>(null)
  const [preview, setPreview] = useState<string | null>(null)

  async function refresh() {
    try {
      const [roster, all, revisions] = await Promise.all([api.listDesigners(), api.listDrafts(), api.listRevisions()])
      setDesigners(roster)
      setDrafts(all)
      setSubmissions(revisions)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  useEffect(() => {
    if (!active) return
    void refresh()
    const timer = window.setInterval(refresh, 3000)
    window.addEventListener('revision-checked', refresh)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener('revision-checked', refresh)
    }
  }, [active])

  const selectedId = designerId ?? designers[0]?.id
  const selectedDesigner = designers.find((designer) => designer.id === selectedId)
  const inbox = drafts.filter((draft) => draft.selected_designer_id === selectedId &&
    (AWAITING_REVISION_STATUSES.has(draft.status) || draft.status === 'pending_review'))
  const latest = new Map<number, ReviewSubmission>()
  for (const submission of submissions) {
    if (!latest.has(submission.draft_id)) latest.set(submission.draft_id, submission)
  }
  const history = submissions.filter((submission) => submission.designer_id === selectedId)

  async function handleSubmit(draft: Draft) {
    const file = files[draft.id]
    if (!file || !selectedId || checking[draft.id]) return
    setChecking((previous) => ({ ...previous, [draft.id]: true }))
    setError(null)
    try {
      const revision = await api.submitRevision(draft.id, selectedId, file, evidenceFiles[draft.id] ?? [])
      await api.checkRevision(revision.id)
      tourProgress('revision')
      setFiles((previous) => {
        const next = { ...previous }
        delete next[draft.id]
        return next
      })
      window.dispatchEvent(new Event('revision-checked'))
      await refresh()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setChecking((previous) => ({ ...previous, [draft.id]: false }))
    }
  }

  async function handleUseSample(draftId: number, kind: 'final' | 'needs-revision') {
    try {
      const file = await api.sampleRevisionFile(kind)
      setFiles((previous) => ({ ...previous, [draftId]: file }))
    } catch (err) { setError(err instanceof Error ? err.message : String(err)) }
  }

  return (
    <div data-tour="designer-page" className="flex w-full flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-ink">Designer inboxes</h1>
        <Button variant="secondary" onClick={refresh}>Refresh</Button>
      </div>
      <div data-tour="designer-inboxes" className="flex flex-wrap gap-2" aria-label="Designer inboxes">
        {designers.map((designer) => {
          const assigned = drafts.filter((draft) => draft.selected_designer_id === designer.id && draft.status !== 'delivered').length
          const flagged = submissions.filter((submission) => submission.designer_id === designer.id && submission.review_status === 'pending_review').length
          return <Pill key={designer.id} active={selectedId === designer.id} onClick={() => setDesignerId(designer.id)}>
            {designer.name} · {assigned}{flagged > 0 ? ` · ${flagged} flagged` : ''}
          </Pill>
        })}
      </div>
      <p className="text-sm text-ink-muted">{selectedDesigner?.role}</p>
      {error && <div role="alert" className="border border-red-300 bg-red-50 p-3 text-red-700">{error}</div>}
      {inbox.length === 0 && <div className="border border-border bg-surface p-8 text-ink-muted">No drafts awaiting action in this inbox.</div>}
      <div data-tour="designer-submissions" className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        {inbox.map((draft) => {
          const submission = latest.get(draft.id)
          const pending = draft.status === 'pending_review'
          return <Card key={draft.id} label={`Draft ${draft.id}`}>
            <div className="flex flex-col gap-4">
              {draft.authenticity_preference === 'human_made' && <div className="border border-amber-400 bg-amber-50 p-3 text-sm text-amber-800">
                <p className="font-semibold">⚠ Human-made artwork required</p>
                <p className="mt-1">The customer wants human-created work. Include sketches, layers, or edit history to support your process.</p>
              </div>}
              {pending && <div role="alert" className="border border-amber-400 bg-amber-50 p-3 text-sm text-amber-800">
                {submission?.ai_likelihood == null ? 'The automatic AI check is unavailable. An employee must review this submission before delivery.' : `Warning: your submission was flagged at ${submission.ai_likelihood}% AI likelihood, above the 20% limit. An employee must review it before delivery.`}
              </div>}
              {draft.status === 'needs_revision' && submission?.review_status === 'rejected' &&
                <div role="alert" className="border border-red-300 bg-red-50 p-3 text-sm text-red-700">An employee returned your flagged submission. Please revise and resubmit.</div>}
              {submission?.assessment?.review_reason && <p className="text-sm font-semibold">Review reason: {submission.assessment.review_reason}</p>}
              {submission?.assessment?.review_notes && <p className="whitespace-pre-wrap border border-border p-3 text-sm">Employee feedback: {submission.assessment.review_notes}</p>}
              <IssueChecklist assessment={submission?.assessment} />
              <div className="flex gap-4">
                <button onClick={() => setPreview(api.draftFileUrl(draft.id))} className="flex flex-col gap-2 text-sm">
                  <img src={api.draftFileUrl(draft.id)} alt="Original draft" className="h-36 w-36 border border-border object-contain" />Original draft
                </button>
                {submission && <button onClick={() => setPreview(api.revisionFileUrl(submission.id))} className="flex flex-col gap-2 text-sm">
                  <img src={api.revisionFileUrl(submission.id)} alt="Designer submission" className="h-36 w-36 border border-border object-contain" />Your submission
                </button>}
              </div>
              {draft.message_text && <p className="whitespace-pre-wrap border border-border p-3 text-sm">{draft.message_text}</p>}
              {!pending && <>
                {draft.customer_name === 'Maria (sample café)' && <div className="flex flex-wrap gap-2">
                  <Button variant="secondary" disabled={checking[draft.id]} onClick={() => handleUseSample(draft.id, 'needs-revision')}>Use unfinished sample</Button>
                  <Button variant="secondary" disabled={checking[draft.id]} onClick={() => handleUseSample(draft.id, 'final')}>Use finished café sample</Button>
                </div>}
                <DropZone label="Upload revised final work" onFiles={(items) => setFiles((previous) => ({ ...previous, [draft.id]: items[0] }))} fileNames={files[draft.id] ? [files[draft.id].name] : undefined} />
                {draft.authenticity_preference === 'human_made' && <DropZone multiple label="Process evidence (optional)" onFiles={(items) => setEvidenceFiles((previous) => ({ ...previous, [draft.id]: items }))} fileNames={(evidenceFiles[draft.id] ?? []).map((file) => file.name)} />}
                <Button onClick={() => handleSubmit(draft)} disabled={!files[draft.id] || checking[draft.id]}>{checking[draft.id] ? 'Checking final work…' : 'Submit'}</Button>
              </>}
            </div>
          </Card>
        })}
      </div>
      {history.length > 0 && <div className="flex flex-col gap-2">
        <h2 className="font-semibold">Submission history</h2>
        {history.map((submission) => <div key={submission.id} className="flex flex-wrap items-center justify-between gap-3 border border-border bg-surface p-3 text-sm">
          <span>Draft {submission.draft_id} · {submission.ai_likelihood ?? '—'}% AI likelihood · {submission.review_status?.replaceAll('_', ' ') ?? 'Awaiting check'}{submission.assessment?.review_notes ? ` · ${submission.assessment.review_notes}` : ''}</span>
          <Button variant="secondary" onClick={() => setPreview(api.revisionFileUrl(submission.id))}>Preview submission</Button>
        </div>)}
      </div>}
      {preview && <PreviewModal src={preview} onClose={() => setPreview(null)} />}
    </div>
  )
}
