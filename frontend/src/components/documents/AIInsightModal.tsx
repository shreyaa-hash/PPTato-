import { BrainCircuit, Sparkles, X } from 'lucide-react'
import { useEffect } from 'react'
import type { AIAnalysisResponse, AISummaryResponse } from '../../types/document'

interface AIInsightModalProps {
  summaryResult: AISummaryResponse | null
  analysisResult: AIAnalysisResponse | null
  onClose: () => void
}

export function AIInsightModal({
  summaryResult,
  analysisResult,
  onClose,
}: AIInsightModalProps) {
  const isOpen = Boolean(summaryResult || analysisResult)

  useEffect(() => {
    if (!isOpen) return
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [isOpen, onClose])

  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ai-insight-title"
    >
      <div className="flex max-h-[85vh] w-full max-w-2xl flex-col rounded-2xl border border-purple-100 bg-white shadow-xl">
        <div className="flex items-center justify-between border-b border-purple-100 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-purple-100 text-purple-700">
              {summaryResult ? (
                <Sparkles className="h-4 w-4" />
              ) : (
                <BrainCircuit className="h-4 w-4" />
              )}
            </div>
            <div>
              <h2 id="ai-insight-title" className="text-base font-bold text-slate-900">
                {summaryResult ? 'AI Document Summary' : 'AI Content Analysis'}
              </h2>
              <p className="text-xs text-slate-500">
                Provider: {summaryResult?.provider || analysisResult?.provider} · Model:{' '}
                {summaryResult?.model || analysisResult?.model}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close AI insight"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-purple-50 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-6">
          {summaryResult && (
            <>
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  {summaryResult.summary.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  {summaryResult.summary.executive_summary}
                </p>
              </div>

              {summaryResult.summary.key_topics.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-purple-700">
                    Key Topics
                  </h4>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {summaryResult.summary.key_topics.map((topic) => (
                      <span
                        key={topic}
                        className="rounded-full bg-[#F5F3FF] px-3 py-1 text-xs font-medium text-purple-800 ring-1 ring-purple-200"
                      >
                        {topic}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {summaryResult.summary.key_points.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-purple-700">
                    Key Points
                  </h4>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                    {summaryResult.summary.key_points.map((point) => (
                      <li key={point}>{point}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}

          {analysisResult && (
            <>
              <div className="grid gap-3 rounded-2xl border border-purple-100 bg-[#FAF9FF] p-4 sm:grid-cols-2">
                <div>
                  <p className="text-[11px] font-semibold uppercase text-slate-500">Subject</p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {analysisResult.analysis.subject}
                  </p>
                </div>
                <div>
                  <p className="text-[11px] font-semibold uppercase text-slate-500">
                    Target Audience
                  </p>
                  <p className="mt-1 text-sm font-semibold text-slate-900">
                    {analysisResult.analysis.audience}
                  </p>
                </div>
              </div>

              {analysisResult.analysis.sections.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-purple-700">
                    Document Sections
                  </h4>
                  <div className="mt-2 space-y-2.5">
                    {analysisResult.analysis.sections.map((section) => (
                      <div
                        key={section.heading}
                        className="rounded-xl border border-purple-100 bg-white p-3.5"
                      >
                        <p className="text-sm font-semibold text-slate-900">{section.heading}</p>
                        <p className="mt-1 text-xs leading-relaxed text-slate-600">
                          {section.summary}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {analysisResult.analysis.key_facts.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-purple-700">
                    Key Facts
                  </h4>
                  <ul className="mt-2 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                    {analysisResult.analysis.key_facts.map((fact) => (
                      <li key={fact}>{fact}</li>
                    ))}
                  </ul>
                </div>
              )}

              {analysisResult.analysis.key_concepts.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-purple-700">
                    Key Concepts
                  </h4>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {analysisResult.analysis.key_concepts.map((concept) => (
                      <span
                        key={concept}
                        className="rounded-full bg-[#F5F3FF] px-3 py-1 text-xs font-medium text-purple-800 ring-1 ring-purple-200"
                      >
                        {concept}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
