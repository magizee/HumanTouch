import { browserRequest, browserFileUrl, sampleBrowserFile } from './hosted/api'
import type {
  AnalyzeResult,
  Brief,
  CheckResult,
  Deliverable,
  Designer,
  Draft,
  Match,
  Revision,
  ReviewSubmission,
  SelectResponse,
} from './types'

export const BROWSER_DEMO = !import.meta.env.VITE_API_BASE && (import.meta.env.PROD || import.meta.env.VITE_BROWSER_DEMO === 'true')
const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  if (BROWSER_DEMO) return browserRequest<T>(path, init)
  let res: Response
  try {
    res = await fetch(`${API_BASE}${path}`, init)
  } catch {
    throw new Error(`Couldn't reach the server at ${API_BASE} — is the backend running?`)
  }

  if (!res.ok) {
    // FastAPI error responses are JSON with a "detail" field — surface that
    // instead of just the status code, so the UI can show a useful message.
    let detail = `${res.status}`
    try {
      const body = await res.json()
      if (body?.detail) detail = body.detail
    } catch {
      // response wasn't JSON — fall back to the bare status
    }
    throw new Error(detail)
  }

  return res.json() as Promise<T>
}

export function uploadDrafts(
  files: File[],
  useCase: {
    category: string
    medium: string
    sizeMm: string
    format: string
    authenticityPreference: string
  },
) {
  const form = new FormData()
  form.append('category', useCase.category)
  form.append('authenticity_preference', useCase.authenticityPreference)
  form.append('use_case_medium', useCase.medium)
  form.append('use_case_size_mm', useCase.sizeMm)
  form.append('use_case_format', useCase.format)
  for (const file of files) form.append('files', file)
  return request<Draft[]>('/drafts', { method: 'POST', body: form })
}

export function listDrafts() {
  return request<Draft[]>('/drafts')
}

export function getDraft(draftId: number) {
  return request<Draft>(`/drafts/${draftId}`)
}

export function draftFileUrl(draftId: number) {
  if (BROWSER_DEMO) return browserFileUrl('draft', draftId)
  return `${API_BASE}/drafts/${draftId}/file`
}

export function deliverableFileUrl(draftId: number) {
  if (BROWSER_DEMO) return browserFileUrl('deliverable', draftId)
  return `${API_BASE}/drafts/${draftId}/deliverable/file`
}

export function analyzeDraft(draftId: number) {
  return request<AnalyzeResult>(`/drafts/${draftId}/analyze`, { method: 'POST' })
}

export function generateBrief(draftId: number) {
  return request<Brief>(`/drafts/${draftId}/brief`, { method: 'POST' })
}

export function getMatches(draftId: number) {
  return request<Match[]>(`/drafts/${draftId}/matches`)
}

export function getMessageDraft(draftId: number) {
  return request<{ message_text: string }>(`/drafts/${draftId}/message-draft`)
}

export function selectDesigner(
  draftId: number,
  designerId: number,
  messageText: string,
  additionalComments: string,
  sketches: File[],
) {
  const form = new FormData()
  form.append('designer_id', String(designerId))
  form.append('message_text', messageText)
  form.append('additional_comments', additionalComments)
  for (const sketch of sketches) form.append('sketches', sketch)
  return request<SelectResponse>(`/drafts/${draftId}/select`, { method: 'POST', body: form })
}

export function listDesigners() {
  return request<Designer[]>('/designers')
}

export function submitRevision(draftId: number, designerId: number, file: File, evidence: File[] = []) {
  const form = new FormData()
  form.append('file', file)
  for (const item of evidence) form.append('evidence', item)
  return request<Revision>(`/drafts/${draftId}/revisions?designer_id=${designerId}`, {
    method: 'POST',
    body: form,
  })
}

export function checkRevision(revisionId: number) {
  return request<CheckResult>(`/revisions/${revisionId}/check`, { method: 'POST' })
}

export function getDeliverable(draftId: number) {
  return request<Deliverable>(`/drafts/${draftId}/deliverable`)
}


export function listRevisions(designerId?: number) {
  return request<ReviewSubmission[]>(`/revisions${designerId == null ? '' : `?designer_id=${designerId}`}`)
}

export function revisionFileUrl(revisionId: number) {
  if (BROWSER_DEMO) return browserFileUrl('revision', revisionId)
  return `${API_BASE}/revisions/${revisionId}/file`
}

export function evidenceFileUrl(revisionId: number, index: number) {
  if (BROWSER_DEMO) return browserFileUrl('evidence', revisionId, index)
  return `${API_BASE}/revisions/${revisionId}/evidence/${index}`
}

export function reviewRevision(revisionId: number, approve: boolean, notes = '', reason = '') {
  return request<CheckResult>(`/revisions/${revisionId}/review`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ approve, notes, reason }),
  })
}


export function resetDemo() {
  return request<{ status: string }>('/demo/reset', { method: 'POST' })
}


export function loadSampleDemo() {
  return request<{ draft_id: number }>('/demo/sample', { method: 'POST' })
}

export async function sampleRevisionFile(kind: 'final' | 'needs-revision') {
  if (BROWSER_DEMO) return sampleBrowserFile(kind)
  const response = await fetch(`${API_BASE}/demo/samples/${kind}/file`)
  if (!response.ok) throw new Error('Could not load sample artwork.')
  return new File([await response.blob()], kind === 'final' ? 'marias-cafe-final.jpg' : 'marias-cafe-needs-revision.png', { type: kind === 'final' ? 'image/jpeg' : 'image/png' })
}
