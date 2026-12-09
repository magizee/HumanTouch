import { useId } from 'react'

export function ArtworkInUse({ src, medium }: { src: string; medium?: string | null }) {
  const id = useId().replaceAll(':', '')
  const kind = (medium ?? '').toLowerCase()
  const shirt = kind.includes('shirt') || kind.includes('hoodie')
  const cup = kind.includes('cup')
  return <div className="flex flex-col items-center gap-3 bg-[#eee9df] p-4">
    {cup || shirt ? <svg viewBox="0 0 360 300" role="img" aria-label={`Artwork on a ${medium ?? 'product'}`} className="h-64 w-full">
      <defs>
        <linearGradient id={`shade-${id}`}><stop stopColor="#d8d5cc" /><stop offset="0.45" stopColor="#fffdf7" /><stop offset="1" stopColor="#d5d2c9" /></linearGradient>
        <clipPath id={`shape-${id}`}><path d={shirt ? 'M110 35 65 62 23 123 78 153 105 117 105 265 255 265 255 117 282 153 337 123 295 62 250 35Q180 80 110 35Z' : 'M85 55H275L246 263Q180 283 114 263Z'} /></clipPath>
      </defs>
      <ellipse cx="180" cy="283" rx="104" ry="10" fill="#000" opacity="0.08" />
      <path d={shirt ? 'M110 35 65 62 23 123 78 153 105 117 105 265 255 265 255 117 282 153 337 123 295 62 250 35Q180 80 110 35Z' : 'M85 55H275L246 263Q180 283 114 263Z'} fill={`url(#shade-${id})`} stroke="#c8c4ba" strokeWidth="2" />
      <g clipPath={`url(#shape-${id})`}><image href={src} x="127" y={shirt ? 100 : 113} width="106" height="106" preserveAspectRatio="xMidYMid meet" /></g>
      {cup && <><ellipse cx="180" cy="55" rx="100" ry="17" fill="#fdfbf5" stroke="#b8b4aa" strokeWidth="3" /><ellipse cx="180" cy="54" rx="87" ry="10" fill="#60432f" /></>}
    </svg> : kind.includes('website') || kind.includes('hero') || kind.includes('banner') || kind.includes('screenshot') ?
      <div className="w-full overflow-hidden rounded-lg border border-border bg-white shadow-lg"><div className="border-b border-border bg-surface-muted p-2 text-xs text-ink-muted">● ● ●</div><img src={src} alt="Artwork in a website layout" className="h-48 w-full object-contain" /></div> :
      <div className={`flex h-48 w-full max-w-sm items-center justify-center border border-[#ded6c8] bg-[#fffdf7] shadow-lg ${kind.includes('sign') ? 'border-8' : ''}`}><img src={src} alt={`Artwork on ${medium ?? 'printed material'}`} className="h-32 max-w-[75%] object-contain" /></div>}
    <p className="text-xs text-ink-muted">{medium ?? 'Real-world placement'} · Placement preview</p>
  </div>
}
