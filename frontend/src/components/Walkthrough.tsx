import { useEffect, useId, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { nextTourStep, type TourAction } from './tourProgress'
import { placeTourCard, type TourRect } from './walkthroughLayout'

export type DemoView = 'user' | 'designer' | 'review'
export const TOUR_STORAGE_KEY = 'humantouch-walkthrough-v1'

type TourStep = { view: DemoView; targets: string[]; eyebrow: string; title: string; description: string; tip?: string }
const steps: TourStep[] = [
  { view: 'user', targets: [], eyebrow: 'Welcome', title: 'Give your draft a human finish.', description: 'Upload, match, revise, and review—all in one flow.', tip: 'Follow the highlighted controls, or use Next.' },
  { view: 'user', targets: ['categories'], eyebrow: 'Artwork', title: 'What are you making?', description: 'Select your artwork type to continue.' },
  { view: 'user', targets: ['intake'], eyebrow: 'Use case', title: 'Where will it be used?', description: 'Choose the medium, size, and format.', tip: 'Complete all three fields to continue.' },
  { view: 'user', targets: ['authorship'], eyebrow: 'Preference', title: 'Human-made or AI-assisted?', description: 'Choose your preference to continue.' },
  { view: 'user', targets: ['upload'], eyebrow: 'Choose files', title: 'Drop in your draft.', description: 'Drag in images, or click to browse.' },
  { view: 'user', targets: ['upload-button'], eyebrow: 'Upload', title: 'Now click Upload.', description: 'Start diagnosis and freelancer matching.', tip: 'If disabled, complete Medium, Size, and Format.' },
  { view: 'user', targets: ['scores', 'preview'], eyebrow: 'Diagnosis', title: 'See what needs fixing.', description: 'Open Show breakdown to see production issues and creativity scores.' },
  { view: 'user', targets: ['matches-dialog', 'matches', 'preview'], eyebrow: 'Matching', title: 'Meet your matched freelancers.', description: 'Open your freelancer recommendations to continue.' },
  { view: 'user', targets: ['matches-list', 'matches-dialog'], eyebrow: 'Select', title: 'Choose your specialist.', description: 'Compare specialties, ratings, and match reasons. Click Select.' },
  { view: 'user', targets: ['match-brief', 'matches-dialog'], eyebrow: 'Brief', title: 'Make the handoff.', description: 'Edit the message, add optional comments or sketches, then Confirm.' },
  { view: 'user', targets: ['view-tabs'], eyebrow: 'Designer', title: 'Open the designer’s inbox.', description: 'Click Designer to see your freelancer’s assignments.' },
  { view: 'designer', targets: ['designer-page'], eyebrow: 'Revision', title: 'Submit the finished artwork.', description: 'Upload a revision or choose a café sample, then Submit.', tip: 'Human-made orders can include process evidence.' },
  { view: 'review', targets: ['review-comparison', 'review-page'], eyebrow: 'Review', title: 'Check the flagged work.', description: 'Work above 20% AI likelihood waits here. Enlarge an image, then close it to continue.', tip: 'If no review is needed, use Next.' },
  { view: 'review', targets: ['review-feedback', 'review-page'], eyebrow: 'Decision', title: 'Approve or request changes.', description: 'Add feedback, then Approve to deliver or Reject to request changes.' },
  { view: 'user', targets: ['comparison', 'production-checks', 'preview'], eyebrow: 'Result', title: 'See the improvement.', description: 'Compare original and final artwork, scores, and confirmed fixes.', tip: 'Click Finish to end the tour.' },
]

function findTarget(targets: string[]) {
  for (const target of targets) {
    const elements = document.querySelectorAll<HTMLElement>(`[data-tour="${target}"]`)
    for (const element of elements) {
      const bounds = element.getBoundingClientRect()
      if (element.getClientRects().length && bounds.width > 0 && bounds.height > 0) return element
    }
  }
  return null
}

export function Walkthrough({ view, onViewChange, onClose }: { view: DemoView; onViewChange: (view: DemoView) => void; onClose: () => void }) {
  const [index, setIndex] = useState(0)
  const [geometry, setGeometry] = useState<{ rect: TourRect | null; viewportWidth: number; viewportHeight: number; cardHeight: number }>({ rect: null, viewportWidth: window.innerWidth, viewportHeight: window.innerHeight, cardHeight: 350 })
  const card = useRef<HTMLDivElement>(null)
  const titleId = useId()
  const descriptionId = useId()
  const step = steps[index]
  const last = index === steps.length - 1

  function close() {
    try { window.localStorage.setItem(TOUR_STORAGE_KEY, 'done') } catch { /* Storage may be disabled. */ }
    onClose()
  }

  useEffect(() => { onViewChange(step.view) }, [step, onViewChange])

  useEffect(() => {
    function onAction(event: Event) {
      const next = nextTourStep(index, (event as CustomEvent<TourAction>).detail)
      if (next >= steps.length) {
        try { window.localStorage.setItem(TOUR_STORAGE_KEY, 'done') } catch { /* Storage may be disabled. */ }
        onClose()
      } else if (next !== index) setIndex(next)
    }
    window.addEventListener('walkthrough-action', onAction)
    return () => window.removeEventListener('walkthrough-action', onAction)
  }, [index, onClose])

  useLayoutEffect(() => {
    if (view !== step.view) return
    let lastTarget: HTMLElement | null = null
    function measure() {
      const target = findTarget(step.targets)
      if (target && target !== lastTarget) {
        target.scrollIntoView({ block: 'nearest', inline: 'nearest', behavior: 'instant' })
        lastTarget = target
      }
      const bounds = target?.getBoundingClientRect()
      const viewportWidth = window.innerWidth
      const viewportHeight = window.innerHeight
      let rect: TourRect | null = null
      if (bounds) {
        const left = Math.max(8, bounds.left - 6)
        const top = Math.max(8, bounds.top - 6)
        const right = Math.min(viewportWidth - 8, bounds.right + 6)
        const bottom = Math.min(viewportHeight - 8, bounds.bottom + 6)
        if (right > left && bottom > top) rect = { top, left, right, bottom, width: right - left, height: bottom - top }
      }
      const next = { rect, viewportWidth, viewportHeight, cardHeight: card.current?.offsetHeight ?? 350 }
      setGeometry((previous) => JSON.stringify(previous) === JSON.stringify(next) ? previous : next)
    }
    const frame = window.requestAnimationFrame(measure)
    const timer = window.setInterval(measure, 300)
    window.addEventListener('resize', measure)
    window.addEventListener('scroll', measure, true)
    return () => {
      window.cancelAnimationFrame(frame)
      window.clearInterval(timer)
      window.removeEventListener('resize', measure)
      window.removeEventListener('scroll', measure, true)
    }
  }, [step, view, onViewChange])

  const placement = placeTourCard(geometry.rect, geometry.viewportWidth, geometry.viewportHeight, 384, geometry.cardHeight)
  return createPortal(
    <div className="pointer-events-none fixed inset-0 z-[1000]">
      {geometry.rect ? <div className="tour-spotlight pointer-events-none fixed rounded-xl border-2 border-brand" style={{ top: geometry.rect.top, left: geometry.rect.left, width: geometry.rect.width, height: geometry.rect.height, boxShadow: '0 0 0 9999px rgba(18,25,23,0.68)' }} /> : <div className="pointer-events-none absolute inset-0 bg-black/65" />}
      <div ref={card} role="dialog" aria-modal="false" aria-labelledby={titleId} aria-describedby={descriptionId} className="tour-card pointer-events-auto fixed overflow-y-auto rounded-2xl border border-white/70 bg-white p-6 text-ink shadow-2xl" style={{ ...placement, maxHeight: 'calc(100dvh - 32px)' }} onKeyDown={(event) => {
        if (event.key === 'Escape') close()
        if (event.key === 'ArrowRight') setIndex((value) => Math.min(steps.length - 1, value + 1))
        if (event.key === 'ArrowLeft') setIndex((value) => Math.max(0, value - 1))
      }}>
        <div className="mb-5 flex items-center justify-between gap-3">
          <span className="rounded-full bg-brand/10 px-3 py-1 text-xs font-semibold text-brand-dark">Human Touch tour · {index + 1} of {steps.length}</span>
          <button onClick={close} aria-label="Close walkthrough" className="flex h-11 w-11 items-center justify-center rounded-full text-xl text-ink-muted hover:bg-surface-muted">×</button>
        </div>
        <p className="text-xs font-semibold uppercase tracking-wider text-brand-dark">{step.eyebrow}</p>
        <h2 id={titleId} className="mt-2 text-2xl font-bold leading-tight tracking-tight">{step.title}</h2>
        <p id={descriptionId} className="mt-3 text-sm leading-relaxed text-ink-muted">{step.description}</p>
        {step.tip && <p className="mt-4 rounded-lg bg-surface-muted p-3 text-xs leading-relaxed text-ink-muted">{step.tip}</p>}
        <div className="mt-5 flex gap-1" aria-hidden="true">{steps.map((_, position) => <span key={position} className={`h-1 flex-1 rounded-full ${position <= index ? 'bg-brand' : 'bg-border'}`} />)}</div>
        <div className="mt-5 flex items-center justify-between gap-2">
          <button onClick={close} className="min-h-11 text-sm text-ink-muted underline underline-offset-4 hover:text-ink">Skip tour</button>
          <div className="flex gap-2">
            {index > 0 && <button onClick={() => setIndex((value) => value - 1)} className="min-h-11 rounded-lg border border-border px-4 text-sm font-semibold">Back</button>}
            <button onClick={() => last ? close() : setIndex((value) => Math.min(steps.length - 1, value + 1))} className="min-h-11 rounded-lg bg-brand px-5 text-sm font-semibold text-white hover:bg-brand-dark">{last ? 'Finish' : index === 0 ? 'Start' : 'Next'}</button>
          </div>
        </div>
      </div>
    </div>, document.body,
  )
}
