import {
  ChevronLeft,
  ChevronRight,
  FileText,
  Loader2,
  RefreshCw,
  SlidersHorizontal,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import type { Presentation, PresentationSlide, SlideType } from '../../types/presentation'
import { PotatoMascot } from '../PotatoMascot'

interface PresentationPreviewProps {
  presentation: Presentation
  aiReady: boolean
  isRegenerating: boolean
  onRegenerate: () => void
  onOpenSettings: () => void
}

const SLIDE_TYPE_BADGE: Record<SlideType, string> = {
  title: 'bg-purple-600 text-white',
  introduction: 'bg-purple-100 text-purple-800',
  content: 'bg-slate-100 text-slate-700',
  comparison: 'bg-indigo-100 text-indigo-800',
  process: 'bg-violet-100 text-violet-800',
  summary: 'bg-emerald-100 text-emerald-800',
  conclusion: 'bg-purple-900 text-white',
}

function SlideStage({ slide, deckTitle }: { slide: PresentationSlide; deckTitle: string }) {
  if (slide.slide_type === 'title') {
    return (
      <div className="flex h-full flex-col items-center justify-center rounded-2xl border border-purple-200 bg-gradient-to-br from-[#F5F3FF] via-white to-purple-50 p-8 text-center sm:p-12">
        <PotatoMascot className="h-14 w-14" mood="presenting" />
        <span className="mt-4 rounded-full bg-purple-100 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-purple-700">
          Title Slide
        </span>
        <h3 className="mt-4 max-w-2xl text-2xl font-bold tracking-tight text-slate-900 sm:text-4xl">
          {slide.title}
        </h3>
        {slide.subtitle && (
          <p className="mt-3 max-w-xl text-sm text-slate-600 sm:text-base">{slide.subtitle}</p>
        )}
        {slide.content && (
          <p className="mt-4 max-w-lg text-xs leading-relaxed text-slate-500">{slide.content}</p>
        )}
      </div>
    )
  }

  if (slide.slide_type === 'conclusion') {
    return (
      <div className="flex h-full flex-col justify-between rounded-2xl border border-purple-300 bg-[#2E1065] p-8 text-white sm:p-10">
        <div>
          <span className="inline-block rounded-full bg-purple-500/30 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-purple-200">
            Conclusion
          </span>
          <h3 className="mt-4 text-2xl font-bold tracking-tight sm:text-3xl">{slide.title}</h3>
          {slide.subtitle && <p className="mt-2 text-sm text-purple-200">{slide.subtitle}</p>}
        </div>

        <div className="mt-6 space-y-3">
          {slide.content && (
            <p className="text-sm leading-relaxed text-purple-100">{slide.content}</p>
          )}
          {slide.key_points.length > 0 && (
            <ul className="grid gap-2 sm:grid-cols-2">
              {slide.key_points.map((point) => (
                <li
                  key={point}
                  className="rounded-xl bg-white/10 px-3.5 py-2.5 text-xs font-medium text-white"
                >
                  {point}
                </li>
              ))}
            </ul>
          )}
        </div>

        <p className="mt-6 text-[11px] text-purple-300">{deckTitle}</p>
      </div>
    )
  }

  if (slide.slide_type === 'process') {
    return (
      <div className="flex h-full flex-col justify-between rounded-2xl border border-purple-100 bg-white p-7 sm:p-10">
        <div>
          <span className="inline-block rounded-full bg-violet-100 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-violet-800">
            Process
          </span>
          <h3 className="mt-3 text-xl font-bold text-slate-900 sm:text-2xl">{slide.title}</h3>
          {slide.subtitle && <p className="mt-1 text-sm text-slate-500">{slide.subtitle}</p>}
          {slide.content && (
            <p className="mt-3 text-sm leading-relaxed text-slate-600">{slide.content}</p>
          )}
        </div>

        {slide.key_points.length > 0 && (
          <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {slide.key_points.map((step, index) => (
              <div
                key={step}
                className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-3.5"
              >
                <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-purple-600 text-xs font-bold text-white">
                  {index + 1}
                </span>
                <p className="mt-2 text-xs font-medium leading-relaxed text-slate-800">{step}</p>
              </div>
            ))}
          </div>
        )}
      </div>
    )
  }

  if (slide.slide_type === 'comparison' || slide.slide_type === 'summary') {
    return (
      <div className="flex h-full flex-col justify-between rounded-2xl border border-purple-100 bg-white p-7 sm:p-10">
        <div>
          <span
            className={`inline-block rounded-full px-3 py-1 text-[11px] font-semibold uppercase tracking-wider ${SLIDE_TYPE_BADGE[slide.slide_type]}`}
          >
            {slide.slide_type}
          </span>
          <h3 className="mt-3 text-xl font-bold text-slate-900 sm:text-2xl">{slide.title}</h3>
          {slide.subtitle && <p className="mt-1 text-sm text-slate-500">{slide.subtitle}</p>}
          {slide.content && (
            <p className="mt-3 text-sm leading-relaxed text-slate-600">{slide.content}</p>
          )}
        </div>

        {slide.key_points.length > 0 && (
          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            {slide.key_points.map((point) => (
              <div
                key={point}
                className="rounded-xl border border-purple-100 bg-[#F5F3FF]/70 p-3.5 text-xs font-medium leading-relaxed text-slate-800"
              >
                {point}
              </div>
            ))}
          </div>
        )}
      </div>
    )
  }

  // Default: introduction / content
  return (
    <div className="flex h-full flex-col justify-between rounded-2xl border border-purple-100 bg-white p-7 sm:p-10">
      <div>
        <span
          className={`inline-block rounded-full px-3 py-1 text-[11px] font-semibold uppercase tracking-wider ${SLIDE_TYPE_BADGE[slide.slide_type]}`}
        >
          {slide.slide_type}
        </span>
        <h3 className="mt-3 text-xl font-bold text-slate-900 sm:text-2xl">{slide.title}</h3>
        {slide.subtitle && <p className="mt-1 text-sm text-slate-500">{slide.subtitle}</p>}

        {slide.content && (
          <p className="mt-4 text-sm leading-relaxed text-slate-600">{slide.content}</p>
        )}

        {slide.key_points.length > 0 && (
          <ul className="mt-5 space-y-2.5">
            {slide.key_points.map((point) => (
              <li key={point} className="flex items-start gap-2.5 text-sm text-slate-800">
                <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-purple-600" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="mt-6 flex items-center justify-between border-t border-purple-50 pt-3 text-[11px] text-slate-400">
        <span>{deckTitle}</span>
        <span>Slide {slide.slide_number}</span>
      </div>
    </div>
  )
}

export function PresentationPreview({
  presentation,
  aiReady,
  isRegenerating,
  onRegenerate,
  onOpenSettings,
}: PresentationPreviewProps) {
  const [activeIndex, setActiveIndex] = useState(0)
  const slides = presentation.slides

  useEffect(() => {
    setActiveIndex(0)
  }, [presentation.updated_at])

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLTextAreaElement) {
        return
      }
      if (event.key === 'ArrowLeft') {
        setActiveIndex((prev) => Math.max(0, prev - 1))
      } else if (event.key === 'ArrowRight') {
        setActiveIndex((prev) => Math.min(slides.length - 1, prev + 1))
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [slides.length])

  const activeSlide = slides[activeIndex] || slides[0]
  if (!activeSlide) return null

  return (
    <section className="rounded-3xl border border-purple-100 bg-white p-5 shadow-xs sm:p-7">
      {/* Preview Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-purple-100 pb-5">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-purple-50 px-2.5 py-0.5 text-[11px] font-semibold text-purple-700 ring-1 ring-purple-200">
              {presentation.tone}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
              {presentation.audience}
            </span>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-700">
              {presentation.language}
            </span>
          </div>
          <h3 className="mt-2.5 text-xl font-bold text-slate-900">{presentation.title}</h3>
          {presentation.description && (
            <p className="mt-1 text-xs text-slate-500">{presentation.description}</p>
          )}
          {presentation.source_documents.length > 0 && (
            <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
              <span className="text-[11px] font-medium text-slate-400">Sources:</span>
              {presentation.source_documents.map((src) => (
                <span
                  key={src.id}
                  className="inline-flex items-center gap-1 rounded-md bg-[#FAF9FF] px-2 py-0.5 text-[11px] font-medium text-purple-800 ring-1 ring-purple-100"
                >
                  <FileText className="h-3 w-3 text-purple-600" />
                  {src.original_filename}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onOpenSettings}
            disabled={isRegenerating}
            className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-purple-50 disabled:opacity-50"
          >
            <SlidersHorizontal className="h-3.5 w-3.5 text-purple-600" />
            <span>Change Settings</span>
          </button>

          <button
            type="button"
            onClick={onRegenerate}
            disabled={!aiReady || isRegenerating}
            className="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isRegenerating ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <RefreshCw className="h-3.5 w-3.5" />
            )}
            <span>{isRegenerating ? 'Regenerating...' : 'Regenerate'}</span>
          </button>
        </div>
      </div>

      {/* Overview Rail + Active Slide Stage */}
      <div className="mt-6 grid gap-6 lg:grid-cols-12">
        <aside className="max-h-[420px] space-y-2 overflow-y-auto pr-1 lg:col-span-4">
          {slides.map((slide, idx) => {
            const isActive = idx === activeIndex
            return (
              <button
                key={slide.id}
                type="button"
                onClick={() => setActiveIndex(idx)}
                className={`w-full rounded-xl border p-3 text-left transition ${
                  isActive
                    ? 'border-purple-500 bg-[#F5F3FF] shadow-xs'
                    : 'border-purple-100 bg-white hover:border-purple-200 hover:bg-[#FAF9FF]'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[11px] font-bold text-purple-700">
                    Slide {slide.slide_number}
                  </span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold capitalize ${SLIDE_TYPE_BADGE[slide.slide_type]}`}
                  >
                    {slide.slide_type}
                  </span>
                </div>
                <p className="mt-1 line-clamp-1 text-xs font-semibold text-slate-900">
                  {slide.title}
                </p>
              </button>
            )
          })}
        </aside>

        <div className="flex flex-col justify-between lg:col-span-8">
          <div className="min-h-[340px]">
            <SlideStage slide={activeSlide} deckTitle={presentation.title} />
          </div>

          <div className="mt-4 flex items-center justify-between rounded-xl border border-purple-100 bg-[#FAF9FF] px-4 py-2.5">
            <button
              type="button"
              onClick={() => setActiveIndex((prev) => Math.max(0, prev - 1))}
              disabled={activeIndex === 0}
              className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
              <span>Previous</span>
            </button>

            <span className="text-xs font-semibold text-slate-700">
              Slide {activeIndex + 1} of {slides.length}
            </span>

            <button
              type="button"
              onClick={() => setActiveIndex((prev) => Math.min(slides.length - 1, prev + 1))}
              disabled={activeIndex === slides.length - 1}
              className="inline-flex items-center gap-1 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              <span>Next</span>
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </section>
  )
}
