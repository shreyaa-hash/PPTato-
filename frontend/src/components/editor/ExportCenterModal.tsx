import { CheckCircle2, Download, FileSpreadsheet, FileText, Loader2, X } from 'lucide-react'
import { useEffect, useState } from 'react'

interface ExportCenterModalProps {
  isOpen: boolean
  presentationTitle: string
  slideCount: number
  onClose: () => void
  onExport: (format: 'pptx' | 'pdf') => Promise<string>
}

export function ExportCenterModal({
  isOpen,
  presentationTitle,
  slideCount,
  onClose,
  onExport,
}: ExportCenterModalProps) {
  const [activeFormat, setActiveFormat] = useState<'pptx' | 'pdf' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [completedFile, setCompletedFile] = useState<string | null>(null)

  useEffect(() => {
    if (isOpen) {
      setError(null)
      setCompletedFile(null)
    }
  }, [isOpen])

  useEffect(() => {
    if (!isOpen) return
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !activeFormat) {
        onClose()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [isOpen, activeFormat, onClose])

  if (!isOpen) return null

  async function handleExport(format: 'pptx' | 'pdf') {
    if (activeFormat) return
    setActiveFormat(format)
    setError(null)
    setCompletedFile(null)
    try {
      const filename = await onExport(format)
      setCompletedFile(filename)
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to export ${format.toUpperCase()}.`)
    } finally {
      setActiveFormat(null)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="export-center-title"
    >
      <div className="w-full max-w-md rounded-2xl border border-purple-100 bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3 border-b border-purple-100 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-100 text-purple-700">
              <Download className="h-4 w-4" />
            </div>
            <div>
              <h2 id="export-center-title" className="text-base font-bold text-slate-900">
                Export Center
              </h2>
              <p className="text-xs text-slate-500">
                {presentationTitle} · {slideCount} {slideCount === 1 ? 'slide' : 'slides'} (16:9)
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            disabled={Boolean(activeFormat)}
            aria-label="Close Export Center"
            className="rounded-lg p-1 text-slate-400 hover:bg-purple-50 hover:text-slate-700 disabled:opacity-40"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-5 space-y-3">
          <button
            type="button"
            onClick={() => void handleExport('pptx')}
            disabled={Boolean(activeFormat)}
            className="flex w-full items-center justify-between rounded-2xl border border-purple-200 bg-[#FAF9FF] p-4 text-left transition hover:border-purple-400 hover:bg-purple-50/70 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-purple-600 text-white">
                <FileSpreadsheet className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-bold text-slate-900">Export to PowerPoint (.pptx)</p>
                <p className="text-xs text-slate-500">
                  Editable slides, shapes, images, and charts
                </p>
              </div>
            </div>
            {activeFormat === 'pptx' ? (
              <Loader2 className="h-5 w-5 animate-spin text-purple-600" />
            ) : (
              <Download className="h-4 w-4 text-purple-600" />
            )}
          </button>

          <button
            type="button"
            onClick={() => void handleExport('pdf')}
            disabled={Boolean(activeFormat)}
            className="flex w-full items-center justify-between rounded-2xl border border-purple-200 bg-[#FAF9FF] p-4 text-left transition hover:border-purple-400 hover:bg-purple-50/70 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-800 text-white">
                <FileText className="h-5 w-5" />
              </div>
              <div>
                <p className="text-sm font-bold text-slate-900">Export to PDF (.pdf)</p>
                <p className="text-xs text-slate-500">
                  16:9 widescreen document ready for sharing
                </p>
              </div>
            </div>
            {activeFormat === 'pdf' ? (
              <Loader2 className="h-5 w-5 animate-spin text-purple-600" />
            ) : (
              <Download className="h-4 w-4 text-purple-600" />
            )}
          </button>
        </div>

        {completedFile && (
          <div
            role="status"
            className="mt-4 flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-800"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
            <span className="truncate">Exported {completedFile} successfully.</span>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700"
          >
            {error}
          </div>
        )}
      </div>
    </div>
  )
}
