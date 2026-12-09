export type TourRect = { top: number; left: number; right: number; bottom: number; width: number; height: number }

export function placeTourCard(rect: TourRect | null, viewportWidth: number, viewportHeight: number, cardWidth: number, cardHeight: number) {
  const margin = 16
  const gap = 20
  const width = Math.min(cardWidth, Math.max(0, viewportWidth - margin * 2))
  const height = Math.min(cardHeight, Math.max(0, viewportHeight - margin * 2))
  let left = (viewportWidth - width) / 2
  let top = (viewportHeight - height) / 2
  if (rect) {
    if (rect.right + gap + width <= viewportWidth - margin) {
      left = rect.right + gap
      top = rect.top + (rect.height - height) / 2
    } else if (rect.left - gap - width >= margin) {
      left = rect.left - gap - width
      top = rect.top + (rect.height - height) / 2
    } else if (rect.bottom + gap + height <= viewportHeight - margin) {
      top = rect.bottom + gap
      left = rect.left + (rect.width - width) / 2
    } else if (rect.top - gap - height >= margin) {
      top = rect.top - gap - height
      left = rect.left + (rect.width - width) / 2
    } else {
      top = viewportHeight - height - margin
    }
  }
  return {
    left: Math.max(margin, Math.min(left, viewportWidth - width - margin)),
    top: Math.max(margin, Math.min(top, viewportHeight - height - margin)),
    width,
  }
}
