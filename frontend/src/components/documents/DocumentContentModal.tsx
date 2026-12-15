import { Check, Copy, Loader2, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { DocumentContentResponse } from '../../types/document'

interface DocumentContentModalProps {
  isOpen: boolean
  isLoading: boolean
  error: string | null
  content: DocumentContentResponse | null
  onClose: () => void
}

export function DocumentContentModal({
  isOpen,
  isLoading,
  error,
  content,
  onClose,
}: DocumentContentModalProps) {
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    if (!isOpen) return
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [isOpen, onClose])

  if (!isOpen) return null

  async function handleCopy() {
    if (!content?.extracted_text) return
    try {
      await navigator.clipboard.writeText(content.extracted_text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1800)
    } catch {
      // Ignore clipboard failures in restricted environments.
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="extracted-text-title"
    >
      <div className="flex max-h-[85vh] w-full max-w-3xl flex-col rounded-2xl border border-purple-100 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-purple-100 px-6 py-4">
          <div className="min-w-0">
            <h2 id="extracted-text-title" className="truncate text-base font-bold text-slate-900">
              {content?.original_filename || 'Extracted Document Text'}
            </h2>
            {content && (
              <p className="mt-0.5 text-xs text-slate-500">
                {content.extraction_metadata.char_count.toLocaleString()} characters · status:{' '}
                {content.extraction_status}
              </p>
            )}
          </div>

          <div className="flex items-center gap-2">
            {content?.extracted_text && (
              <button
                type="button"
                onClick={() => void handleCopy()}
                className="inline-flex items-center gap-1.5 rounded-lg border border-purple-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                <span>{copied ? 'Copied' : 'Copy'}</span>
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              aria-label="Close extracted text"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-purple-50 hover:text-slate-700"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
              <span className="ml-2 text-sm text-slate-500">Loading extracted text...</span>
            </div>
          ) : error ? (
            <p className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs font-medium text-rose-700">
              {error}
            </p>
          ) : !content?.extracted_text ? (
            <p className="text-sm text-slate-500">
              No extractable text was found in this document.
            </p>
          ) : (
            <pre className="whitespace-pre-wrap rounded-xl border border-purple-100 bg-[#FAF9FF] p-4 font-mono text-xs leading-relaxed text-slate-800">
              {content.extracted_text}
            </pre>
          )}
        </div>
      </div>
    </div>
  )
}
