export type TourAction = 'category' | 'intake' | 'authorship' | 'files-selected' | 'upload' | 'diagnosis' | 'matches-opened' | 'designer-selected' | 'matches-closed' | 'match' | 'designer' | 'revision' | 'review-preview' | 'review' | 'review-rejected' | 'comparison' | 'sample'

const expectedActions: Partial<Record<number, TourAction>> = {
  1: 'category', 2: 'intake', 3: 'authorship', 4: 'files-selected', 5: 'upload',
  6: 'diagnosis', 7: 'matches-opened', 8: 'designer-selected', 9: 'match',
  10: 'designer', 11: 'revision', 12: 'review-preview',
  13: 'review',
}

export function nextTourStep(index: number, action: TourAction): number {
  if (action === 'sample' && index <= 5) return 6
  if ((index === 8 || index === 9) && action === 'matches-closed') return 7
  if (index === 13 && action === 'review-rejected') return 11
  return expectedActions[index] === action ? index + 1 : index
}

export function tourProgress(action: TourAction) {
  window.dispatchEvent(new CustomEvent('walkthrough-action', { detail: action }))
}
