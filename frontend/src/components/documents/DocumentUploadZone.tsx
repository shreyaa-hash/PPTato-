import { FileUp, Loader2, Upload } from 'lucide-react'
import { useRef, useState, type ChangeEvent, type DragEvent } from 'react'
import { formatFileSize } from '../../utils/formatFileSize'

interface DocumentUploadZoneProps {
  isUploading: boolean
  uploadProgress: number
  selectedFile: File | null
  error: string | null
  onFileSelected: (file: File) => void
}

const ACCEPTED_EXTENSIONS = ['.pdf', '.docx', '.pptx']

export function DocumentUploadZone({
  isUploading,
  uploadProgress,
  selectedFile,
  error,
  onFileSelected,
}: DocumentUploadZoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [isDragging, setIsDragging] = useState(false)
  const [localError, setLocalError] = useState<string | null>(null)

  function handleCandidate(file: File | undefined) {
    if (!file) return
    setLocalError(null)
    const lowerName = file.name.toLowerCase()
    const valid = ACCEPTED_EXTENSIONS.some((ext) => lowerName.endsWith(ext))
    if (!valid) {
      setLocalError('Unsupported file type. Please select a .pdf, .docx, or .pptx file.')
      return
    }
    onFileSelected(file)
  }

  function handleInputChange(event: ChangeEvent<HTMLInputElement>) {
    handleCandidate(event.target.files?.[0])
    event.target.value = ''
  }

  function handleDragOver(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    if (!isUploading) {
      setIsDragging(true)
    }
  }

  function handleDragLeave(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setIsDragging(false)
  }

  function handleDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setIsDragging(false)
    if (isUploading) return
    handleCandidate(event.dataTransfer.files?.[0])
  }

  const displayedError = localError || error

  return (
    <section className="rounded-3xl border border-purple-100 bg-white p-6 shadow-xs sm:p-7">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-lg font-bold text-slate-900">Source Documents</h3>
          <p className="mt-0.5 text-xs text-slate-500">
            Upload PDF, Word (.docx), or PowerPoint (.pptx) files up to 15 MB.
          </p>
        </div>

        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          disabled={isUploading}
          className="inline-flex items-center gap-2 rounded-xl bg-purple-600 px-4 py-2.5 text-xs font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60 sm:text-sm"
        >
          {isUploading ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Upload className="h-4 w-4" />
          )}
          <span>{isUploading ? 'Uploading...' : 'Upload Document'}</span>
        </button>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx,.pptx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/vnd.openxmlformats-officedocument.presentationml.presentation"
        onChange={handleInputChange}
        className="hidden"
      />

      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => {
          if (!isUploading) inputRef.current?.click()
        }}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if ((e.key === 'Enter' || e.key === ' ') && !isUploading) {
            e.preventDefault()
            inputRef.current?.click()
          }
        }}
        className={`mt-5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-8 text-center transition ${
          isDragging
            ? 'border-purple-500 bg-purple-50/80'
            : 'border-purple-200 bg-[#FAF9FF] hover:border-purple-300 hover:bg-purple-50/40'
        } ${isUploading ? 'pointer-events-none opacity-80' : ''}`}
      >
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-purple-100 text-purple-700">
          <FileUp className="h-6 w-6" />
        </div>
        <p className="mt-3 text-sm font-semibold text-slate-800">
          {isDragging ? 'Drop your document here' : 'Drag and drop a document, or click to browse'}
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Supported formats: PDF (.pdf), Word (.docx), PowerPoint (.pptx)
        </p>

        {selectedFile && isUploading && (
          <div className="mt-5 w-full max-w-md rounded-xl border border-purple-100 bg-white p-3.5 text-left">
            <div className="flex items-center justify-between gap-2 text-xs">
              <span className="truncate font-semibold text-slate-800">{selectedFile.name}</span>
              <span className="shrink-0 font-mono text-slate-500">
                {formatFileSize(selectedFile.size)} · {uploadProgress}%
              </span>
            </div>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-purple-100">
              <div
                className="h-full rounded-full bg-purple-600 transition-all duration-150"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {displayedError && (
        <div
          role="alert"
          className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700"
        >
          {displayedError}
        </div>
      )}
    </section>
  )
}
