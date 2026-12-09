import { useState, type DragEvent } from 'react'

type DropZoneProps = {
  onFiles: (files: File[]) => void
  accept?: string
  multiple?: boolean
  label?: string
  fileNames?: string[]
  tourId?: string
  className?: string
}

export function DropZone({ onFiles, accept = 'image/*', multiple = false, label, fileNames, tourId, className = '' }: DropZoneProps) {
  const [isOver, setIsOver] = useState(false)

  function handleDrop(e: DragEvent<HTMLLabelElement>) {
    e.preventDefault()
    setIsOver(false)
    const files = Array.from(e.dataTransfer.files)
    if (files.length) onFiles(multiple ? files : [files[0]])
  }

  const display = fileNames && fileNames.length > 0 ? fileNames.join(', ') : (label ?? 'Drag and drop')

  return (
    <label
      data-tour={tourId}
      onDragOver={(e) => {
        e.preventDefault()
        setIsOver(true)
      }}
      onDragLeave={() => setIsOver(false)}
      onDrop={handleDrop}
      className={`flex h-28 cursor-pointer items-center justify-center border-2 border-dashed px-3 text-center text-sm transition-colors ${
        isOver
          ? 'border-brand bg-brand/5 text-brand'
          : 'border-border text-ink-muted hover:border-brand/50'
      } ${className}`}
    >
      <span className="flex min-w-0 flex-col items-center gap-2">
        <svg
          aria-hidden="true"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="h-8 w-8 shrink-0"
        >
          <path d="M12 16V3m-5 5 5-5 5 5M4 15v5a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-5" />
        </svg>
        <span className="break-all">{display}</span>
      </span>
      <input
        type="file"
        accept={accept}
        multiple={multiple}
        className="hidden"
        onChange={(e) => {
          const files = Array.from(e.target.files ?? [])
          if (files.length) onFiles(files)
        }}
      />
    </label>
  )
}
