import test from 'node:test'
import assert from 'node:assert/strict'
import 'fake-indexeddb/auto'

const events = new EventTarget()
globalThis.window = { location: { origin: 'https://demo.example' }, addEventListener: events.addEventListener.bind(events) }
globalThis.localStorage = { setItem() {} }
const { browserRequest, browserFileUrl } = await import('../src/hosted/api.ts')

async function seed() {
  const database = await new Promise((resolve, reject) => {
    const request = indexedDB.open('humantouch-hosted-demo', 1)
    request.onupgradeneeded = () => request.result.createObjectStore('work')
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
  const flags = [{ flag_type: 'color_mode', detail: 'RGB print artwork', severity: 'medium' }]
  const draft = { id: 1, fileId: 'original', flags: [], brief: '', category: 'logo', authenticity_preference: 'human_made', status: 'pending_review', created_at: new Date().toISOString(), dimension_scores: {}, selected_designer_id: 1 }
  const revision = { id: 2, draft_id: 1, designer_id: 1, designer_name: 'Avery Chen', fileId: 'final', evidenceIds: [], evidence_count: 0, ai_likelihood: 90, ai_check_confidence: 0.9, ai_check_result: 'pending', review_status: 'pending_review', assessment: { flags, production_ready: false }, original_score: 42, final_score: 85, submitted_at: new Date().toISOString() }
  await new Promise((resolve, reject) => {
    const transaction = database.transaction('work', 'readwrite')
    transaction.objectStore('work').put({ drafts: [draft], revisions: [revision], files: { original: new Blob(['original']), final: new Blob(['finished artwork']) }, nextId: 3 }, 'current')
    transaction.oncomplete = resolve
    transaction.onerror = () => reject(transaction.error)
  })
}

const review = (approve) => ({ method: 'POST', body: JSON.stringify({ approve, notes: 'Employee reviewed this work.', reason: approve ? 'Approved after inspection' : 'Please revise the print colors' }) })

test('hosted employee approval delivers despite production warnings and preserves them', async () => {
  await seed()
  const result = await browserRequest('/revisions/2/review', review(true))
  assert.equal(result.draft_status, 'delivered')
  const draft = await browserRequest('/drafts/1')
  assert.equal(draft.latest_assessment.employee_override, true)
  assert.equal(draft.latest_assessment.production_ready, false)
  assert.equal(draft.latest_assessment.flags[0].flag_type, 'color_mode')
  assert.equal(draft.latest_assessment.review_notes, 'Employee reviewed this work.')
  const image = await fetch(browserFileUrl('deliverable', 1))
  assert.equal(await image.text(), 'finished artwork')
  assert.equal((await browserRequest('/drafts/1/deliverable')).draft_id, 1)
})

test('hosted rejection sends work back with the employee feedback', async () => {
  await seed()
  const result = await browserRequest('/revisions/2/review', review(false))
  assert.equal(result.draft_status, 'needs_revision')
  const inbox = await browserRequest('/revisions?designer_id=1')
  assert.equal(inbox.length, 1)
  assert.equal(inbox[0].review_status, 'rejected')
  assert.equal(inbox[0].assessment.review_reason, 'Please revise the print colors')
  assert.equal((await browserRequest('/revisions?designer_id=2')).length, 0)
  await assert.rejects(browserRequest('/drafts/1/deliverable'), /not been delivered/)
})

test('an employee decision cannot be submitted twice', async () => {
  await seed()
  await browserRequest('/revisions/2/review', review(true))
  await assert.rejects(browserRequest('/revisions/2/review', review(false)), /not awaiting review/)
})

test('hosted reset clears work while retaining all four designers', async () => {
  await seed()
  await browserRequest('/demo/reset', { method: 'POST' })
  assert.deepEqual(await browserRequest('/drafts'), [])
  assert.deepEqual(await browserRequest('/revisions'), [])
  assert.equal((await browserRequest('/designers')).length, 4)
})
