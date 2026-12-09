import test from 'node:test'
import assert from 'node:assert/strict'
import { placeTourCard } from '../src/components/walkthroughLayout.ts'

const rect = (left, top, width, height) => ({ left, top, width, height, right: left + width, bottom: top + height })

test('welcome card is centered when there is no available feature', () => {
  assert.deepEqual(placeTourCard(null, 1200, 800, 384, 320), { left: 408, top: 240, width: 384 })
})

test('places the popup beside the spotlight without covering it', () => {
  const leftTarget = rect(40, 200, 300, 100)
  const rightTarget = rect(850, 200, 300, 100)
  assert.ok(placeTourCard(leftTarget, 1200, 800, 384, 320).left > leftTarget.right)
  const besideRight = placeTourCard(rightTarget, 1200, 800, 384, 320)
  assert.ok(besideRight.left + besideRight.width < rightTarget.left)
})

test('places the popup below or above full-width features when possible', () => {
  const upper = rect(16, 20, 768, 60)
  assert.ok(placeTourCard(upper, 800, 900, 384, 320).top > upper.bottom)
  const lower = rect(16, 760, 768, 60)
  assert.ok(placeTourCard(lower, 800, 900, 384, 320).top + 320 < lower.top)
})

test('small-screen popups stay within viewport margins even with tall content', () => {
  const result = placeTourCard(rect(8, 60, 304, 480), 320, 568, 384, 700)
  assert.equal(result.width, 288)
  assert.equal(result.left, 16)
  assert.equal(result.top, 16)
})

test('popup remains on-screen for varied targets and viewport sizes', () => {
  for (const [width, height] of [[320, 568], [390, 844], [768, 600], [1440, 900]]) {
    for (const target of [null, rect(8, 8, width - 16, height - 16), rect(width - 100, height - 60, 90, 50), rect(10, 50, 160, 100)]) {
      const result = placeTourCard(target, width, height, 384, 380)
      assert.ok(result.left >= 16)
      assert.ok(result.top >= 16)
      assert.ok(result.left + result.width <= width - 16)
      assert.ok(result.top + Math.min(380, height - 32) <= height - 16)
    }
  }
})
