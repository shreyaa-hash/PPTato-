import { Copy, GripVertical, Plus, Trash2 } from 'lucide-react'
import { useState } from 'react'
import type { PresentationSlide, PresentationTheme } from '../../types/presentation'

interface SlideThumbnailsSidebarProps {
  slides: PresentationSlide[]
  activeSlideId: string
  theme: PresentationTheme
  onSelectSlide: (slideId: string) => void
  onDuplicateSlide: (slideId: string) => void
  onRequestDeleteSlide: (slide: PresentationSlide) => void
  onReorderSlides: (fromIndex: number, toIndex: number) => void
  onAddSlide: () => void
}

export function SlideThumbnailsSidebar({
  slides,
  activeSlideId,
  theme,
  onSelectSlide,
  onDuplicateSlide,
  onRequestDeleteSlide,
  onReorderSlides,
  onAddSlide,
}: SlideThumbnailsSidebarProps) {
  const [dragIndex, setDragIndex] = useState<number | null>(null)
  const [dropIndex, setDropIndex] = useState<number | null>(null)

  return (
    <aside className="pptato-scrollbar flex w-full flex-col border-b border-app-border bg-white lg:w-64 lg:shrink-0 lg:border-b-0 lg:border-r">
      <div className="flex items-center justify-between border-b border-purple-50 px-4 py-3">
        <span className="text-xs font-bold uppercase tracking-wider text-slate-500">
          Slides ({slides.length})
        </span>
        <button
          type="button"
          onClick={onAddSlide}
          title="Add new slide"
          className="inline-flex items-center gap-1 rounded-lg bg-purple-50 px-2 py-1 text-xs font-semibold text-purple-700 hover:bg-purple-100"
        >
          <Plus className="h-3.5 w-3.5" />
          Add
        </button>
      </div>

      <div className="flex gap-3 overflow-x-auto p-3 lg:max-h-[calc(100vh-140px)] lg:flex-col lg:overflow-y-auto">
        {slides.map((slide, index) => {
          const isActive = slide.id === activeSlideId
          const bg = slide.background_color || theme.background_color
          const isDropTarget = dropIndex === index && dragIndex !== null && dragIndex !== index

          return (
            <div
              key={slide.id}
              draggable
              onDragStart={(e) => {
                setDragIndex(index)
                e.dataTransfer.effectAllowed = 'move'
              }}
              onDragOver={(e) => {
                e.preventDefault()
                setDropIndex(index)
              }}
              onDragLeave={() => {
                if (dropIndex === index) setDropIndex(null)
              }}
              onDrop={(e) => {
                e.preventDefault()
                if (dragIndex !== null && dragIndex !== index) {
                  onReorderSlides(dragIndex, index)
                }
                setDragIndex(null)
                setDropIndex(null)
              }}
              onDragEnd={() => {
                setDragIndex(null)
                setDropIndex(null)
              }}
              className={`group relative w-44 shrink-0 rounded-xl border p-2 transition lg:w-full ${
                isActive
                  ? 'border-purple-600 bg-purple-50/70 ring-1 ring-purple-300'
                  : 'border-purple-100 bg-[#FAF9FF] hover:border-purple-200'
              } ${isDropTarget ? 'ring-2 ring-purple-500' : ''}`}
            >
              <div className="mb-1.5 flex items-center justify-between">
                <div className="flex items-center gap-1 text-[11px] font-bold text-slate-600">
                  <GripVertical className="h-3.5 w-3.5 cursor-grab text-slate-400" />
                  <span>{index + 1}</span>
                </div>

                <div className="flex items-center gap-0.5 opacity-90 lg:opacity-0 lg:transition lg:group-hover:opacity-100">
                  <button
                    type="button"
                    onClick={() => onDuplicateSlide(slide.id)}
                    title="Duplicate slide"
                    aria-label={`Duplicate slide ${index + 1}`}
                    className="rounded p-1 text-slate-500 hover:bg-white hover:text-purple-700"
                  >
                    <Copy className="h-3 w-3" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onRequestDeleteSlide(slide)}
                    disabled={slides.length <= 1}
                    title={slides.length <= 1 ? 'At least 1 slide is required' : 'Delete slide'}
                    aria-label={`Delete slide ${index + 1}`}
                    className="rounded p-1 text-slate-500 hover:bg-white hover:text-rose-600 disabled:cursor-not-allowed disabled:opacity-30"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              </div>

              <button
                type="button"
                onClick={() => onSelectSlide(slide.id)}
                className="flex aspect-[16/9] w-full flex-col justify-between overflow-hidden rounded-lg border border-slate-200/70 p-2.5 text-left"
                style={{
                  backgroundColor: bg,
                  color: theme.text_color,
                  fontFamily: theme.font_family,
                }}
              >
                <span
                  className="inline-block w-fit rounded px-1.5 py-0.5 text-[9px] font-semibold uppercase"
                  style={{
                    backgroundColor: `${theme.accent_color}22`,
                    color: theme.accent_color,
                  }}
                >
                  {slide.slide_type}
                </span>
                <p className="line-clamp-2 text-[11px] font-bold leading-tight">{slide.title}</p>
              </button>
            </div>
          )
        })}
      </div>
    </aside>
  )
}
