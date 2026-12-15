import { FileText, Loader2, Sparkles, Wand2 } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import type { ProjectDocument } from '../../types/document'
import type {
  GeneratePresentationPayload,
  GenerationSettings,
} from '../../types/presentation'

interface PresentationGeneratorFormProps {
  projectTitle: string
  documents: ProjectDocument[]
  aiReady: boolean
  isGenerating: boolean
  initialSettings?: GenerationSettings | null
  error: string | null
  onSubmit: (payload: GeneratePresentationPayload) => Promise<void>
  onCancel?: () => void
}

const AUDIENCE_OPTIONS = [
  'General audience',
  'Students',
  'Teachers',
  'Professionals',
  'Business executives',
] as const

const TONE_OPTIONS = [
  'Professional',
  'Academic',
  'Simple and educational',
  'Creative',
  'Business',
  'Technical',
] as const

const PURPOSE_OPTIONS = [
  'Inform and align',
  'Educate and explain',
  'Pitch or persuade',
  'Project status update',
  'Technical walkthrough',
] as const

const LANGUAGE_OPTIONS = [
  'English',
  'Spanish',
  'French',
  'German',
  'Hindi',
  'Portuguese',
] as const

const STATUS_MESSAGES = [
  'Understanding your topic...',
  'Organizing your content...',
  'Creating your slides...',
  'Validating your presentation...',
]

export function PresentationGeneratorForm({
  projectTitle,
  documents,
  aiReady,
  isGenerating,
  initialSettings,
  error,
  onSubmit,
  onCancel,
}: PresentationGeneratorFormProps) {
  const usableDocs = documents.filter((d) => d.extraction_status === 'completed')

  const [title, setTitle] = useState(
    initialSettings?.title || (projectTitle !== 'Untitled Presentation' ? projectTitle : ''),
  )
  const [topic, setTopic] = useState(initialSettings?.topic || '')
  const [purpose, setPurpose] = useState(initialSettings?.purpose || 'Inform and align')
  const [audience, setAudience] = useState(initialSettings?.audience || 'General audience')
  const [slideCount, setSlideCount] = useState(initialSettings?.slide_count || 8)
  const [language, setLanguage] = useState(initialSettings?.language || 'English')
  const [tone, setTone] = useState(initialSettings?.tone || 'Professional')
  const [additionalInstructions, setAdditionalInstructions] = useState(
    initialSettings?.additional_instructions || '',
  )
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>(
    initialSettings?.source_document_ids || [],
  )
  const [validationError, setValidationError] = useState<string | null>(null)
  const [statusIndex, setStatusIndex] = useState(0)

  useEffect(() => {
    if (!isGenerating) {
      setStatusIndex(0)
      return
    }
    const timer = window.setInterval(() => {
      setStatusIndex((prev) => (prev < STATUS_MESSAGES.length - 1 ? prev + 1 : prev))
    }, 2800)
    return () => window.clearInterval(timer)
  }, [isGenerating])

  function toggleDocument(docId: string) {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId],
    )
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationError(null)

    const validSelectedIds = selectedDocIds.filter((id) => usableDocs.some((d) => d.id === id))
    if (!topic.trim() && validSelectedIds.length === 0) {
      setValidationError(
        'Enter a presentation topic/prompt or select at least one extracted source document.',
      )
      return
    }

    await onSubmit({
      title: title.trim() || null,
      topic: topic.trim() || null,
      purpose,
      audience,
      slide_count: slideCount,
      language,
      tone,
      additional_instructions: additionalInstructions.trim() || null,
      source_document_ids: validSelectedIds,
    })
  }

  const displayedError = validationError || error

  return (
    <section className="rounded-3xl border border-purple-100 bg-white p-6 shadow-xs sm:p-8">
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-purple-100 pb-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-purple-100 text-purple-700">
            <Wand2 className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-900">Generate Presentation</h3>
            <p className="text-xs text-slate-500">
              Ideas in. Magic out. Generate structured slides from a prompt, uploaded documents, or
              both.
            </p>
          </div>
        </div>

        {onCancel && (
          <button
            type="button"
            onClick={onCancel}
            disabled={isGenerating}
            className="rounded-xl border border-purple-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
          >
            Back to Preview
          </button>
        )}
      </div>

      <form onSubmit={(e) => void handleSubmit(e)} className="mt-6 space-y-5">
        {displayedError && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700"
          >
            {displayedError}
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="gen-title" className="block text-xs font-semibold text-slate-700">
              Presentation Title (optional)
            </label>
            <input
              id="gen-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Q4 Product Strategy"
              disabled={isGenerating}
              className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100 disabled:bg-slate-50"
            />
          </div>

          <div>
            <label htmlFor="gen-slide-count" className="block text-xs font-semibold text-slate-700">
              Slide Count: <span className="text-purple-700">{slideCount} slides</span>
            </label>
            <div className="mt-2.5 flex items-center gap-3">
              <span className="text-xs text-slate-400">5</span>
              <input
                id="gen-slide-count"
                type="range"
                min={5}
                max={20}
                value={slideCount}
                onChange={(e) => setSlideCount(Number(e.target.value))}
                disabled={isGenerating}
                className="h-2 w-full cursor-pointer accent-purple-600"
              />
              <span className="text-xs text-slate-400">20</span>
            </div>
          </div>
        </div>

        <div>
          <label htmlFor="gen-topic" className="block text-xs font-semibold text-slate-700">
            Topic or Prompt
          </label>
          <textarea
            id="gen-topic"
            rows={3}
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Describe what you want to present, key themes, or specific points to cover..."
            disabled={isGenerating}
            className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100 disabled:bg-slate-50"
          />
        </div>

        {/* Source Document Selector */}
        <div>
          <div className="flex items-center justify-between">
            <label className="block text-xs font-semibold text-slate-700">
              Source Documents (optional)
            </label>
            <span className="text-[11px] text-slate-400">
              {selectedDocIds.length} selected
            </span>
          </div>

          {usableDocs.length === 0 ? (
            <p className="mt-1.5 rounded-xl border border-purple-100 bg-[#FAF9FF] px-3.5 py-2.5 text-xs text-slate-500">
              No extracted documents available yet. Upload a PDF, DOCX, or PPTX below to ground
              slides in your files.
            </p>
          ) : (
            <div className="mt-1.5 grid gap-2 sm:grid-cols-2">
              {usableDocs.map((doc) => {
                const checked = selectedDocIds.includes(doc.id)
                return (
                  <label
                    key={doc.id}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 text-xs transition ${
                      checked
                        ? 'border-purple-400 bg-purple-50/70 text-purple-950'
                        : 'border-purple-100 bg-[#FAF9FF] text-slate-700 hover:border-purple-200'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleDocument(doc.id)}
                      disabled={isGenerating}
                      className="h-4 w-4 rounded border-purple-300 text-purple-600 focus:ring-purple-500"
                    />
                    <FileText className="h-4 w-4 shrink-0 text-purple-600" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-semibold">{doc.original_filename}</p>
                      <p className="text-[11px] text-slate-500">
                        {doc.file_type.toUpperCase()} ·{' '}
                        {doc.extraction_metadata.char_count.toLocaleString()} chars
                      </p>
                    </div>
                  </label>
                )
              })}
            </div>
          )}
        </div>

        {/* Generation Settings Grid */}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label htmlFor="gen-audience" className="block text-xs font-semibold text-slate-700">
              Audience
            </label>
            <select
              id="gen-audience"
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
              disabled={isGenerating}
              className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100"
            >
              {AUDIENCE_OPTIONS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="gen-tone" className="block text-xs font-semibold text-slate-700">
              Writing Tone
            </label>
            <select
              id="gen-tone"
              value={tone}
              onChange={(e) => setTone(e.target.value)}
              disabled={isGenerating}
              className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100"
            >
              {TONE_OPTIONS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="gen-purpose" className="block text-xs font-semibold text-slate-700">
              Purpose
            </label>
            <select
              id="gen-purpose"
              value={purpose}
              onChange={(e) => setPurpose(e.target.value)}
              disabled={isGenerating}
              className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100"
            >
              {PURPOSE_OPTIONS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="gen-language" className="block text-xs font-semibold text-slate-700">
              Language
            </label>
            <select
              id="gen-language"
              value={language}
              onChange={(e) => setLanguage(e.target.value)}
              disabled={isGenerating}
              className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100"
            >
              {LANGUAGE_OPTIONS.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div>
          <label htmlFor="gen-notes" className="block text-xs font-semibold text-slate-700">
            Additional Instructions (optional)
          </label>
          <input
            id="gen-notes"
            type="text"
            value={additionalInstructions}
            onChange={(e) => setAdditionalInstructions(e.target.value)}
            placeholder="e.g., Include a comparison slide and keep bullets under 12 words"
            disabled={isGenerating}
            className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100 disabled:bg-slate-50"
          />
        </div>

        {isGenerating && (
          <div className="flex items-center gap-3 rounded-2xl border border-purple-200 bg-[#F5F3FF] px-4 py-3 text-xs font-medium text-purple-900">
            <Loader2 className="h-4 w-4 shrink-0 animate-spin text-purple-600" />
            <span>{STATUS_MESSAGES[statusIndex]}</span>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
          <button
            type="submit"
            disabled={!aiReady || isGenerating}
            className="inline-flex items-center gap-2 rounded-xl bg-purple-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isGenerating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            <span>{isGenerating ? 'Generating Presentation...' : 'Generate Presentation'}</span>
          </button>
        </div>
      </form>
    </section>
  )
}
