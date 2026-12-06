import { useState } from 'react'
import * as api from '../api'
import {
  AUTHENTICITY_LABELS,
  AUTHENTICITY_PREFERENCES,
  CATEGORIES,
  CATEGORY_LABELS,
  FORMAT_PRESETS,
  MEDIUM_PRESETS,
  SIZE_PRESETS,
  type AuthenticityPreference,
  type Category,
} from '../constants'
import type { Draft } from '../types'
import { Button, Card, Pill } from './Card'
import { DropZone } from './DropZone'
import { DraftItem, type ItemUIState } from './DraftItem'
import { Select } from './Select'
import { Spinner } from './Spinner'

const emptyUI: ItemUIState = {
  diagnosing: false,
  flags: [],
  matches: null,
  matchesLoading: false,
  composingDesignerId: null,
  messageText: '',
  additionalComments: '',
  sketches: [],
  deliverable: null,
  error: null,
}

const TURNAROUND_MESSAGE =
  'Uploaded — expect initial diagnosis results in a few minutes, and designer turnaround within 24–48 hours.'

export function UserDashboard() {
  const [category, setCategory] = useState<Category>('logo')
  const [authenticityPreference, setAuthenticityPreference] = useState<AuthenticityPreference>('no_preference')
  const [medium, setMedium] = useState('')
  const [sizeMm, setSizeMm] = useState('')
  const [format, setFormat] = useState('')
  const [pendingFiles, setPendingFiles] = useState<File[]>([])
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [showTurnaround, setShowTurnaround] = useState(false)

  const [drafts, setDrafts] = useState<Draft[]>([])
  const [ui, setUi] = useState<Record<number, ItemUIState>>({})

  function patchUi(id: number, patch: Partial<ItemUIState>) {
    setUi((prev) => ({ ...prev, [id]: { ...(prev[id] ?? emptyUI), ...patch } }))
  }

  function patchDraft(id: number, patch: Partial<Draft>) {
    setDrafts((prev) => prev.map((d) => (d.id === id ? { ...d, ...patch } : d)))
  }

  function onCategoryChange(next: Category) {
    setCategory(next)
    setMedium('')
    setSizeMm('')
    setFormat('')
  }

  async function handleUpload() {
    if (pendingFiles.length === 0 || !medium || !sizeMm || !format) return
    setUploading(true)
    setUploadError(null)
    setShowTurnaround(false)
    try {
      const created = await api.uploadDrafts(pendingFiles, {
        category,
        medium,
        sizeMm,
        format,
        authenticityPreference,
      })
      setDrafts((prev) => [...prev, ...created])
      setPendingFiles([])
      setShowTurnaround(true)
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : String(err))
    } finally {
      setUploading(false)
    }
  }

  async function handleDiagnose(draft: Draft) {
    patchUi(draft.id, { diagnosing: true, error: null })
    try {
      const result = await api.analyzeDraft(draft.id)
      await api.generateBrief(draft.id)
      patchDraft(draft.id, {
        status: 'flagged',
        overall_score: result.overall_score,
        dimension_scores: result.dimension_scores,
      })
      patchUi(draft.id, { flags: result.flags, diagnosing: false })
    } catch (err) {
      patchUi(draft.id, { diagnosing: false, error: err instanceof Error ? err.message : String(err) })
    }
  }

  async function handleFetchMatches(draft: Draft) {
    patchUi(draft.id, { matchesLoading: true, error: null })
    try {
      const matches = await api.getMatches(draft.id)
      patchUi(draft.id, { matches, matchesLoading: false })
    } catch (err) {
      patchUi(draft.id, { matchesLoading: false, error: err instanceof Error ? err.message : String(err) })
    }
  }

  async function handleStartCompose(draft: Draft, designerId: number) {
    try {
      const { message_text } = await api.getMessageDraft(draft.id)
      patchUi(draft.id, { composingDesignerId: designerId, messageText: message_text })
    } catch (err) {
      patchUi(draft.id, { error: err instanceof Error ? err.message : String(err) })
    }
  }

  async function handleConfirmSelect(draft: Draft) {
    const state = ui[draft.id] ?? emptyUI
    if (state.composingDesignerId === null) return
    try {
      await api.selectDesigner(
        draft.id,
        state.composingDesignerId,
        state.messageText,
        state.additionalComments,
        state.sketches,
      )
      patchDraft(draft.id, { status: 'matched', selected_designer_id: state.composingDesignerId })
      patchUi(draft.id, { composingDesignerId: null })
    } catch (err) {
      patchUi(draft.id, { error: err instanceof Error ? err.message : String(err) })
    }
  }

  async function handleRefreshStatus(draft: Draft) {
    try {
      const current = await api.getDraft(draft.id)
      patchDraft(draft.id, { status: current.status })
      if (current.status === 'delivered') {
        const final = await api.getDeliverable(draft.id)
        patchUi(draft.id, { deliverable: final })
      }
    } catch (err) {
      patchUi(draft.id, { error: err instanceof Error ? err.message : String(err) })
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-ink">HumanTouch by Fiverr</h1>
        <p className="mt-1 text-sm text-ink-muted">
          Upload an AI-made draft, get it diagnosed, and get it finished by a human.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <Card label="Upload" spacious>
          <div className="flex flex-col gap-4">
            <div className="flex gap-1">
              {CATEGORIES.map((cat) => (
                <Pill key={cat} active={category === cat} onClick={() => onCategoryChange(cat)}>
                  {CATEGORY_LABELS[cat]}
                </Pill>
              ))}
            </div>

            <div>
              <p className="mb-1.5 text-xs font-semibold text-ink-muted">What is this for:</p>
              <div className="grid grid-cols-3 gap-2">
                <Select value={medium} onChange={setMedium} options={MEDIUM_PRESETS[category]} placeholder="Medium" />
                <Select value={sizeMm} onChange={setSizeMm} options={SIZE_PRESETS[category]} placeholder="Size (mm)" />
                <Select value={format} onChange={setFormat} options={FORMAT_PRESETS} placeholder="Format" />
              </div>
              <p className="mt-1 text-xs text-ink-muted">* required</p>
            </div>

            <div className="flex gap-1">
              {AUTHENTICITY_PREFERENCES.map((pref) => (
                <Pill
                  key={pref}
                  active={authenticityPreference === pref}
                  onClick={() => setAuthenticityPreference(pref)}
                  className="flex-1"
                >
                  {AUTHENTICITY_LABELS[pref]}
                </Pill>
              ))}
            </div>

            <DropZone
              multiple
              onFiles={setPendingFiles}
              fileNames={pendingFiles.map((f) => f.name)}
              label="Drag and drop (multiple allowed). Option to name the sketch."
            />
            {uploadError && (
              <div className="border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">{uploadError}</div>
            )}
            <Button
              onClick={handleUpload}
              disabled={uploading || pendingFiles.length === 0 || !medium || !sizeMm || !format}
            >
              {uploading ? <Spinner /> : `Upload${pendingFiles.length > 1 ? ` (${pendingFiles.length})` : ''}`}
            </Button>
            {showTurnaround && (
              <div className="border border-border bg-surface-muted px-3 py-2 text-sm text-ink-muted">
                {TURNAROUND_MESSAGE}
              </div>
            )}
          </div>
        </Card>

        <div className="flex max-h-[640px] flex-col gap-4 overflow-y-auto border border-border bg-surface-muted p-3">
          {drafts.length === 0 ? (
            <div className="flex h-full items-center justify-center p-8 text-center text-sm text-ink-muted">
              Upload a draft to see it here.
            </div>
          ) : (
            drafts.map((draft, i) => (
              <DraftItem
                key={draft.id}
                draft={draft}
                index={i}
                ui={ui[draft.id] ?? emptyUI}
                onPatchUi={(patch) => patchUi(draft.id, patch)}
                onDiagnose={() => handleDiagnose(draft)}
                onFetchMatches={() => handleFetchMatches(draft)}
                onStartCompose={(designerId) => handleStartCompose(draft, designerId)}
                onConfirmSelect={() => handleConfirmSelect(draft)}
                onRefresh={() => handleRefreshStatus(draft)}
              />
            ))
          )}
        </div>
      </div>
    </div>
  )
}
