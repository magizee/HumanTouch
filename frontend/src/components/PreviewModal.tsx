export function PreviewModal({ src, onClose }: { src: string; onClose: () => void }) {
  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-6"
      onClick={onClose}
    >
      <div
        className="max-h-full max-w-lg border border-border bg-surface p-3"
        onClick={(e) => e.stopPropagation()}
      >
        <img src={src} alt="Preview" className="max-h-[70vh] max-w-full object-contain" />
        <button
          onClick={onClose}
          className="mt-2 w-full border border-border px-3 py-1 text-sm font-semibold text-ink hover:border-brand/50"
        >
          Close
        </button>
      </div>
    </div>
  )
}
