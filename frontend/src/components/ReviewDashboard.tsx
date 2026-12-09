import { useEffect, useState } from 'react'
import * as api from '../api'
import type { ReviewSubmission } from '../types'
import { Button, Card, Pill } from './Card'
import { IssueChecklist } from './IssueChecklist'
import { tourProgress } from './tourProgress'
import { PreviewModal } from './PreviewModal'

export function ReviewDashboard({ active }: { active: boolean }) {
  const [submissions, setSubmissions] = useState<ReviewSubmission[]>([])
  const [showHistory, setShowHistory] = useState(false)
  const [busyId, setBusyId] = useState<number | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [feedback, setFeedback] = useState<Record<number, { notes: string; reason: string }>>({})
  const [error, setError] = useState<string | null>(null)

  async function refresh() {
    try { setSubmissions(await api.listRevisions()) }
    catch (err) { setError(err instanceof Error ? err.message : String(err)) }
  }
  useEffect(() => {
    if (!active) return
    void refresh()
    const timer = window.setInterval(refresh, 3000)
    return () => window.clearInterval(timer)
  }, [active])

  async function decide(id: number, approve: boolean) {
    setBusyId(id)
    setError(null)
    try {
      await api.reviewRevision(id, approve, feedback[id]?.notes, feedback[id]?.reason)
      window.dispatchEvent(new Event('revision-checked'))
      await refresh()
      tourProgress(approve ? 'review' : 'review-rejected')
    } catch (err) { setError(err instanceof Error ? err.message : String(err)) }
    finally { setBusyId(null) }
  }

  const pending = submissions.filter((submission) => submission.review_status === 'pending_review')
  const visible = showHistory ? submissions.filter((submission) => submission.review_status !== 'pending_review') : pending
  return <div data-tour="review-page" className="flex flex-col gap-6">
    <div className="flex items-center justify-between gap-4">
      <div><h1 className="text-2xl font-bold">Employee review</h1>
        <p className="mt-2 text-sm text-ink-muted">Designer work above 20% AI likelihood is held here before delivery.</p></div>
      <Button variant="secondary" onClick={refresh}>Refresh</Button>
    </div>
    <div className="flex gap-2">
      <Pill active={!showHistory} onClick={() => setShowHistory(false)}>Needs review ({pending.length})</Pill>
      <Pill active={showHistory} onClick={() => setShowHistory(true)}>Submission history</Pill>
    </div>
    {error && <div role="alert" className="border border-red-300 bg-red-50 p-3 text-red-700">{error}</div>}
    {visible.length === 0 && <p className="border border-border bg-surface p-8 text-ink-muted">{showHistory ? 'No submission history yet.' : 'No submissions awaiting review.'}</p>}
    {visible.map((submission) => <Card key={submission.id} label={`Draft ${submission.draft_id} · Submission ${submission.id} · ${submission.designer_name}`}>
      <div className="flex flex-col gap-4">
        <p className="text-sm text-ink-muted">{submission.ai_likelihood ?? '—'}% AI likelihood · {submission.review_status?.replaceAll('_', ' ') ?? 'Awaiting check'}</p>
        <div data-tour="review-comparison" className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {[{ label: 'Original draft', url: api.draftFileUrl(submission.draft_id), score: submission.original_score },
            { label: 'Designer final submission', url: api.revisionFileUrl(submission.id), score: submission.final_score }].map((item) =>
            <button key={item.label} onClick={() => setPreview(item.url)} className="border border-border bg-surface-muted p-3 text-left">
              <img src={item.url} alt={item.label} className="h-64 w-full object-contain" />
              <p className="mt-2 text-sm font-semibold">{item.label}{item.score != null ? ` · Score ${item.score}` : ''}</p>
              <p className="text-xs text-ink-muted">Click to enlarge</p>
            </button>)}
        </div>
        {submission.evidence_count > 0 && <div className="flex flex-wrap gap-3">
          {Array.from({ length: submission.evidence_count }, (_, index) => <button key={index} onClick={() => setPreview(api.evidenceFileUrl(submission.id, index))}>
            <img src={api.evidenceFileUrl(submission.id, index)} alt={`Process evidence ${index + 1}`} className="h-28 w-28 border border-border object-contain" />
            <span className="text-xs text-ink-muted">Process evidence {index + 1}</span>
          </button>)}
        </div>}
        {submission.assessment.detector_unavailable && <p className="text-sm text-amber-700">Automatic AI check unavailable. Please review the artwork and process evidence before making a decision.</p>}
        <IssueChecklist assessment={submission.assessment} />
        {submission.assessment?.review_notes && <p className="text-sm text-ink-muted">Employee feedback: {submission.assessment.review_notes}</p>}
        {submission.review_status === 'pending_review' && <>
          <label data-tour="review-feedback" className="text-sm">Review reason
            <select value={feedback[submission.id]?.reason ?? ''} onChange={(event) => setFeedback((previous) => ({ ...previous, [submission.id]: { notes: previous[submission.id]?.notes ?? '', reason: event.target.value } }))} className="mt-1 block min-h-11 w-full border border-border bg-surface p-2">
              <option value="">Select a reason (optional)</option><option>AI authorship needs clarification</option><option>Production issues remain</option><option>Process evidence is insufficient</option><option>Reviewed and approved</option>
            </select>
          </label>
          <label className="text-sm">Feedback to the designer
            <textarea rows={3} value={feedback[submission.id]?.notes ?? ''} onChange={(event) => setFeedback((previous) => ({ ...previous, [submission.id]: { reason: previous[submission.id]?.reason ?? '', notes: event.target.value } }))} className="mt-1 block w-full border border-border p-3" placeholder="Explain what needs to change, or confirm why the work is approved." />
          </label>
          {submission.assessment?.production_ready === false && <p className="text-sm text-amber-700">Production warnings remain. Approve accepts this submission as an employee decision; the warnings stay on record.</p>}
          <div className="flex flex-wrap gap-3">
          <Button variant="secondary" disabled={busyId !== null} onClick={() => decide(submission.id, false)}>Reject</Button>
          <Button disabled={busyId !== null} onClick={() => decide(submission.id, true)}>{busyId === submission.id ? 'Saving…' : 'Approve'}</Button>
        </div></>}
      </div>
    </Card>)}
    {preview && <PreviewModal src={preview} onClose={() => { setPreview(null); tourProgress('review-preview') }} />}
  </div>
}
