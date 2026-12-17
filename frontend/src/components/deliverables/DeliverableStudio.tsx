import {
  BookOpen,
  ClipboardList,
  Download,
  Eye,
  FileText,
  HelpCircle,
  Loader2,
  Mic,
  RefreshCw,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import {
  ApiError,
  deleteDeliverable,
  exportDeliverableFile,
  fetchDeliverables,
  generateDeliverable,
  regenerateDeliverable,
  updateDeliverable,
} from '../../services/api'
import type {
  Deliverable,
  DeliverableType,
  HandoutFormat,
  QuizDifficulty,
  QuizQuestionType,
  ReportLength,
  SpeakerTone,
} from '../../types/deliverable'
import { formatUpdatedAt } from '../../utils/formatDate'
import { DeliverableViewerModal } from './DeliverableViewerModal'

interface DeliverableStudioProps {
  token: string
  projectId: string
  aiReady: boolean
  onUnauthorized: () => void
}

const CATEGORIES: Array<{
  type: DeliverableType
  label: string
  icon: typeof Mic
  description: string
}> = [
  {
    type: 'speaker_notes',
    label: 'Speaker Notes',
    icon: Mic,
    description: 'Slide-by-slide speaking script, transitions, talking points & timing.',
  },
  {
    type: 'handout',
    label: 'Handouts',
    icon: BookOpen,
    description: 'Printable summary, definitions, examples, takeaways & discussion prompts.',
  },
  {
    type: 'report',
    label: 'Reports',
    icon: ClipboardList,
    description: 'Structured executive summary, analysis sections, conclusions & recommendations.',
  },
  {
    type: 'quiz',
    label: 'Quiz Generator',
    icon: HelpCircle,
    description: 'Assessments with MCQs, True/False, short/long answers & answer key.',
  },
]

export function DeliverableStudio({
  token,
  projectId,
  aiReady,
  onUnauthorized,
}: DeliverableStudioProps) {
  const [activeCategory, setActiveCategory] = useState<DeliverableType>('speaker_notes')
  const [items, setItems] = useState<Deliverable[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isGenerating, setIsGenerating] = useState(false)
  const [regeneratingId, setRegeneratingId] = useState<string | null>(null)
  const [deletingId, setDeletingId] = useState<string | null>(null)
  const [confirmDelete, setConfirmDelete] = useState<Deliverable | null>(null)
  const [activeViewer, setActiveViewer] = useState<Deliverable | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  // Category-specific generation settings
  const [tone, setTone] = useState<SpeakerTone>('professional')
  const [handoutFormat, setHandoutFormat] = useState<HandoutFormat>('detailed')
  const [includeDiscussion, setIncludeDiscussion] = useState(true)
  const [reportLength, setReportLength] = useState<ReportLength>('standard')
  const [difficulty, setDifficulty] = useState<QuizDifficulty>('medium')
  const [questionCount, setQuestionCount] = useState(8)
  const [questionTypes, setQuestionTypes] = useState<QuizQuestionType[]>([
    'multiple_choice',
    'true_false',
    'short_answer',
  ])

  const loadDeliverables = useCallback(async () => {
    setIsLoading(true)
    setError(null)
    try {
      const res = await fetchDeliverables(token, projectId)
      setItems(res.items)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized()
        return
      }
      setError(err instanceof Error ? err.message : 'Unable to load deliverables.')
    } finally {
      setIsLoading(false)
    }
  }, [token, projectId, onUnauthorized])

  useEffect(() => {
    void loadDeliverables()
  }, [loadDeliverables])

  async function handleGenerate() {
    if (!aiReady || isGenerating) return
    setIsGenerating(true)
    setError(null)
    setNotice(null)

    try {
      const created = await generateDeliverable(token, projectId, {
        deliverable_type: activeCategory,
        tone,
        handout_format: handoutFormat,
        include_discussion_questions: includeDiscussion,
        report_length: reportLength,
        difficulty,
        question_count: questionCount,
        question_types: questionTypes.length > 0 ? questionTypes : ['multiple_choice'],
      })
      setItems((prev) => [created, ...prev])
      setActiveViewer(created)
      setNotice(`Generated "${created.title}".`)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized()
        return
      }
      setError(err instanceof Error ? err.message : 'Deliverable generation failed.')
    } finally {
      setIsGenerating(false)
    }
  }

  async function handleRegenerate(item: Deliverable) {
    if (!aiReady || regeneratingId) return
    setRegeneratingId(item.id)
    setError(null)
    setNotice(null)

    try {
      const updated = await regenerateDeliverable(token, projectId, item.id)
      setItems((prev) => prev.map((d) => (d.id === updated.id ? updated : d)))
      setNotice(`Regenerated "${updated.title}".`)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized()
        return
      }
      setError(err instanceof Error ? err.message : 'Unable to regenerate deliverable.')
    } finally {
      setRegeneratingId(null)
    }
  }

  async function handleDeleteConfirm(item: Deliverable) {
    setDeletingId(item.id)
    setError(null)
    setNotice(null)
    try {
      await deleteDeliverable(token, projectId, item.id)
      setItems((prev) => prev.filter((d) => d.id !== item.id))
      setConfirmDelete(null)
      setNotice(`Deleted "${item.title}".`)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized()
        return
      }
      setError(err instanceof Error ? err.message : 'Unable to delete deliverable.')
    } finally {
      setDeletingId(null)
    }
  }

  async function handleSaveEdit(
    id: string,
    title: string,
    content: Deliverable['content'],
  ) {
    const updated = await updateDeliverable(token, projectId, id, { title, content })
    setItems((prev) => prev.map((d) => (d.id === updated.id ? updated : d)))
    setActiveViewer(updated)
  }

  async function handleExport(
    item: Deliverable,
    format: 'pdf' | 'docx',
    includeAnswers = true,
  ) {
    const { blob, filename } = await exportDeliverableFile(
      token,
      projectId,
      item.id,
      format,
      item.title,
      includeAnswers,
    )
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    setNotice(`Exported ${filename}.`)
  }

  const categoryItems = items.filter((i) => i.deliverable_type === activeCategory)
  const activeMeta = CATEGORIES.find((c) => c.type === activeCategory)!

  return (
    <section className="rounded-3xl border border-purple-100 bg-white p-6 shadow-xs sm:p-8">
      <div className="border-b border-purple-100 pb-5">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-purple-50 px-3 py-1 text-xs font-semibold text-purple-700 ring-1 ring-purple-200">
          <FileText className="h-3.5 w-3.5" />
          Deliverable Studio
        </span>
        <h3 className="mt-2.5 text-xl font-bold text-slate-900">
          Generate Supporting Materials
        </h3>
        <p className="mt-1 text-xs text-slate-500">
          Transform your saved presentation into speaker notes, handouts, reports, and quizzes
          without modifying your original slides.
        </p>
      </div>

      {/* Category Tabs */}
      <div className="mt-5 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
        {CATEGORIES.map((cat) => {
          const Icon = cat.icon
          const active = cat.type === activeCategory
          const count = items.filter((i) => i.deliverable_type === cat.type).length
          return (
            <button
              key={cat.type}
              type="button"
              onClick={() => setActiveCategory(cat.type)}
              className={`flex items-center justify-between rounded-2xl border p-3.5 text-left transition ${
                active
                  ? 'border-purple-600 bg-[#F5F3FF] text-purple-950 ring-1 ring-purple-300'
                  : 'border-purple-100 bg-[#FAF9FF] text-slate-700 hover:border-purple-200'
              }`}
            >
              <div className="flex items-center gap-2.5">
                <Icon className={`h-4 w-4 ${active ? 'text-purple-700' : 'text-slate-500'}`} />
                <span className="text-xs font-bold">{cat.label}</span>
              </div>
              <span className="rounded-full bg-white px-2 py-0.5 text-[11px] font-semibold text-purple-700 ring-1 ring-purple-100">
                {count}
              </span>
            </button>
          )
        })}
      </div>

      {/* Generation Controls */}
      <div className="mt-5 rounded-2xl border border-purple-100 bg-[#FAF9FF] p-5">
        <p className="text-xs text-slate-600">{activeMeta.description}</p>

        <div className="mt-4 flex flex-wrap items-end gap-4">
          {(activeCategory === 'speaker_notes' || activeCategory === 'report') && (
            <div>
              <label className="block text-xs font-semibold text-slate-700">Tone</label>
              <select
                value={tone}
                onChange={(e) => setTone(e.target.value as SpeakerTone)}
                className="mt-1 rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs"
              >
                <option value="professional">Professional</option>
                <option value="conversational">Conversational</option>
                <option value="academic">Academic</option>
                <option value="persuasive">Persuasive</option>
              </select>
            </div>
          )}

          {activeCategory === 'handout' && (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Format</label>
                <select
                  value={handoutFormat}
                  onChange={(e) => setHandoutFormat(e.target.value as HandoutFormat)}
                  className="mt-1 rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs"
                >
                  <option value="detailed">Detailed</option>
                  <option value="concise">Concise</option>
                </select>
              </div>
              <label className="flex items-center gap-2 pb-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={includeDiscussion}
                  onChange={(e) => setIncludeDiscussion(e.target.checked)}
                  className="h-4 w-4 rounded border-purple-300 text-purple-600"
                />
                Include discussion questions
              </label>
            </>
          )}

          {activeCategory === 'report' && (
            <div>
              <label className="block text-xs font-semibold text-slate-700">Length</label>
              <select
                value={reportLength}
                onChange={(e) => setReportLength(e.target.value as ReportLength)}
                className="mt-1 rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs"
              >
                <option value="short">Short</option>
                <option value="standard">Standard</option>
                <option value="comprehensive">Comprehensive</option>
              </select>
            </div>
          )}

          {activeCategory === 'quiz' && (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-700">Difficulty</label>
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value as QuizDifficulty)}
                  className="mt-1 rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Questions ({questionCount})
                </label>
                <input
                  type="number"
                  min={3}
                  max={20}
                  value={questionCount}
                  onChange={(e) =>
                    setQuestionCount(Math.max(3, Math.min(20, Number(e.target.value) || 5)))
                  }
                  className="mt-1 w-20 rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs"
                />
              </div>
              <div className="flex flex-wrap gap-2 pb-1">
                {(
                  [
                    ['multiple_choice', 'MCQ'],
                    ['true_false', 'True/False'],
                    ['short_answer', 'Short'],
                    ['long_answer', 'Long'],
                  ] as const
                ).map(([qtype, label]) => {
                  const checked = questionTypes.includes(qtype)
                  return (
                    <label
                      key={qtype}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-purple-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() =>
                          setQuestionTypes((prev) =>
                            prev.includes(qtype)
                              ? prev.filter((x) => x !== qtype)
                              : [...prev, qtype],
                          )
                        }
                        className="h-3.5 w-3.5 rounded text-purple-600"
                      />
                      {label}
                    </label>
                  )
                })}
              </div>
            </>
          )}

          <button
            type="button"
            onClick={() => void handleGenerate()}
            disabled={!aiReady || isGenerating}
            className="ml-auto inline-flex items-center gap-2 rounded-xl bg-purple-600 px-5 py-2.5 text-xs font-semibold text-white shadow-xs transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isGenerating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            <span>{isGenerating ? 'Generating...' : `Generate ${activeMeta.label}`}</span>
          </button>
        </div>
      </div>

      {notice && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">
          {notice}
        </div>
      )}
      {error && (
        <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Saved Deliverables List */}
      <div className="mt-6 space-y-3">
        {isLoading ? (
          <div className="flex items-center justify-center py-8 text-xs text-slate-500">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-purple-600" />
            Loading deliverables...
          </div>
        ) : categoryItems.length === 0 ? (
          <p className="rounded-2xl border border-dashed border-purple-200 py-8 text-center text-xs text-slate-500">
            No saved {activeMeta.label.toLowerCase()} yet. Generate one above.
          </p>
        ) : (
          categoryItems.map((item) => (
            <article
              key={item.id}
              className="flex flex-col justify-between gap-3 rounded-2xl border border-purple-100 bg-white p-4 sm:flex-row sm:items-center"
            >
              <div className="min-w-0">
                <h4 className="truncate text-sm font-bold text-slate-900">{item.title}</h4>
                <p className="mt-0.5 text-xs text-slate-500">{formatUpdatedAt(item.updated_at)}</p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setActiveViewer(item)}
                  className="inline-flex items-center gap-1 rounded-xl border border-purple-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50"
                >
                  <Eye className="h-3.5 w-3.5 text-purple-600" />
                  View / Edit
                </button>
                <button
                  type="button"
                  onClick={() => void handleRegenerate(item)}
                  disabled={!aiReady || regeneratingId === item.id}
                  className="inline-flex items-center gap-1 rounded-xl border border-purple-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 text-purple-600 ${
                      regeneratingId === item.id ? 'animate-spin' : ''
                    }`}
                  />
                  Regenerate
                </button>
                <button
                  type="button"
                  onClick={() => void handleExport(item, 'pdf', true)}
                  className="inline-flex items-center gap-1 rounded-xl border border-purple-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50"
                >
                  <Download className="h-3.5 w-3.5 text-purple-600" />
                  PDF
                </button>
                <button
                  type="button"
                  onClick={() => void handleExport(item, 'docx', true)}
                  className="inline-flex items-center gap-1 rounded-xl border border-purple-200 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50"
                >
                  <Download className="h-3.5 w-3.5 text-purple-600" />
                  DOCX
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(item)}
                  disabled={deletingId === item.id}
                  className="inline-flex items-center gap-1 rounded-xl border border-rose-200 px-2.5 py-1.5 text-xs font-semibold text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </article>
          ))
        )}
      </div>

      {/* Delete Confirmation */}
      {confirmDelete && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <div className="w-full max-w-sm rounded-2xl border border-purple-100 bg-white p-6 shadow-xl">
            <h4 className="text-base font-bold text-slate-900">Delete deliverable?</h4>
            <p className="mt-2 text-xs text-slate-600">
              Permanently delete &ldquo;{confirmDelete.title}&rdquo;? Your presentation slides will
              not be affected.
            </p>
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setConfirmDelete(null)}
                className="rounded-xl border border-purple-200 px-3.5 py-2 text-xs font-semibold text-slate-700"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void handleDeleteConfirm(confirmDelete)}
                disabled={Boolean(deletingId)}
                className="rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
              >
                {deletingId ? 'Deleting...' : 'Delete'}
              </button>
            </div>
          </div>
        </div>
      )}

      <DeliverableViewerModal
        deliverable={activeViewer}
        onClose={() => setActiveViewer(null)}
        onSave={handleSaveEdit}
        onExport={handleExport}
      />
    </section>
  )
}
