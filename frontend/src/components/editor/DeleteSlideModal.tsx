import { AlertTriangle, X } from 'lucide-react'
import type { PresentationSlide } from '../../types/presentation'

interface DeleteSlideModalProps {
  slide: PresentationSlide | null
  onClose: () => void
  onConfirm: (slideId: string) => void
}

export function DeleteSlideModal({ slide, onClose, onConfirm }: DeleteSlideModalProps) {
  if (!slide) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-sm rounded-2xl border border-purple-100 bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-rose-50 text-rose-600">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <h2 className="text-base font-bold text-slate-900">Delete slide?</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="rounded-lg p-1 text-slate-400 hover:bg-purple-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-3 text-xs leading-relaxed text-slate-600">
          Remove Slide {slide.slide_number} (&ldquo;{slide.title}&rdquo;)? You can still undo this
          action with Undo (Ctrl+Z).
        </p>

        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl border border-purple-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-purple-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => {
              onConfirm(slide.id)
              onClose()
            }}
            className="rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
          >
            Delete Slide
          </button>
        </div>
      </div>
    </div>
  )
}
