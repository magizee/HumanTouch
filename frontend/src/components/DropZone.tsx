import { useState, type DragEvent } from 'react'

type DropZoneProps = {
  onFile: (file: File) => void
  accept?: string
  fileName?: string | null
}

export function DropZone({ onFile, accept = 'image/*', fileName }: DropZoneProps) {
  const [isOver, setIsOver] = useState(false)

  function handleDrop(e: DragEvent<HTMLLabelElement>) {
    e.preventDefault()
    setIsOver(false)
    const file = e.dataTransfer.files[0]
    if (file) onFile(file)
  }

  return (
    <label
      onDragOver={(e) => {
        e.preventDefault()
        setIsOver(true)
      }}
      onDragLeave={() => setIsOver(false)}
      onDrop={handleDrop}
      className={`flex h-28 cursor-pointer items-center justify-center rounded-lg border-2 border-dashed text-sm transition-colors ${
        isOver
          ? 'border-brand bg-brand/5 text-brand'
          : 'border-border text-ink-muted hover:border-brand/50'
      }`}
    >
      {fileName ?? 'Drag and drop'}
      <input
        type="file"
        accept={accept}
        className="hidden"
        onChange={(e) => {
          const file = e.target.files?.[0]
          if (file) onFile(file)
        }}
      />
    </label>
  )
}
