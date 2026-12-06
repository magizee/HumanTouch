import { useState } from 'react'
import * as api from '../api'
import type { Brief, Deliverable, Draft, Flag, Match } from '../types'
import { Button, Card } from './Card'
import { DropZone } from './DropZone'

export function UserDashboard() {
  const [file, setFile] = useState<File | null>(null)
  const [medium, setMedium] = useState('')
  const [sizeMm, setSizeMm] = useState('')
  const [format, setFormat] = useState('')

  const [draft, setDraft] = useState<Draft | null>(null)
  const [flags, setFlags] = useState<Flag[]>([])
  const [brief, setBrief] = useState<Brief | null>(null)
  const [matches, setMatches] = useState<Match[]>([])
  const [selectedDesignerId, setSelectedDesignerId] = useState<number | null>(null)
  const [deliverable, setDeliverable] = useState<Deliverable | null>(null)
  const [status, setStatus] = useState<string | null>(null)

  async function handleUpload() {
    if (!file) return
    const created = await api.uploadDraft(file, { medium, sizeMm, format })
    setDraft(created)
    setStatus(created.status)
  }

  async function handleDiagnose() {
    if (!draft) return
    const analyzed = await api.analyzeDraft(draft.id)
    setFlags(analyzed.flags)
    const generated = await api.generateBrief(draft.id)
    setBrief(generated)
    const ranked = await api.getMatches(draft.id)
    setMatches(ranked)
  }

  async function handleSelect(designerId: number) {
    if (!draft) return
    await api.selectDesigner(draft.id, designerId)
    setSelectedDesignerId(designerId)
    setStatus('matched')
  }

  async function handleRefresh() {
    if (!draft) return
    const current = await api.getDraft(draft.id)
    setStatus(current.status)
    if (current.status === 'delivered') {
      const final = await api.getDeliverable(draft.id)
      setDeliverable(final)
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Card label="Upload">
        <div className="flex flex-col gap-3">
          <div className="grid grid-cols-3 gap-2">
            <input
              value={medium}
              onChange={(e) => setMedium(e.target.value)}
              placeholder="Medium"
              className="rounded-md border border-border px-3 py-2 text-sm"
            />
            <input
              value={sizeMm}
              onChange={(e) => setSizeMm(e.target.value)}
              placeholder="Size (80x80)"
              className="rounded-md border border-border px-3 py-2 text-sm"
            />
            <input
              value={format}
              onChange={(e) => setFormat(e.target.value)}
              placeholder="Format"
              className="rounded-md border border-border px-3 py-2 text-sm"
            />
          </div>
          <DropZone onFile={setFile} fileName={file?.name} />
          <Button onClick={handleUpload} disabled={!file || !medium || !sizeMm}>
            Upload
          </Button>
        </div>
      </Card>

      <Card label="Diagnose" disabled={!draft}>
        <div className="flex flex-col gap-3">
          <Button onClick={handleDiagnose} disabled={!draft}>
            Diagnose
          </Button>
          {flags.length > 0 && (
            <ul className="flex flex-col gap-1 text-sm text-ink-muted">
              {flags.map((flag) => (
                <li key={flag.id}>
                  <span className="font-semibold text-ink">{flag.flag_type}</span> — {flag.detail}
                </li>
              ))}
            </ul>
          )}
          {brief && <p className="text-sm text-ink-muted">{brief.brief_text}</p>}
        </div>
      </Card>

      <Card label="Match" disabled={matches.length === 0}>
        <ul className="flex flex-col gap-2">
          {matches.map((match) => (
            <li
              key={match.designer.id}
              className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-sm"
            >
              <span>{match.designer.name}</span>
              <Button
                onClick={() => handleSelect(match.designer.id)}
                disabled={selectedDesignerId === match.designer.id}
              >
                {selectedDesignerId === match.designer.id ? 'Selected' : 'Select'}
              </Button>
            </li>
          ))}
        </ul>
      </Card>

      <Card label="Status" disabled={!selectedDesignerId}>
        <div className="flex items-center justify-between">
          <span className="text-sm text-ink-muted">{status ?? '—'}</span>
          <Button onClick={handleRefresh} disabled={!selectedDesignerId}>
            Refresh
          </Button>
        </div>
        {deliverable && (
          <div className="mt-3 rounded-lg border-2 border-brand bg-brand/5 p-4 text-sm text-brand">
            {deliverable.final_file_path.split('/').pop()}
          </div>
        )}
      </Card>
    </div>
  )
}
