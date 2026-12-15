import { Eye, FileText, Loader2, Sparkles, BrainCircuit, Trash2 } from 'lucide-react'
import type { ProjectDocument } from '../../types/document'
import { formatFileSize } from '../../utils/formatFileSize'

interface DocumentListSectionProps {
  documents: ProjectDocument[]
  isLoading: boolean
  deletingId: string | null
  activeAiDocId: string | null
  activeAiMode: 'summary' | 'analysis' | null
  aiConfigured: boolean
  onViewText: (doc: ProjectDocument) => void
  onSummarize: (doc: ProjectDocument) => void
  onAnalyze: (doc: ProjectDocument) => void
  onDelete: (doc: ProjectDocument) => void
}

const STATUS_BADGE: Record<ProjectDocument['extraction_status'], string> = {
  completed: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  empty: 'bg-amber-50 text-amber-700 ring-amber-200',
  failed: 'bg-rose-50 text-rose-700 ring-rose-200',
}

export function DocumentListSection({
  documents,
  isLoading,
  deletingId,
  activeAiDocId,
  activeAiMode,
  aiConfigured,
  onViewText,
  onSummarize,
  onAnalyze,
  onDelete,
}: DocumentListSectionProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center rounded-3xl border border-purple-100 bg-white py-12">
        <Loader2 className="h-6 w-6 animate-spin text-purple-600" />
        <span className="ml-2.5 text-sm font-medium text-slate-500">Loading documents...</span>
      </div>
    )
  }

  if (documents.length === 0) {
    return (
      <div className="rounded-3xl border border-purple-100 bg-white p-8 text-center">
        <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-2xl bg-[#F5F3FF] text-purple-600">
          <FileText className="h-5 w-5" />
        </div>
        <h4 className="mt-3 text-sm font-bold text-slate-900">No documents uploaded yet</h4>
        <p className="mt-1 text-xs text-slate-500">
          Upload a PDF, Word, or PowerPoint file above to extract text and run AI analysis.
        </p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {documents.map((doc) => {
        const hasText = doc.extraction_status === 'completed'
        const isSummarizing = activeAiDocId === doc.id && activeAiMode === 'summary'
        const isAnalyzing = activeAiDocId === doc.id && activeAiMode === 'analysis'
        const isDeleting = deletingId === doc.id

        return (
          <article
            key={doc.id}
            className="flex flex-col justify-between gap-4 rounded-2xl border border-purple-100 bg-white p-5 shadow-xs sm:flex-row sm:items-center"
          >
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded-md bg-purple-100 px-2 py-0.5 text-[11px] font-bold uppercase text-purple-800">
                  {doc.file_type}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold capitalize ring-1 ${STATUS_BADGE[doc.extraction_status]}`}
                >
                  {doc.extraction_status}
                </span>
                <span className="text-xs text-slate-400">{formatFileSize(doc.file_size)}</span>
              </div>

              <h4 className="mt-2 truncate text-sm font-semibold text-slate-900" title={doc.original_filename}>
                {doc.original_filename}
              </h4>

              <p className="mt-1 text-xs text-slate-500">
                {doc.extraction_metadata.char_count.toLocaleString()} chars
                {doc.extraction_metadata.page_count !== null &&
                  ` · ${doc.extraction_metadata.page_count} pages`}
                {doc.extraction_metadata.slide_count !== null &&
                  ` · ${doc.extraction_metadata.slide_count} slides`}
                {doc.extraction_metadata.message ? ` · ${doc.extraction_metadata.message}` : ''}
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => onViewText(doc)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-purple-50"
              >
                <Eye className="h-3.5 w-3.5 text-purple-600" />
                <span>View Text</span>
              </button>

              <button
                type="button"
                onClick={() => onSummarize(doc)}
                disabled={!hasText || !aiConfigured || Boolean(activeAiDocId)}
                title={
                  !aiConfigured
                    ? 'AI provider unavailable'
                    : !hasText
                      ? 'No extractable text available'
                      : 'Summarize document with AI'
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-[#F5F3FF] px-3 py-1.5 text-xs font-semibold text-purple-800 transition hover:bg-purple-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isSummarizing ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Sparkles className="h-3.5 w-3.5" />
                )}
                <span>{isSummarizing ? 'Summarizing...' : 'Summarize'}</span>
              </button>

              <button
                type="button"
                onClick={() => onAnalyze(doc)}
                disabled={!hasText || !aiConfigured || Boolean(activeAiDocId)}
                title={
                  !aiConfigured
                    ? 'AI provider unavailable'
                    : !hasText
                      ? 'No extractable text available'
                      : 'Analyze content structure with AI'
                }
                className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-[#F5F3FF] px-3 py-1.5 text-xs font-semibold text-purple-800 transition hover:bg-purple-100 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isAnalyzing ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <BrainCircuit className="h-3.5 w-3.5" />
                )}
                <span>{isAnalyzing ? 'Analyzing...' : 'Analyze'}</span>
              </button>

              <button
                type="button"
                onClick={() => onDelete(doc)}
                disabled={isDeleting}
                aria-label={`Delete ${doc.original_filename}`}
                className="inline-flex items-center gap-1 rounded-xl border border-rose-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-rose-600 transition hover:bg-rose-50 disabled:opacity-50"
              >
                {isDeleting ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Trash2 className="h-3.5 w-3.5" />
                )}
                <span className="sr-only sm:not-sr-only">Delete</span>
              </button>
            </div>
          </article>
        )
      })}
    </div>
  )
}
