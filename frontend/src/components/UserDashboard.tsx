import { useEffect, useState } from 'react'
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
import { tourProgress } from './tourProgress'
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

  useEffect(() => {
    let cancelled = false
    let refreshing = false
    async function syncDrafts() {
      if (refreshing) return
      refreshing = true
      try {
        const current = await api.listDrafts()
        const delivered = await Promise.all(current.filter((draft) => draft.status === 'delivered').map(async (draft) => ({
          id: draft.id, deliverable: await api.getDeliverable(draft.id),
        })))
        if (cancelled) return
        setDrafts(current)
        setUi((previous) => {
          const next = { ...previous }
          for (const item of delivered) next[item.id] = { ...emptyUI, ...previous[item.id], deliverable: item.deliverable }
          return next
        })
      } catch {
        // Keep the current preview while the server is temporarily unreachable.
      } finally {
        refreshing = false
      }
    }
    void syncDrafts()
    const timer = window.setInterval(syncDrafts, 2000)
    window.addEventListener('revision-checked', syncDrafts)
    window.addEventListener('drafts-changed', syncDrafts)
    return () => {
      cancelled = true
      window.clearInterval(timer)
      window.removeEventListener('revision-checked', syncDrafts)
      window.removeEventListener('drafts-changed', syncDrafts)
    }
  }, [])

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
    tourProgress('category')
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
      tourProgress('upload')
      // Diagnosis and freelancer matching start together after upload.
      created.forEach((draft) => handleDiagnose(draft))
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : String(err))
    } finally {
      setUploading(false)
    }
  }

  async function handleDiagnose(draft: Draft) {
    patchUi(draft.id, { diagnosing: true, matchesLoading: true, error: null })
    try {
      const result = await api.analyzeDraft(draft.id)
      await api.generateBrief(draft.id)
      patchDraft(draft.id, {
        status: 'flagged',
        overall_score: result.overall_score,
        dimension_scores: result.dimension_scores,
      })
      patchUi(draft.id, { flags: result.flags, matches: result.matches, matchesLoading: false, diagnosing: false })
    } catch (err) {
      patchUi(draft.id, { diagnosing: false, matchesLoading: false, error: err instanceof Error ? err.message : String(err) })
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
      tourProgress('designer-selected')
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
      window.dispatchEvent(new Event('drafts-changed'))
      tourProgress('match')
    } catch (err) {
      patchUi(draft.id, { error: err instanceof Error ? err.message : String(err) })
    }
  }

  async function handleRefreshStatus(draft: Draft) {
    try {
      const current = await api.getDraft(draft.id)
      patchDraft(draft.id, current)
      if (current.status === 'delivered') {
        const final = await api.getDeliverable(draft.id)
        patchUi(draft.id, { deliverable: final })
      }
    } catch (err) {
      patchUi(draft.id, { error: err instanceof Error ? err.message : String(err) })
    }
  }

  return (
    <div className="flex min-h-0 w-full flex-1 flex-col gap-8">
      <div className="grid grid-cols-1 gap-6 lg:min-h-[500px] lg:flex-1 lg:grid-cols-[480px_1fr] lg:grid-rows-[minmax(0,1fr)]">
        <Card tourId="upload-section" label="Upload" spacious className="flex flex-col lg:h-full lg:min-h-0 lg:overflow-y-auto">
          <div className="flex flex-1 shrink-0 flex-col gap-4">
            <div data-tour="categories" className="flex gap-1">
              {CATEGORIES.map((cat) => (
                <Pill key={cat} active={category === cat} onClick={() => onCategoryChange(cat)}>
                  {CATEGORY_LABELS[cat]}
                </Pill>
              ))}
            </div>

            <div data-tour="intake">
              <p className="mb-1.5 text-xs font-semibold text-ink-muted">What is this for:</p>
              <div className="grid grid-cols-3 gap-2">
                <Select value={medium} onChange={(value) => { setMedium(value); if (value && sizeMm && format) tourProgress('intake') }} options={MEDIUM_PRESETS[category]} placeholder="Medium" />
                <Select value={sizeMm} onChange={(value) => { setSizeMm(value); if (medium && value && format) tourProgress('intake') }} options={SIZE_PRESETS[category]} placeholder="Size (mm)" />
                <Select value={format} onChange={(value) => { setFormat(value); if (medium && sizeMm && value) tourProgress('intake') }} options={FORMAT_PRESETS} placeholder="Format" />
              </div>
              <p className="mt-1 text-xs text-ink-muted">* required</p>
            </div>

            <div data-tour="authorship">
              <div className="flex gap-1">
                {AUTHENTICITY_PREFERENCES.map((pref) => (
                  <Pill
                    key={pref}
                    active={authenticityPreference === pref}
                    onClick={() => { setAuthenticityPreference(pref); tourProgress('authorship') }}
                    className="flex-1"
                  >
                    {AUTHENTICITY_LABELS[pref]}
                  </Pill>
                ))}
              </div>
              {authenticityPreference === 'human_made' && (
                <p className="mt-1 text-xs text-ink-muted">
                  The designer will need to submit proof of their process (sketches, layers, edit history) before
                  getting paid.
                </p>
              )}
            </div>

            <DropZone
              tourId="upload"
              className="min-h-28 flex-1"
              multiple
              onFiles={(files) => { setPendingFiles(files); if (files.length > 0) tourProgress('files-selected') }}
              fileNames={pendingFiles.map((f) => f.name)}
              label="Drag and drop"
            />
            {uploadError && (
              <div className="border border-red-300 bg-red-50 px-3 py-2 text-sm text-red-700">{uploadError}</div>
            )}
            <Button
              tourId="upload-button"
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

        <div data-tour="preview" className="flex min-h-64 max-h-[80vh] flex-col gap-5 overflow-y-auto border border-border bg-surface-muted p-4 lg:h-full lg:min-h-0 lg:max-h-none">
          {drafts.length === 0 ? (
            <div className="flex h-full items-center justify-center p-8 text-center text-base text-ink-muted">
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
