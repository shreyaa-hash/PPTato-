import { Plus, Trash2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type {
  PresentationSlide,
  PresentationTheme,
  SlideElement,
} from '../../types/presentation'
import { ChartElementView } from './ChartElementView'

interface SlideCanvasProps {
  slide: PresentationSlide
  theme: PresentationTheme
  selectedElementId: string | null
  onSelectElement: (elementId: string | null) => void
  onUpdateSlide: (patch: Partial<PresentationSlide>) => void
  onUpdateElement: (elementId: string, patch: Partial<SlideElement>) => void
  onDeleteElement: (elementId: string) => void
}

interface DragState {
  elementId: string
  mode: 'move' | 'resize'
  startX: number
  startY: number
  origX: number
  origY: number
  origW: number
  origH: number
  curX: number
  curY: number
  curW: number
  curH: number
}

export function SlideCanvas({
  slide,
  theme,
  selectedElementId,
  onSelectElement,
  onUpdateSlide,
  onUpdateElement,
  onDeleteElement,
}: SlideCanvasProps) {
  const canvasRef = useRef<HTMLDivElement | null>(null)
  const [dragState, setDragState] = useState<DragState | null>(null)

  const elements = slide.elements ?? []
  const bg = slide.background_color || theme.background_color
  const pad = slide.padding ?? 32

  useEffect(() => {
    if (!dragState) return

    function handleMove(event: PointerEvent) {
      if (!canvasRef.current || !dragState) return
      const rect = canvasRef.current.getBoundingClientRect()
      if (!rect.width || !rect.height) return

      const dxPct = ((event.clientX - dragState.startX) / rect.width) * 100
      const dyPct = ((event.clientY - dragState.startY) / rect.height) * 100

      if (dragState.mode === 'move') {
        const nextX = Math.max(0, Math.min(95 - dragState.origW * 0.25, dragState.origX + dxPct))
        const nextY = Math.max(0, Math.min(95 - dragState.origH * 0.25, dragState.origY + dyPct))
        setDragState((prev) => (prev ? { ...prev, curX: nextX, curY: nextY } : null))
      } else {
        const nextW = Math.max(8, Math.min(100 - dragState.origX, dragState.origW + dxPct))
        const nextH = Math.max(8, Math.min(100 - dragState.origY, dragState.origH + dyPct))
        setDragState((prev) => (prev ? { ...prev, curW: nextW, curH: nextH } : null))
      }
    }

    function handleUp() {
      if (!dragState) return
      const { elementId, curX, curY, curW, curH, origX, origY, origW, origH } = dragState
      setDragState(null)
      if (
        Math.abs(curX - origX) > 0.2 ||
        Math.abs(curY - origY) > 0.2 ||
        Math.abs(curW - origW) > 0.2 ||
        Math.abs(curH - origH) > 0.2
      ) {
        onUpdateElement(elementId, {
          x: Number(curX.toFixed(1)),
          y: Number(curY.toFixed(1)),
          width: Number(curW.toFixed(1)),
          height: Number(curH.toFixed(1)),
        })
      }
    }

    window.addEventListener('pointermove', handleMove)
    window.addEventListener('pointerup', handleUp)
    return () => {
      window.removeEventListener('pointermove', handleMove)
      window.removeEventListener('pointerup', handleUp)
    }
  }, [dragState, onUpdateElement])

  function updateBullet(index: number, value: string) {
    const next = [...slide.key_points]
    next[index] = value
    onUpdateSlide({ key_points: next })
  }

  function removeBullet(index: number) {
    onUpdateSlide({ key_points: slide.key_points.filter((_, i) => i !== index) })
  }

  function addBullet() {
    onUpdateSlide({ key_points: [...slide.key_points, 'New key point'] })
  }

  const isCenteredHero = slide.layout === 'title-hero'

  return (
    <div className="mx-auto w-full max-w-4xl">
      <div
        ref={canvasRef}
        onClick={() => onSelectElement(null)}
        className="relative aspect-[16/9] w-full overflow-hidden rounded-2xl border border-purple-200/80 shadow-md transition-colors"
        style={{
          backgroundColor: bg,
          color: theme.text_color,
          fontFamily: theme.font_family,
          padding: `${pad}px`,
        }}
      >
        {/* Base Slide Content Layer */}
        <div
          className={`flex h-full flex-col ${
            isCenteredHero ? 'items-center justify-center text-center' : 'justify-between'
          }`}
        >
          <div className={isCenteredHero ? 'w-full max-w-2xl' : 'w-full'}>
            <div className={`flex items-center gap-2 ${isCenteredHero ? 'justify-center' : ''}`}>
              <span
                className="rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider"
                style={{
                  backgroundColor: `${theme.accent_color}22`,
                  color: theme.accent_color,
                }}
              >
                {slide.slide_type}
              </span>
            </div>

            <input
              type="text"
              value={slide.title}
              onClick={(e) => e.stopPropagation()}
              onChange={(e) => onUpdateSlide({ title: e.target.value })}
              placeholder="Slide title..."
              aria-label="Slide title"
              className={`mt-2 w-full rounded-lg border border-transparent bg-transparent px-1.5 py-0.5 font-bold tracking-tight transition hover:border-purple-300/60 focus:border-purple-400 focus:outline-none ${
                isCenteredHero ? 'text-center text-2xl sm:text-3xl' : 'text-xl sm:text-2xl'
              }`}
              style={{ color: theme.text_color }}
            />

            <input
              type="text"
              value={slide.subtitle ?? ''}
              onClick={(e) => e.stopPropagation()}
              onChange={(e) => onUpdateSlide({ subtitle: e.target.value || null })}
              placeholder="Add subtitle (optional)..."
              aria-label="Slide subtitle"
              className={`mt-1 w-full rounded-lg border border-transparent bg-transparent px-1.5 py-0.5 text-sm transition hover:border-purple-300/60 focus:border-purple-400 focus:outline-none ${
                isCenteredHero ? 'text-center' : ''
              }`}
              style={{ color: theme.muted_color }}
            />

            <textarea
              rows={2}
              value={slide.content}
              onClick={(e) => e.stopPropagation()}
              onChange={(e) => onUpdateSlide({ content: e.target.value })}
              placeholder="Add slide explanation or body text..."
              aria-label="Slide body content"
              className={`mt-2 w-full resize-none rounded-lg border border-transparent bg-transparent px-1.5 py-1 text-xs leading-relaxed transition hover:border-purple-300/60 focus:border-purple-400 focus:outline-none sm:text-sm ${
                isCenteredHero ? 'text-center' : ''
              }`}
              style={{ color: theme.muted_color }}
            />

            {/* Structured Key Points / Layout Grid */}
            {!isCenteredHero && (
              <div className="mt-2">
                <div
                  className={
                    slide.layout === 'two-column' || slide.layout === 'summary-grid'
                      ? 'grid grid-cols-2 gap-2'
                      : slide.layout === 'process-steps'
                        ? 'grid grid-cols-3 gap-2'
                        : 'space-y-1.5'
                  }
                >
                  {slide.key_points.map((point, idx) => (
                    <div
                      key={idx}
                      onClick={(e) => e.stopPropagation()}
                      className="group/bullet flex items-center gap-2 rounded-lg border border-transparent px-2 py-1 transition hover:border-purple-300/60"
                      style={
                        slide.layout !== 'title-bullets'
                          ? { backgroundColor: `${theme.accent_color}14` }
                          : undefined
                      }
                    >
                      <span
                        className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-[9px] font-bold text-white"
                        style={{ backgroundColor: theme.accent_color }}
                      >
                        {slide.layout === 'process-steps' ? idx + 1 : '•'}
                      </span>
                      <input
                        type="text"
                        value={point}
                        onChange={(e) => updateBullet(idx, e.target.value)}
                        aria-label={`Bullet ${idx + 1}`}
                        className="min-w-0 flex-1 bg-transparent text-xs font-medium focus:outline-none"
                        style={{ color: theme.text_color }}
                      />
                      <button
                        type="button"
                        onClick={() => removeBullet(idx)}
                        title="Remove point"
                        className="rounded p-0.5 text-slate-400 opacity-0 transition hover:text-rose-600 group-hover/bullet:opacity-100"
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </div>
                  ))}
                </div>

                {slide.key_points.length < 6 && (
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      addBullet()
                    }}
                    className="mt-1.5 inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-semibold opacity-60 transition hover:opacity-100"
                    style={{ color: theme.accent_color }}
                  >
                    <Plus className="h-3 w-3" />
                    Add point
                  </button>
                )}
              </div>
            )}
          </div>

          {!isCenteredHero && (
            <div
              className="flex items-center justify-between text-[10px] opacity-60"
              style={{ color: theme.muted_color }}
            >
              <span>PPTato Studio</span>
              <span>Slide {slide.slide_number}</span>
            </div>
          )}
        </div>

        {/* Positioned Visual & Text Elements Layer */}
        {elements.map((el) => {
          const isSelected = el.id === selectedElementId
          const active = dragState?.elementId === el.id ? dragState : null
          const x = active ? active.curX : el.x
          const y = active ? active.curY : el.y
          const width = active ? active.curW : el.width
          const height = active ? active.curH : el.height

          return (
            <div
              key={el.id}
              onClick={(e) => {
                e.stopPropagation()
                onSelectElement(el.id)
              }}
              onPointerDown={(e) => {
                if ((e.target as HTMLElement).dataset.handle === 'resize') return
                if ((e.target as HTMLElement).tagName === 'TEXTAREA' && isSelected) return
                e.stopPropagation()
                onSelectElement(el.id)
                setDragState({
                  elementId: el.id,
                  mode: 'move',
                  startX: e.clientX,
                  startY: e.clientY,
                  origX: el.x,
                  origY: el.y,
                  origW: el.width,
                  origH: el.height,
                  curX: el.x,
                  curY: el.y,
                  curW: el.width,
                  curH: el.height,
                })
              }}
              style={{
                left: `${x}%`,
                top: `${y}%`,
                width: `${width}%`,
                height: `${height}%`,
              }}
              className={`absolute select-none transition-shadow ${
                isSelected
                  ? 'z-20 cursor-move ring-2 ring-purple-600 ring-offset-1'
                  : 'z-10 cursor-pointer hover:ring-1 hover:ring-purple-400'
              }`}
            >
              {el.type === 'text' && (
                <textarea
                  value={el.text}
                  onChange={(e) => onUpdateElement(el.id, { text: e.target.value })}
                  onClick={(e) => {
                    e.stopPropagation()
                    onSelectElement(el.id)
                  }}
                  aria-label="Text element"
                  className="h-full w-full resize-none rounded-lg bg-white/75 p-2 backdrop-blur-2xs focus:outline-none"
                  style={{
                    fontFamily: el.font_family,
                    fontSize: `${el.font_size}px`,
                    color: el.color,
                    fontWeight: el.bold ? 700 : 400,
                    fontStyle: el.italic ? 'italic' : 'normal',
                    textDecoration: el.underline ? 'underline' : 'none',
                    textAlign: el.align,
                  }}
                />
              )}

              {el.type === 'image' && (
                <img
                  src={el.src}
                  alt={el.alt}
                  draggable={false}
                  className="h-full w-full bg-slate-100"
                  style={{
                    objectFit: el.object_fit,
                    borderRadius: `${el.border_radius}px`,
                  }}
                />
              )}

              {el.type === 'shape' && (
                <div
                  className="flex h-full w-full items-center justify-center px-3 text-center text-xs font-semibold"
                  style={{
                    backgroundColor: el.fill_color,
                    borderColor: el.border_color,
                    borderWidth: `${el.border_width}px`,
                    borderStyle: 'solid',
                    opacity: el.opacity,
                    borderRadius:
                      el.shape_kind === 'circle'
                        ? '9999px'
                        : el.shape_kind === 'pill'
                          ? '9999px'
                          : el.shape_kind === 'rounded'
                            ? '14px'
                            : '0px',
                    color: '#1E1B4B',
                  }}
                >
                  {el.label}
                </div>
              )}

              {el.type === 'chart' && <ChartElementView element={el} textColor={theme.text_color} />}

              {isSelected && (
                <>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      onDeleteElement(el.id)
                    }}
                    title="Delete element"
                    aria-label="Delete selected element"
                    className="absolute -right-2.5 -top-2.5 flex h-5 w-5 items-center justify-center rounded-full bg-rose-600 text-white shadow-sm hover:bg-rose-700"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>

                  <div
                    data-handle="resize"
                    onPointerDown={(e) => {
                      e.stopPropagation()
                      setDragState({
                        elementId: el.id,
                        mode: 'resize',
                        startX: e.clientX,
                        startY: e.clientY,
                        origX: el.x,
                        origY: el.y,
                        origW: el.width,
                        origH: el.height,
                        curX: el.x,
                        curY: el.y,
                        curW: el.width,
                        curH: el.height,
                      })
                    }}
                    title="Drag to resize"
                    className="absolute -bottom-1.5 -right-1.5 h-3.5 w-3.5 cursor-nwse-resize rounded-sm border border-white bg-purple-600 shadow-xs"
                  />
                </>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
