import test from 'node:test'
import assert from 'node:assert/strict'
import { nextTourStep } from '../src/components/tourProgress.ts'

test('settings advance only their corresponding step', () => {
  assert.equal(nextTourStep(1, 'category'), 2)
  assert.equal(nextTourStep(2, 'intake'), 3)
  assert.equal(nextTourStep(3, 'authorship'), 4)
  assert.equal(nextTourStep(2, 'authorship'), 2)
  assert.equal(nextTourStep(5, 'category'), 5)
})

test('successful workflow actions progress through handoff, submission and approval', () => {
  let index = 4
  for (const action of ['files-selected', 'upload', 'diagnosis', 'matches-opened', 'designer-selected', 'match', 'designer', 'revision', 'review-preview', 'review']) {
    const previous = index
    index = nextTourStep(index, action)
    assert.equal(index, previous + 1)
  }
  assert.equal(index, 14)
})

test('repeated actions cannot skip subsequent steps', () => {
  const advanced = nextTourStep(1, 'category')
  assert.equal(nextTourStep(advanced, 'category'), advanced)
})

test('loading a sample skips setup and goes to its diagnosis', () => {
  for (const step of [0, 1, 2, 3, 4, 5]) assert.equal(nextTourStep(step, 'sample'), 6)
  assert.equal(nextTourStep(9, 'sample'), 9)
})

test('employee rejection returns the walkthrough to designer resubmission', () => {
  assert.equal(nextTourStep(13, 'review-rejected'), 11)
  assert.equal(nextTourStep(11, 'revision'), 12)
})


test('selecting a file highlights Upload and waits for successful submission', () => {
  assert.equal(nextTourStep(4, 'files-selected'), 5)
  assert.equal(nextTourStep(5, 'files-selected'), 5)
  assert.equal(nextTourStep(5, 'diagnosis'), 5)
  assert.equal(nextTourStep(5, 'upload'), 6)
})


test('opening matched freelancers advances to the list, then brief confirmation', () => {
  assert.equal(nextTourStep(7, 'matches-opened'), 8)
  assert.equal(nextTourStep(8, 'matches-opened'), 8)
  assert.equal(nextTourStep(8, 'designer-selected'), 9)
  assert.equal(nextTourStep(9, 'designer-selected'), 9)
  assert.equal(nextTourStep(9, 'match'), 10)
})

test('closing the matching dialog returns the tour to its opening button', () => {
  assert.equal(nextTourStep(8, 'matches-closed'), 7)
  assert.equal(nextTourStep(9, 'matches-closed'), 7)
  assert.equal(nextTourStep(10, 'matches-closed'), 10)
})


test('the final comparison stays open until Finish is clicked', () => {
  assert.equal(nextTourStep(14, 'comparison'), 14)
  assert.equal(nextTourStep(14, 'sample'), 14)
})
