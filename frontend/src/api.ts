import type { Brief, CheckResult, Deliverable, Designer, Draft, Flag, Match, Revision } from './types'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init)
  if (!res.ok) {
    throw new Error(`${init?.method ?? 'GET'} ${path} failed: ${res.status}`)
  }
  return res.json() as Promise<T>
}

export function uploadDraft(
  file: File,
  useCase: { medium: string; sizeMm: string; format: string },
) {
  const form = new FormData()
  form.append('use_case_medium', useCase.medium)
  form.append('use_case_size_mm', useCase.sizeMm)
  form.append('use_case_format', useCase.format)
  form.append('file', file)
  return request<Draft>('/drafts', { method: 'POST', body: form })
}

export function listDrafts() {
  return request<Draft[]>('/drafts')
}

export function getDraft(draftId: number) {
  return request<Draft>(`/drafts/${draftId}`)
}

export function analyzeDraft(draftId: number) {
  return request<{ draft_id: number; flags: Flag[] }>(`/drafts/${draftId}/analyze`, {
    method: 'POST',
  })
}

export function generateBrief(draftId: number) {
  return request<Brief>(`/drafts/${draftId}/brief`, { method: 'POST' })
}

export function getMatches(draftId: number) {
  return request<Match[]>(`/drafts/${draftId}/matches`)
}

export function selectDesigner(draftId: number, designerId: number) {
  return request(`/drafts/${draftId}/select`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ designer_id: designerId }),
  })
}

export function listDesigners() {
  return request<Designer[]>('/designers')
}

export function submitRevision(draftId: number, designerId: number, file: File) {
  const form = new FormData()
  form.append('file', file)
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
