import { ImagePlus, Upload, X } from 'lucide-react'
import { useState, type ChangeEvent, type FormEvent } from 'react'

interface ImageInsertModalProps {
  isOpen: boolean
  title?: string
  onClose: () => void
  onInsert: (src: string, alt: string) => void
}

export function ImageInsertModal({
  isOpen,
  title = 'Insert Image',
  onClose,
  onInsert,
}: ImageInsertModalProps) {
  const [url, setUrl] = useState('')
  const [alt, setAlt] = useState('Slide visual')
  const [error, setError] = useState<string | null>(null)

  if (!isOpen) return null

  function handleUrlSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = url.trim()
    if (!trimmed.startsWith('https://') && !trimmed.startsWith('http://')) {
      setError('Enter a valid http:// or https:// image URL, or upload an image file below.')
      return
    }
    setError(null)
    onInsert(trimmed, alt.trim() || 'Slide visual')
    setUrl('')
    onClose()
  }

  function handleFileUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    if (!file.type.startsWith('image/')) {
      setError('Please select a valid image file (PNG, JPG, WebP, or SVG).')
      return
    }
    if (file.size > 1.5 * 1024 * 1024) {
      setError('Image must be 1.5 MB or smaller.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setError(null)
        onInsert(reader.result, file.name)
        onClose()
      }
    }
    reader.readAsDataURL(file)
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
    >
      <div className="w-full max-w-md rounded-2xl border border-purple-100 bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ImagePlus className="h-5 w-5 text-purple-600" />
            <h2 className="text-base font-bold text-slate-900">{title}</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close image dialog"
            className="rounded-lg p-1 text-slate-400 hover:bg-purple-50 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleUrlSubmit} className="mt-4 space-y-3.5">
          <div>
            <label className="block text-xs font-semibold text-slate-700">Image URL</label>
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com/image.png"
              className="mt-1 w-full rounded-xl border border-purple-200 px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-700">Alt Description</label>
            <input
              type="text"
              value={alt}
              onChange={(e) => setAlt(e.target.value)}
              className="mt-1 w-full rounded-xl border border-purple-200 px-3 py-2 text-xs focus:border-purple-500 focus:outline-none"
            />
          </div>

          <button
            type="submit"
            className="w-full rounded-xl bg-purple-600 px-4 py-2 text-xs font-semibold text-white hover:bg-purple-700"
          >
            Insert from URL
          </button>
        </form>

        <div className="my-4 flex items-center gap-3 text-[11px] text-slate-400">
          <span className="h-px flex-1 bg-purple-100" />
          <span>or</span>
          <span className="h-px flex-1 bg-purple-100" />
        </div>

        <label className="flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-purple-300 bg-[#FAF9FF] px-4 py-3 text-xs font-semibold text-purple-800 hover:bg-purple-50">
          <Upload className="h-4 w-4" />
          <span>Upload Image File (max 1.5 MB)</span>
          <input type="file" accept="image/*" onChange={handleFileUpload} className="hidden" />
        </label>

        {error && (
          <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
            {error}
          </p>
        )}
      </div>
    </div>
  )
}
