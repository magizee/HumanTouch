import { useEffect, useState } from 'react'
import * as api from '../api'
import type { CheckResult, Draft } from '../types'
import { Button, Card } from './Card'
import { DropZone } from './DropZone'

const AWAITING_REVISION_STATUSES = new Set(['matched', 'in_revision', 'needs_revision'])

export function DesignerDashboard({ active }: { active: boolean }) {
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [files, setFiles] = useState<Record<number, File>>({})
  const [results, setResults] = useState<Record<number, CheckResult>>({})

  async function refresh() {
    const all = await api.listDrafts()
    setDrafts(all.filter((d) => AWAITING_REVISION_STATUSES.has(d.status)))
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
    const revision = await api.submitRevision(draft.id, draft.selected_designer_id, file)
    const result = await api.checkRevision(revision.id)
    setResults((prev) => ({ ...prev, [draft.id]: result }))
    refresh()
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-ink">Inbox</h2>
        <Button onClick={refresh}>Refresh</Button>
      </div>

      {drafts.map((draft) => (
        <Card key={draft.id} label={`Draft ${draft.id}`}>
          <div className="flex flex-col gap-3">
            <span className="text-sm text-ink-muted">{draft.use_case_medium}</span>
            <DropZone onFile={(file) => setFiles((prev) => ({ ...prev, [draft.id]: file }))} fileName={files[draft.id]?.name} />
            <Button onClick={() => handleSubmit(draft)} disabled={!files[draft.id]}>
              Submit
            </Button>
            {results[draft.id] && (
              <span
                className={`text-sm font-semibold ${
                  results[draft.id].result === 'pass' ? 'text-brand' : 'text-red-600'
                }`}
              >
                {results[draft.id].result}
              </span>
            )}
          </div>
        </Card>
      ))}
    </div>
  )
}
