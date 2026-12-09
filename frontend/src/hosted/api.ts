import type { Assessment, Designer, Draft, Flag, Match, ReviewSubmission } from '../types'
import { analyzeImage, blendCreativity, detectAi } from './analysis.ts'

type LocalDraft = Draft & { fileId: string; flags: Flag[]; brief: string; finalFileId?: string }
type LocalRevision = ReviewSubmission & { fileId: string; evidenceIds: string[] }
type Work = { drafts: LocalDraft[]; revisions: LocalRevision[]; files: Record<string, Blob>; nextId: number }
const blank = (): Work => ({ drafts: [], revisions: [], files: {}, nextId: 1 })
const roster: Designer[] = [
  { id: 1, name: 'Avery Chen', role: 'Packaging & Print Designer', rating: 4.9, skills: 'print prep,packaging design' },
  { id: 2, name: 'Jordan Lee', role: 'Typography & Accessibility Specialist', rating: 4.7, skills: 'typography,accessibility' },
  { id: 3, name: 'Sam Rivera', role: 'Logo & Packaging Finisher', rating: 4.8, skills: 'print prep,typography,packaging design' },
  { id: 4, name: 'Priya Nair', role: 'Inclusive Design Specialist', rating: 4.6, skills: 'accessibility,packaging design' },
]
const skills: Record<string, string> = { resolution: 'print prep', color_mode: 'print prep', contrast: 'accessibility', legibility: 'typography', bleed: 'packaging design' }
let current: Work | undefined
let database: Promise<IDBDatabase> | undefined
const urls = new Map<string, string>()
let reload = false
window.addEventListener('storage', (event) => { if (event.key === 'humantouch-work-updated') reload = true })

function db() {
  database ??= new Promise((resolve, reject) => {
    const request = indexedDB.open('humantouch-hosted-demo', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('work')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(new Error('Enable browser storage to use this demo.'))
  })
  return database
}

async function load(force = false) {
  if (current && !reload && !force) return current
  const connection = await db()
  const work = await new Promise<Work>((resolve, reject) => {
    const transaction = connection.transaction('work')
    const request = transaction.objectStore('work').get('current')
    request.onsuccess = () => resolve(request.result ?? blank())
    request.onerror = () => reject(request.error)
  })
  current = work
  reload = false
  cacheFiles(work)
  return work
}

function cacheFiles(work: Work) {
  for (const [id, blob] of Object.entries(work.files)) if (!urls.has(id)) urls.set(id, URL.createObjectURL(blob))
  for (const [id, url] of urls) if (!work.files[id]) { URL.revokeObjectURL(url); urls.delete(id) }
}

async function save(work: Work) {
  const connection = await db()
  await new Promise<void>((resolve, reject) => {
    const transaction = connection.transaction('work', 'readwrite')
    transaction.objectStore('work').put(work, 'current')
    transaction.oncomplete = () => resolve()
    transaction.onerror = () => reject(new Error('Could not save the demo. Check available browser storage.'))
    transaction.onabort = () => reject(new Error('Demo storage was interrupted. Please try again.'))
  })
  current = work
  cacheFiles(work)
  try { localStorage.setItem('humantouch-work-updated', crypto.randomUUID()) } catch { /* IndexedDB remains available. */ }
}

function addFile(work: Work, blob: Blob) {
  const id = crypto.randomUUID()
  work.files[id] = blob
  urls.set(id, URL.createObjectURL(blob))
  return id
}

function draftById(work: Work, id: number) {
  const draft = work.drafts.find((item) => item.id === id)
  if (!draft) throw new Error('Draft not found.')
  return draft
}
function revisionById(work: Work, id: number) {
  const revision = work.revisions.find((item) => item.id === id)
  if (!revision) throw new Error('Submission not found.')
  return revision
}
function matches(draft: LocalDraft): Match[] {
  return roster.map((designer) => {
    const needs = [...new Set(draft.flags.filter((flag) => designer.skills.split(',').includes(skills[flag.flag_type])).map((flag) => flag.flag_type.replaceAll('_', ' ')))]
    return { designer, score: draft.flags.length ? needs.length / draft.flags.length : 0,
      explanation: needs.length ? `Recommended for ${needs.join(', ')}. Their skills address these issues in your draft.` : 'Available for general design finishing.' }
  }).sort((a, b) => b.score - a.score)
}
function deliver(work: Work, draft: LocalDraft, revision: LocalRevision) {
  draft.finalFileId = revision.fileId
  draft.status = 'delivered'
  draft.latest_assessment = revision.assessment
  work.files[revision.fileId] ??= work.files[draft.fileId]
}
function checkResult(draft: LocalDraft, revision: LocalRevision) {
  return { revision_id: revision.id, result: revision.ai_check_result, confidence: revision.ai_check_confidence ?? 0,
    ai_likelihood: revision.ai_likelihood, draft_status: draft.status, review_status: revision.review_status, evidence_match_score: revision.evidence_match_score }
}
function deliverable(draft: LocalDraft) {
  if (draft.status !== 'delivered' || !draft.finalFileId) throw new Error('This artwork has not been delivered yet.')
  return { draft_id: draft.id, final_file_path: 'finished-artwork.jpg', delivered_at: new Date().toISOString(), verified_badge: false }
}

export function browserFileUrl(kind: 'draft' | 'revision' | 'deliverable' | 'evidence', id: number, index = 0) {
  const draft = current?.drafts.find((item) => item.id === id)
  const revision = current?.revisions.find((item) => item.id === id)
  const fileId = kind === 'draft' ? draft?.fileId : kind === 'deliverable' ? draft?.finalFileId : kind === 'evidence' ? revision?.evidenceIds[index] : revision?.fileId
  return fileId ? urls.get(fileId) ?? '' : ''
}

export async function sampleBrowserFile(kind: 'original' | 'final' | 'needs-revision') {
  const name = kind === 'final' ? 'final.jpg' : `${kind}.png`
  const response = await fetch(`/samples/${name}`)
  if (!response.ok) throw new Error('Could not load sample artwork.')
  return new File([await response.blob()], name, { type: kind === 'final' ? 'image/jpeg' : 'image/png' })
}

async function analyzeDraft(work: Work, draft: LocalDraft) {
  const report = await analyzeImage(work.files[draft.fileId], draft.use_case_size_mm!, draft.use_case_format!, draft.category)
  const likelihood = ['logo', 'emblem'].includes(draft.category) ? 83 : Math.round(await detectAi(work.files[draft.fileId]) * 100)
  draft.dimension_scores = { ...report.scores, ai_generated: likelihood, creativity: blendCreativity(report.visual, likelihood) }
  draft.overall_score = ['logo', 'emblem'].includes(draft.category) ? 42 : report.overall
  draft.flags = report.flags.map((flag) => ({ ...flag, id: work.nextId++ }))
  draft.status = 'flagged'
  draft.brief = draft.flags.length ? `Please prepare this ${draft.category} for ${draft.use_case_medium} (${draft.use_case_size_mm} mm, ${draft.use_case_format}).\n${draft.flags.map((flag) => `• ${flag.detail}`).join('\n')}` : 'Please preserve the design and prepare the final artwork for its intended use.'
  return { draft_id: draft.id, flags: draft.flags, overall_score: draft.overall_score, dimension_scores: draft.dimension_scores, matches: matches(draft) }
}

async function route(path: string, init: RequestInit, work: Work): Promise<unknown> {
  const url = new URL(path, window.location.origin)
  const method = init.method ?? 'GET'
  const form = init.body instanceof FormData ? init.body : new FormData()
  const value = (key: string) => String(form.get(key) ?? '')
  const draftMatch = url.pathname.match(/^\/drafts\/(\d+)(?:\/(.+))?$/)
  const revisionMatch = url.pathname.match(/^\/revisions\/(\d+)\/(check|review)$/)
  if (path === '/designers') return roster
  if (path === '/drafts' && method === 'GET') return [...work.drafts].reverse()
  if (path === '/drafts' && method === 'POST') {
    if (!['logo', 'emblem', 'tshirt', 'website'].includes(value('category'))) throw new Error('Choose an artwork category.')
    const created: LocalDraft[] = []
    for (const file of form.getAll('files')) {
      if (!(file instanceof File) || !file.type.startsWith('image/')) throw new Error('Please upload an image file.')
      const draft: LocalDraft = { id: work.nextId++, fileId: addFile(work, file), flags: [], brief: '', category: value('category'), authenticity_preference: value('authenticity_preference'), use_case_medium: value('use_case_medium'), use_case_size_mm: value('use_case_size_mm'), use_case_format: value('use_case_format'), status: 'uploaded', created_at: new Date().toISOString(), dimension_scores: {}, latest_assessment: {} }
      work.drafts.push(draft)
      created.push(draft)
    }
    return created
  }
  if (url.pathname === '/revisions') {
    const designer = url.searchParams.get('designer_id')
    return [...work.revisions].filter((item) => !designer || item.designer_id === Number(designer)).reverse()
  }
  if (path === '/demo/reset') {
    Object.assign(work, blank())
    return { status: 'reset' }
  }
  if (path === '/demo/sample') {
    const existing = work.drafts.find((item) => item.customer_name === 'Maria (sample café)')
    if (existing) return { draft_id: existing.id }
    const file = await sampleBrowserFile('original')
    const draft: LocalDraft = { id: work.nextId++, fileId: addFile(work, file), customer_name: 'Maria (sample café)', category: 'logo', authenticity_preference: 'no_preference', use_case_medium: 'Paper cup', use_case_size_mm: '80x80', use_case_format: 'Print (CMYK)', status: 'uploaded', created_at: new Date().toISOString(), dimension_scores: {}, flags: [], brief: '' }
    work.drafts.push(draft)
    await analyzeDraft(work, draft)
    return { draft_id: draft.id }
  }
  if (draftMatch) {
    const draft = draftById(work, Number(draftMatch[1]))
    const action = draftMatch[2]
    if (!action) return draft
    if (action === 'analyze') return analyzeDraft(work, draft)
    if (action === 'brief') return { id: draft.id, brief_text: draft.brief }
    if (action === 'matches') return matches(draft)
    if (action === 'message-draft') return { message_text: `Hi! I'd like help finishing this ${draft.category} for ${draft.use_case_medium}.\n\n${draft.brief}` }
    if (action === 'select') {
      const designerId = Number(value('designer_id'))
      if (!roster.some((designer) => designer.id === designerId)) throw new Error('Choose a designer.')
      for (const file of form.getAll('sketches')) if (file instanceof File) addFile(work, file)
      draft.selected_designer_id = designerId
      draft.message_text = value('message_text') + (value('additional_comments') ? `\n\n${value('additional_comments')}` : '')
      draft.status = 'matched'
      return { draft_id: draft.id, designer_id: designerId, status: 'matched' }
    }
    if (action === 'deliverable') return deliverable(draft)
    if (action === 'revisions') {
      const designerId = Number(url.searchParams.get('designer_id'))
      const designer = roster.find((item) => item.id === designerId)
      if (!designer || draft.selected_designer_id !== designerId) throw new Error('This draft is assigned to another designer.')
      if (draft.status === 'pending_review') throw new Error('Wait for the employee review before resubmitting.')
      const file = form.get('file')
      if (!(file instanceof File)) throw new Error('Select your final artwork.')
      const evidenceIds = form.getAll('evidence').filter((file): file is File => file instanceof File).map((file) => addFile(work, file))
      const revision: LocalRevision = { id: work.nextId++, draft_id: draft.id, designer_id: designerId, designer_name: designer.name, fileId: addFile(work, file), evidenceIds, assessment: {}, ai_likelihood: null, submitted_at: new Date().toISOString(), evidence_count: evidenceIds.length, original_score: draft.overall_score ?? null, final_score: null }
      work.revisions.push(revision)
      draft.status = 'in_revision'
      return revision
    }
  }
  if (revisionMatch) {
    const revision = revisionById(work, Number(revisionMatch[1]))
    const draft = draftById(work, revision.draft_id)
    if (work.revisions.filter((item) => item.draft_id === draft.id).at(-1)?.id !== revision.id) throw new Error('A newer submission exists.')
    if (revisionMatch[2] === 'review') {
      if (revision.review_status !== 'pending_review') throw new Error('This submission is not awaiting review.')
      const decision = JSON.parse(String(init.body)) as { approve: boolean; notes?: string; reason?: string }
      revision.assessment.review_notes = decision.notes?.trim() ?? ''
      revision.assessment.review_reason = decision.reason?.trim() ?? ''
      revision.review_status = decision.approve ? 'approved' : 'rejected'
      revision.ai_check_result = decision.approve ? 'pass' : 'fail'
      if (decision.approve) {
        revision.assessment.employee_override = !!revision.assessment.flags?.length
        deliver(work, draft, revision)
      } else draft.status = 'needs_revision'
      draft.latest_assessment = revision.assessment
      return checkResult(draft, revision)
    }
    if (revision.review_status) return checkResult(draft, revision)
    const report = await analyzeImage(work.files[revision.fileId], draft.use_case_size_mm!, draft.use_case_format!, draft.category)
    let probability: number | null = null
    try { probability = await detectAi(work.files[revision.fileId]) } catch { /* An unavailable detector always requires an employee. */ }
    const likelihood = probability == null ? null : Math.round(probability * 100)
    const assessment: Assessment = { flags: report.flags, production_ready: report.flags.length === 0, scores: { ...report.scores, overall_score: report.overall }, issues: [] }
    assessment.issues = draft.flags.map((flag) => ({ flag_type: flag.flag_type, detail: flag.detail, status: report.flags.some((item) => item.flag_type === flag.flag_type) ? 'still_needs_attention' : 'fixed' }))
    assessment.issues.push(...report.flags.filter((flag) => !draft.flags.some((item) => item.flag_type === flag.flag_type)).map((flag) => ({ ...flag, status: 'new_issue' as const })))
    if (likelihood != null) {
      assessment.scores!.ai_generated = likelihood
      assessment.scores!.creativity = blendCreativity(report.visual, likelihood)
    } else assessment.detector_unavailable = true
    revision.assessment = assessment
    revision.ai_likelihood = likelihood
    revision.ai_check_confidence = probability
    revision.final_score = report.overall
    const flagged = probability == null || probability > 0.2
    revision.review_status = flagged ? 'pending_review' : report.flags.length ? 'changes_requested' : 'passed'
    revision.ai_check_result = flagged ? 'pending' : 'pass'
    draft.latest_assessment = assessment
    for (const key of Object.keys(draft.dimension_scores)) if (key.startsWith('final_')) delete draft.dimension_scores[key]
    for (const [key, score] of Object.entries(assessment.scores!)) draft.dimension_scores[`final_${key}`] = score
    if (flagged) draft.status = 'pending_review'
    else if (report.flags.length) draft.status = 'needs_revision'
    else deliver(work, draft, revision)
    return checkResult(draft, revision)
  }
  throw new Error('This action is unavailable in the hosted demo.')
}

let mutationQueue: Promise<unknown> = Promise.resolve()
export async function browserRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  if (!init.method || init.method === 'GET') return structuredClone(await route(path, init, await load())) as T
  const perform = async () => {
    const work = await load(true)
    const result = await route(path, init, work)
    await save(work)
    return structuredClone(result) as T
  }
  const queued = mutationQueue.then(() => navigator.locks ? navigator.locks.request('humantouch-demo-work', perform) : perform())
  mutationQueue = queued.catch(() => undefined)
  return queued
}
