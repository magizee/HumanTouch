import type { ReactNode } from 'react'

export function Card({
  label,
  disabled,
  children,
}: {
  label: string
  disabled?: boolean
  children: ReactNode
}) {
  return (
    <section
      className={`rounded-xl border border-border bg-surface p-5 ${disabled ? 'opacity-40' : ''}`}
    >
      <h2 className="mb-3 text-sm font-semibold text-ink">{label}</h2>
      {children}
    </section>
  )
}

export function Button({
  children,
  onClick,
  disabled,
}: {
  children: ReactNode
  onClick?: () => void
  disabled?: boolean
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className="rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-40"
    >
      {children}
    </button>
  )
}
