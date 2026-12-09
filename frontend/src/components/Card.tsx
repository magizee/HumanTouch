import type { ReactNode } from 'react'

export function Card({
  label,
  disabled,
  spacious,
  tourId,
  className = '',
  children,
}: {
  label: string
  disabled?: boolean
  spacious?: boolean
  tourId?: string
  className?: string
  children: ReactNode
}) {
  return (
    <section data-tour={tourId} className={`border border-border bg-surface ${spacious ? 'p-6' : 'p-5'} ${disabled ? 'opacity-40' : ''} ${className}`}>
      <h2 className="mb-3 text-sm font-semibold text-ink">{label}</h2>
      {children}
    </section>
  )
}

// min-h-11 (44px) on every tappable control, per the touch-target floor —
// padding alone (py-1/py-2) ran as low as ~28-36px tall before this.
export function Button({
  children,
  onClick,
  disabled,
  variant = 'primary',
  tourId,
}: {
  children: ReactNode
  onClick?: () => void
  disabled?: boolean
  variant?: 'primary' | 'secondary'
  tourId?: string
}) {
  const base =
    'inline-flex min-h-11 items-center justify-center px-5 py-3 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-40'
  const style =
    variant === 'primary'
      ? 'bg-brand text-white hover:bg-brand-dark'
      : 'border border-border text-ink hover:border-brand/50'
  return (
    <button data-tour={tourId} onClick={onClick} disabled={disabled} className={`${base} ${style}`}>
      {children}
    </button>
  )
}

// A smaller tappable control for dense rows (pills, tabs, toggles) — still
// meets the 44px floor via min-h-11, but keeps horizontal padding tight so
// these compact controls read as structurally lighter than primary actions.
export function Pill({
  children,
  onClick,
  active,
  disabled,
  title,
  className = '',
}: {
  children: ReactNode
  onClick?: () => void
  active?: boolean
  disabled?: boolean
  title?: string
  className?: string
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      title={title}
      className={`inline-flex min-h-11 items-center justify-center border px-3 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-40 ${
        active ? 'border-ink bg-ink text-white' : 'border-border text-ink-muted'
      } ${className}`}
    >
      {children}
    </button>
  )
}
