import { useState, type DragEvent } from 'react'

type DropZoneProps = {
  onFiles: (files: File[]) => void
  accept?: string
  multiple?: boolean
  label?: string
  fileNames?: string[]
}

export function DropZone({ onFiles, accept = 'image/*', multiple = false, label, fileNames }: DropZoneProps) {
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
      }`}
    >
      {display}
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
