import { useCallback, useEffect, useState } from 'react'
import * as api from './api'
import { Pill } from './components/Card'
import { DesignerDashboard } from './components/DesignerDashboard'
import { ReviewDashboard } from './components/ReviewDashboard'
import { Walkthrough, TOUR_STORAGE_KEY } from './components/Walkthrough'
import { UserDashboard } from './components/UserDashboard'
import { tourProgress } from './components/tourProgress'
import { AWAITING_REVISION_STATUSES } from './constants'

type View = 'user' | 'designer' | 'review'

const VIEWS: View[] = ['user', 'designer', 'review']

function App() {
  const [view, setView] = useState<View>('user')
  const [tourOpen, setTourOpen] = useState(() => {
    try { return window.localStorage.getItem(TOUR_STORAGE_KEY) !== 'done' }
    catch { return false }
  })
  const closeTour = useCallback(() => setTourOpen(false), [])
  const [pendingCount, setPendingCount] = useState(0)
  const [reviewCount, setReviewCount] = useState(0)
  const [resetting, setResetting] = useState(false)
  const [loadingSample, setLoadingSample] = useState(false)
  const [resetError, setResetError] = useState<string | null>(null)

  async function handleReset() {
    if (resetting) return
    setResetting(true)
    setResetError(null)
    try {
      await api.resetDemo()
      window.location.reload()
    } catch (err) {
      setResetError(err instanceof Error ? err.message : String(err))
      setResetting(false)
    }
  }

  async function handleLoadSample() {
    if (loadingSample || resetting) return
    setLoadingSample(true)
    setResetError(null)
    try {
      await api.loadSampleDemo()
      setView('user')
      window.dispatchEvent(new Event('drafts-changed'))
      tourProgress('sample')
      setLoadingSample(false)
    } catch (err) {
      setResetError(err instanceof Error ? err.message : String(err))
      setLoadingSample(false)
    }
  }

  useEffect(() => {
    async function refreshCount() {
      try {
        const drafts = await api.listDrafts()
        setPendingCount(drafts.filter((d) => AWAITING_REVISION_STATUSES.has(d.status) || d.status === 'pending_review').length)
        setReviewCount(drafts.filter((d) => d.status === 'pending_review').length)
      } catch {
        // Badge is a convenience, not critical — fail quietly.
      }
    }

    refreshCount()
    const timer = window.setInterval(refreshCount, 3000)
    window.addEventListener('drafts-changed', refreshCount)
    window.addEventListener('revision-checked', refreshCount)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener('drafts-changed', refreshCount)
      window.removeEventListener('revision-checked', refreshCount)
    }
  }, [])

  return (
    <div className="flex min-h-dvh w-full flex-col px-6 py-8 lg:h-dvh lg:px-12 lg:py-10">
      <header className="mb-8 shrink-0">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-4xl font-bold tracking-tight text-ink">Human Touch by Fiverr</h1>
        <div data-tour="view-tabs" className="flex gap-1 border border-border bg-surface p-1">
          {VIEWS.map((v) => (
            <Pill key={v} active={view === v} onClick={() => { setView(v); if (v === 'designer') tourProgress('designer') }} className="relative capitalize">
              {v}
              {((v === 'designer' && pendingCount > 0) || (v === 'review' && reviewCount > 0)) && (
                <span
                  aria-hidden="true"
                  className="absolute -right-2 -top-2 flex h-5 w-5 items-center justify-center rounded-full bg-brand text-xs font-bold text-white"
                >
                  {v === 'review' ? reviewCount : pendingCount}
                </span>
              )}
            </Pill>
          ))}
        </div>
        </div>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <p className="text-base text-ink-muted">
            Upload an AI-made draft, get it diagnosed, and get it finished by a human.
          </p>
          <div data-tour="demo-tools" className="flex flex-wrap gap-4">
          <button onClick={() => { setView('user'); setTourOpen(true) }} className="min-h-11 text-sm text-ink-muted underline underline-offset-4 hover:text-brand">Take a tour</button>
          <button onClick={handleLoadSample} disabled={loadingSample || resetting} className="min-h-11 text-sm text-ink-muted underline underline-offset-4 hover:text-brand disabled:opacity-50">
            {loadingSample ? 'Loading sample…' : 'Load sample demo'}
          </button>
          <button
            onClick={handleReset}
            disabled={resetting || loadingSample}
            title="Clear demo uploads, assignments, and reviews"
            className="min-h-11 text-sm text-ink-muted underline underline-offset-4 hover:text-brand disabled:cursor-wait disabled:opacity-50"
          >
            {resetting ? 'Resetting…' : 'Reset demo'}
          </button>
          </div>
        </div>
        {resetError && <p role="alert" className="mt-2 text-sm text-red-700">{resetError}</p>}
      </header>

      <div data-testid="user-view" className={view === 'user' ? 'flex min-h-0 flex-1 flex-col' : 'hidden'}>
        <UserDashboard />
      </div>
      <div data-testid="designer-view" className={view === 'designer' ? '' : 'hidden'}>
        <DesignerDashboard active={view === 'designer'} />
      </div>
      {tourOpen && <Walkthrough view={view} onViewChange={setView} onClose={closeTour} />}
      <div data-testid="review-view" className={view === 'review' ? '' : 'hidden'}>
        <ReviewDashboard active={view === 'review'} />
      </div>
    </div>
  )
}

export default App
