import type { Assessment } from '../types'

type Issue = NonNullable<Assessment['flags']>[number]
export type ImageReport = { flags: Issue[]; scores: Record<string, number>; overall: number; visual: number }
const bound = (number: number) => Math.max(0, Math.min(100, Math.round(number)))
export const blendCreativity = (visual: number, likelihood: number) => bound((visual + 100 - likelihood) / 2)

async function isCmyk(blob: Blob) {
  const bytes = new Uint8Array(await blob.slice(0, 65536).arrayBuffer())
  if (bytes[0] !== 0xff || bytes[1] !== 0xd8) return false
  let i = 2
  while (i + 8 < bytes.length) {
    if (bytes[i++] !== 0xff) continue
    while (bytes[i] === 0xff) i++
    const marker = bytes[i++]
    const length = bytes[i] * 256 + bytes[i + 1]
    if ([0xc0, 0xc1, 0xc2, 0xc3].includes(marker)) return bytes[i + 7] === 4
    if (length < 2 || marker === 0xda) break
    i += length
  }
  return false
}

let ocr: Promise<import('tesseract.js').Worker> | undefined
async function textHeight(blob: Blob, width: number, widthMm: number) {
  const { createWorker } = await import('tesseract.js')
  ocr ??= createWorker('eng')
  const worker = await ocr
  const { data } = await worker.recognize(blob, {}, { blocks: true, text: true })
  const heights: number[] = []
  for (const block of data.blocks ?? []) for (const paragraph of block.paragraphs) for (const line of paragraph.lines) for (const word of line.words) {
    if (word.text.trim() && word.confidence > 0) heights.push((word.bbox.y1 - word.bbox.y0) / width * widthMm)
  }
  return heights.length ? Math.min(...heights) : null
}

export async function analyzeImage(blob: Blob, size: string, format: string, category: string): Promise<ImageReport> {
  const [widthMm, heightMm] = size.toLowerCase().split('x').map(Number)
  if (!widthMm || !heightMm || widthMm <= 0 || heightMm <= 0) throw new Error('Choose a valid artwork size.')
  const image = await createImageBitmap(blob)
  const width = image.width
  const height = image.height
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 256
  const context = canvas.getContext('2d', { willReadFrequently: true })!
  context.fillStyle = 'white'
  context.fillRect(0, 0, 256, 256)
  context.drawImage(image, 0, 0, 256, 256)
  image.close()
  const { data } = context.getImageData(0, 0, 256, 256)
  const histogram = new Array<number>(256).fill(0)
  const channels = [[], [], []] as number[][]
  const colors = new Set<number>()
  let edges = 0
  const luminance: number[] = []
  for (let pixel = 0; pixel < 65536; pixel++) {
    const offset = pixel * 4
    const gray = Math.round(data[offset] * 0.299 + data[offset + 1] * 0.587 + data[offset + 2] * 0.114)
    luminance.push(gray)
    histogram[gray]++
    for (let channel = 0; channel < 3; channel++) channels[channel].push(data[offset + channel])
    colors.add((data[offset] >> 5) * 64 + (data[offset + 1] >> 5) * 8 + (data[offset + 2] >> 5))
    if (pixel % 256 && Math.abs(gray - luminance[pixel - 1]) > 40) edges++
  }
  function percentile(fraction: number) {
    let total = 0
    for (let value = 0; value < 256; value++) { total += histogram[value]; if (total >= 65536 * fraction) return value }
    return 255
  }
  const contrast = (percentile(0.95) / 255 + 0.05) / (percentile(0.05) / 255 + 0.05)
  const background = channels.map((channel) => channel.sort((a, b) => a - b)[32768])
  let border = 0
  let borderContent = 0
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) {
    if (x >= 3 && x < 253 && y >= 3 && y < 253) continue
    border++
    const offset = (y * 256 + x) * 4
    if (Math.abs(data[offset] - background[0]) + Math.abs(data[offset + 1] - background[1]) + Math.abs(data[offset + 2] - background[2]) > 30) borderContent++
  }
  const edgeFraction = borderContent / border
  const dpi = Math.min(width / (widthMm / 25.4), height / (heightMm / 25.4))
  const print = format.toLowerCase().includes('print')
  const cmyk = !print || await isCmyk(blob)
  const flags: Issue[] = []
  const scores: Record<string, number> = { contrast: bound(contrast / 3 * 60), bleed: bound(100 - edgeFraction / 0.08 * 60) }
  if (category !== 'website') {
    scores.resolution = bound(dpi / 150 * 100)
    scores.color_mode = cmyk ? 100 : 35
    if (dpi < 150) flags.push({ flag_type: 'resolution', detail: `Effective resolution is ${Math.round(dpi)} DPI at ${size} mm; print needs at least 150 DPI.`, severity: 'high' })
    if (!cmyk) flags.push({ flag_type: 'color_mode', detail: 'Artwork uses RGB colors; the selected print use needs CMYK.', severity: 'medium' })
  }
  if (contrast < 3) flags.push({ flag_type: 'contrast', detail: `Estimated contrast is ${contrast.toFixed(1)}:1; the target is at least 3:1.`, severity: 'medium' })
  if (edgeFraction > 0.08) flags.push({ flag_type: 'bleed', detail: 'Artwork reaches the edge without a clear safety margin.', severity: 'medium' })
  if (category !== 'tshirt') {
    try {
      const smallest = await textHeight(blob, width, widthMm)
      scores.legibility = smallest == null ? 100 : bound(smallest / 3 * 100)
      if (smallest != null && smallest < 3) flags.push({ flag_type: 'legibility', detail: `Smallest lettering is approximately ${smallest.toFixed(1)} mm; aim for at least 3 mm.`, severity: 'high' })
    } catch {
      scores.legibility = 50
      flags.push({ flag_type: 'legibility', detail: 'Text could not be checked automatically. Please inspect the lettering at the intended size.', severity: 'warning' })
    }
  }
  const visual = bound((Math.min(1, edges / 65536 / 0.15) + Math.min(1, colors.size / 64)) / 2 * 100)
  scores.creativity = visual
  const overall = Math.max(0, 100 - flags.reduce((total, flag) => total + (flag.severity === 'high' ? 30 : flag.severity === 'medium' ? 15 : 10), 0))
  return { flags, scores, overall, visual }
}

let classifier: Promise<(input: string, options?: { top_k: number }) => Promise<unknown>> | undefined
export async function detectAi(blob: Blob): Promise<number> {
  const { pipeline, env } = await import('@huggingface/transformers')
  env.allowLocalModels = false
  env.backends.onnx.wasm!.numThreads = 1
  classifier ??= pipeline('image-classification', 'Organika/sdxl-detector', { dtype: 'fp32', device: 'wasm' }) as unknown as typeof classifier
  const url = URL.createObjectURL(blob)
  try {
    const classify = await classifier!
    const result = await classify(url, { top_k: 2 }) as { label: string; score: number }[]
    const ai = result.find((item) => item.label.toLowerCase() === 'artificial')
    if (!ai || !Number.isFinite(ai.score)) throw new Error('No detector prediction available.')
    return ai.score
  } catch (error) {
    classifier = undefined
    throw error
  } finally { URL.revokeObjectURL(url) }
}
