import { Download, Eye, EyeOff, Loader2, Save, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type {
  Deliverable,
  HandoutContent,
  QuizContent,
  ReportContent,
  SpeakerNotesContent,
} from '../../types/deliverable'

interface DeliverableViewerModalProps {
  deliverable: Deliverable | null
  onClose: () => void
  onSave: (id: string, title: string, content: Deliverable['content']) => Promise<void>
  onExport: (deliverable: Deliverable, format: 'pdf' | 'docx', includeAnswers: boolean) => Promise<void>
}

export function DeliverableViewerModal({
  deliverable,
  onClose,
  onSave,
  onExport,
}: DeliverableViewerModalProps) {
  const [title, setTitle] = useState('')
  const [draft, setDraft] = useState<Deliverable['content'] | null>(null)
  const [hideAnswers, setHideAnswers] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [exportingKey, setExportingKey] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [savedNotice, setSavedNotice] = useState(false)

  useEffect(() => {
    if (deliverable) {
      setTitle(deliverable.title)
      setDraft(JSON.parse(JSON.stringify(deliverable.content)) as Deliverable['content'])
      setHideAnswers(false)
      setError(null)
      setSavedNotice(false)
    }
  }, [deliverable])

  if (!deliverable || !draft) return null

  async function handleSave() {
    if (!deliverable || !draft) return
    setIsSaving(true)
    setError(null)
    setSavedNotice(false)
    try {
      await onSave(deliverable.id, title.trim() || deliverable.title, draft)
      setSavedNotice(true)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to save changes.')
    } finally {
      setIsSaving(false)
    }
  }

  async function triggerExport(format: 'pdf' | 'docx', includeAnswers: boolean) {
    if (!deliverable) return
    const key = `${format}_${includeAnswers}`
    setExportingKey(key)
    setError(null)
    try {
      await onExport(deliverable, format, includeAnswers)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Export failed.')
    } finally {
      setExportingKey(null)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
    >
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col rounded-2xl border border-purple-100 bg-white shadow-xl">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-purple-100 px-6 py-4">
          <div className="min-w-0 flex-1">
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full rounded-lg border border-transparent px-2 py-1 text-base font-bold text-slate-900 hover:border-purple-200 focus:border-purple-400 focus:outline-none"
            />
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {deliverable.deliverable_type === 'quiz' && (
              <button
                type="button"
                onClick={() => setHideAnswers((prev) => !prev)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-[#FAF9FF] px-3 py-1.5 text-xs font-semibold text-purple-800 hover:bg-purple-50"
              >
                {hideAnswers ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
                <span>{hideAnswers ? 'Show Answers' : 'Student View (Hide Answers)'}</span>
              </button>
            )}

            <button
              type="button"
              onClick={() => void triggerExport('pdf', !hideAnswers)}
              disabled={Boolean(exportingKey)}
              className="inline-flex items-center gap-1 rounded-xl border border-purple-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
            >
              {exportingKey?.startsWith('pdf') ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Download className="h-3.5 w-3.5 text-purple-600" />
              )}
              <span>PDF</span>
            </button>

            <button
              type="button"
              onClick={() => void triggerExport('docx', !hideAnswers)}
              disabled={Boolean(exportingKey)}
              className="inline-flex items-center gap-1 rounded-xl border border-purple-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
            >
              {exportingKey?.startsWith('docx') ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Download className="h-3.5 w-3.5 text-purple-600" />
              )}
              <span>DOCX</span>
            </button>

            <button
              type="button"
              onClick={() => void handleSave()}
              disabled={isSaving}
              className="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-purple-700 disabled:opacity-60"
            >
              {isSaving ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
              <span>{isSaving ? 'Saving...' : 'Save Edits'}</span>
            </button>

            <button
              type="button"
              onClick={onClose}
              aria-label="Close"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-purple-50 hover:text-slate-700"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-6">
          {savedNotice && (
            <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs font-medium text-emerald-800">
              Deliverable edits saved.
            </div>
          )}
          {error && (
            <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs font-medium text-rose-700">
              {error}
            </div>
          )}

          {deliverable.deliverable_type === 'speaker_notes' && (() => {
            const notes = draft as SpeakerNotesContent
            return (
              <div className="space-y-4">
                <div className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-4">
                  <label className="block text-xs font-bold text-purple-800">Opening Statement</label>
                  <textarea
                    rows={2}
                    value={notes.opening_statement}
                    onChange={(e) => setDraft({ ...notes, opening_statement: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white p-2.5 text-xs text-slate-800"
                  />
                </div>

                {notes.slides.map((s, idx) => (
                  <div key={s.slide_number} className="rounded-xl border border-purple-100 bg-white p-4">
                    <div className="flex items-center justify-between">
                      <h4 className="text-xs font-bold text-slate-900">
                        Slide {s.slide_number}: {s.slide_title}
                      </h4>
                      <span className="text-[11px] text-purple-700">~{s.estimated_minutes} min</span>
                    </div>
                    <textarea
                      rows={3}
                      value={s.speaking_script}
                      onChange={(e) => {
                        const nextSlides = notes.slides.map((item, i) =>
                          i === idx ? { ...item, speaking_script: e.target.value } : item,
                        )
                        setDraft({ ...notes, slides: nextSlides })
                      }}
                      className="mt-2 w-full rounded-xl border border-purple-200 p-2.5 text-xs text-slate-800"
                    />
                    {s.transition_to_next && (
                      <p className="mt-1.5 text-[11px] italic text-slate-500">
                        Transition: {s.transition_to_next}
                      </p>
                    )}
                  </div>
                ))}

                <div className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-4">
                  <label className="block text-xs font-bold text-purple-800">Closing Statement</label>
                  <textarea
                    rows={2}
                    value={notes.closing_statement}
                    onChange={(e) => setDraft({ ...notes, closing_statement: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white p-2.5 text-xs text-slate-800"
                  />
                </div>
              </div>
            )
          })()}

          {deliverable.deliverable_type === 'handout' && (() => {
            const handout = draft as HandoutContent
            return (
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-purple-800">Summary</label>
                  <textarea
                    rows={3}
                    value={handout.summary}
                    onChange={(e) => setDraft({ ...handout, summary: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-purple-200 p-2.5 text-xs text-slate-800"
                  />
                </div>

                {handout.slide_explanations.map((sec, idx) => (
                  <div key={sec.slide_number} className="rounded-xl border border-purple-100 p-4">
                    <p className="text-xs font-bold text-slate-900">
                      Slide {sec.slide_number}: {sec.heading}
                    </p>
                    <textarea
                      rows={2}
                      value={sec.explanation}
                      onChange={(e) => {
                        const next = handout.slide_explanations.map((item, i) =>
                          i === idx ? { ...item, explanation: e.target.value } : item,
                        )
                        setDraft({ ...handout, slide_explanations: next })
                      }}
                      className="mt-2 w-full rounded-xl border border-purple-200 p-2 text-xs text-slate-800"
                    />
                  </div>
                ))}

                {handout.key_definitions.length > 0 && (
                  <div className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-4">
                    <h4 className="text-xs font-bold text-purple-800">Key Definitions</h4>
                    <ul className="mt-2 space-y-1 text-xs text-slate-700">
                      {handout.key_definitions.map((d, i) => (
                        <li key={i}>
                          <strong>{d.term}:</strong> {d.definition}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {handout.learning_takeaways.length > 0 && (
                  <div className="rounded-xl border border-purple-100 p-4">
                    <h4 className="text-xs font-bold text-purple-800">Learning Takeaways</h4>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-700">
                      {handout.learning_takeaways.map((tk, i) => (
                        <li key={i}>{tk}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {handout.discussion_questions.length > 0 && (
                  <div className="rounded-xl border border-purple-100 p-4">
                    <h4 className="text-xs font-bold text-purple-800">Discussion Questions</h4>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-700">
                      {handout.discussion_questions.map((dq, i) => (
                        <li key={i}>{dq}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )
          })()}

          {deliverable.deliverable_type === 'report' && (() => {
            const report = draft as ReportContent
            return (
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-purple-800">Executive Summary</label>
                  <textarea
                    rows={3}
                    value={report.executive_summary}
                    onChange={(e) => setDraft({ ...report, executive_summary: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-purple-200 p-2.5 text-xs text-slate-800"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-purple-800">Introduction</label>
                  <textarea
                    rows={3}
                    value={report.introduction}
                    onChange={(e) => setDraft({ ...report, introduction: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-purple-200 p-2.5 text-xs text-slate-800"
                  />
                </div>

                {report.sections.map((sec, idx) => (
                  <div key={idx} className="rounded-xl border border-purple-100 p-4">
                    <p className="text-xs font-bold text-slate-900">{sec.heading}</p>
                    <textarea
                      rows={3}
                      value={sec.content}
                      onChange={(e) => {
                        const next = report.sections.map((item, i) =>
                          i === idx ? { ...item, content: e.target.value } : item,
                        )
                        setDraft({ ...report, sections: next })
                      }}
                      className="mt-2 w-full rounded-xl border border-purple-200 p-2 text-xs text-slate-800"
                    />
                  </div>
                ))}

                <div>
                  <label className="block text-xs font-bold text-purple-800">Conclusions</label>
                  <textarea
                    rows={3}
                    value={report.conclusions}
                    onChange={(e) => setDraft({ ...report, conclusions: e.target.value })}
                    className="mt-1.5 w-full rounded-xl border border-purple-200 p-2.5 text-xs text-slate-800"
                  />
                </div>

                {report.references.length > 0 && (
                  <div className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-4">
                    <h4 className="text-xs font-bold text-purple-800">Verified Sources</h4>
                    <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-slate-700">
                      {report.references.map((ref, i) => (
                        <li key={i}>{ref}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )
          })()}

          {deliverable.deliverable_type === 'quiz' && (() => {
            const quiz = draft as QuizContent
            return (
              <div className="space-y-4">
                <p className="rounded-xl border border-purple-100 bg-[#FAF9FF] px-4 py-2.5 text-xs text-slate-700">
                  <strong>Difficulty:</strong> {quiz.difficulty} · {quiz.instructions}
                </p>

                {quiz.questions.map((q, idx) => (
                  <div key={q.question_number} className="rounded-xl border border-purple-100 p-4">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold text-purple-700">
                        Question {q.question_number} ({q.question_type.replace('_', ' ')})
                      </span>
                    </div>
                    <textarea
                      rows={2}
                      value={q.question}
                      onChange={(e) => {
                        const next = quiz.questions.map((item, i) =>
                          i === idx ? { ...item, question: e.target.value } : item,
                        )
                        setDraft({ ...quiz, questions: next })
                      }}
                      className="mt-2 w-full rounded-xl border border-purple-200 p-2 text-xs font-medium text-slate-900"
                    />

                    {q.options.length > 0 && (
                      <ul className="mt-2 space-y-1 pl-2 text-xs text-slate-700">
                        {q.options.map((opt, optIdx) => (
                          <li key={optIdx}>
                            {String.fromCharCode(65 + optIdx)}. {opt}
                          </li>
                        ))}
                      </ul>
                    )}

                    {!hideAnswers && (
                      <div className="mt-3 grid gap-2 rounded-xl bg-[#FAF9FF] p-3 text-xs sm:grid-cols-2">
                        <div>
                          <label className="block text-[11px] font-bold text-emerald-700">
                            Correct Answer
                          </label>
                          <input
                            type="text"
                            value={q.correct_answer}
                            onChange={(e) => {
                              const next = quiz.questions.map((item, i) =>
                                i === idx ? { ...item, correct_answer: e.target.value } : item,
                              )
                              setDraft({ ...quiz, questions: next })
                            }}
                            className="mt-1 w-full rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-xs"
                          />
                        </div>
                        <div>
                          <label className="block text-[11px] font-bold text-slate-600">
                            Explanation
                          </label>
                          <input
                            type="text"
                            value={q.explanation}
                            onChange={(e) => {
                              const next = quiz.questions.map((item, i) =>
                                i === idx ? { ...item, explanation: e.target.value } : item,
                              )
                              setDraft({ ...quiz, questions: next })
                            }}
                            className="mt-1 w-full rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-xs"
                          />
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )
          })()}
        </div>
      </div>
    </div>
  )
}
