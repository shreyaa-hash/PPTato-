import {
  AlignCenter,
  AlignLeft,
  AlignRight,
  Bold,
  Italic,
  Palette,
  Plus,
  Trash2,
  Underline,
} from 'lucide-react'
import { FONT_FAMILY_OPTIONS, PRESENTATION_THEMES } from '../../data/themes'
import type {
  ChartType,
  ImageFit,
  PresentationSlide,
  PresentationTheme,
  ShapeKind,
  SlideElement,
  SlideLayout,
  SlideType,
} from '../../types/presentation'

interface PropertiesInspectorProps {
  slide: PresentationSlide
  theme: PresentationTheme
  selectedElement: SlideElement | null
  onUpdateSlide: (patch: Partial<PresentationSlide>) => void
  onUpdateTheme: (nextTheme: PresentationTheme) => void
  onUpdateElement: (elementId: string, patch: Partial<SlideElement>) => void
  onDeleteElement: (elementId: string) => void
  onOpenReplaceImage: () => void
}

const SLIDE_LAYOUTS: Array<{ value: SlideLayout; label: string }> = [
  { value: 'title-hero', label: 'Hero Title' },
  { value: 'title-bullets', label: 'Title + Bullets' },
  { value: 'two-column', label: 'Two-Column Grid' },
  { value: 'process-steps', label: 'Process Steps' },
  { value: 'summary-grid', label: 'Summary Grid' },
  { value: 'conclusion-cta', label: 'Conclusion' },
]

const SLIDE_TYPES: SlideType[] = [
  'title',
  'introduction',
  'content',
  'comparison',
  'process',
  'summary',
  'conclusion',
]

export function PropertiesInspector({
  slide,
  theme,
  selectedElement,
  onUpdateSlide,
  onUpdateTheme,
  onUpdateElement,
  onDeleteElement,
  onOpenReplaceImage,
}: PropertiesInspectorProps) {
  return (
    <aside className="pptato-scrollbar w-full border-t border-app-border bg-white p-4 lg:max-h-[calc(100vh-140px)] lg:w-80 lg:shrink-0 lg:overflow-y-auto lg:border-l lg:border-t-0">
      {selectedElement ? (
        <div className="space-y-5">
          <div className="flex items-center justify-between border-b border-purple-100 pb-3">
            <h2 className="text-xs font-bold uppercase tracking-wider text-purple-700">
              {selectedElement.type} Properties
            </h2>
            <button
              type="button"
              onClick={() => onDeleteElement(selectedElement.id)}
              className="inline-flex items-center gap-1 rounded-lg bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-600 hover:bg-rose-100"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Delete
            </button>
          </div>

          {/* Text Element Controls */}
          {selectedElement.type === 'text' && (
            <div className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Font Family</label>
                <select
                  value={selectedElement.font_family}
                  onChange={(e) =>
                    onUpdateElement(selectedElement.id, { font_family: e.target.value })
                  }
                  className="mt-1 w-full rounded-xl border border-purple-200 bg-white px-3 py-1.5 text-xs text-slate-900"
                >
                  {FONT_FAMILY_OPTIONS.map((font) => (
                    <option key={font.value} value={font.value}>
                      {font.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Size (px)</label>
                  <input
                    type="number"
                    min={10}
                    max={96}
                    value={selectedElement.font_size}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, {
                        font_size: Math.max(10, Math.min(96, Number(e.target.value) || 16)),
                      })
                    }
                    className="mt-1 w-full rounded-xl border border-purple-200 px-2.5 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Text Color</label>
                  <input
                    type="color"
                    value={selectedElement.color}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, { color: e.target.value })
                    }
                    className="mt-1 h-8 w-full cursor-pointer rounded-lg border border-purple-200"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() =>
                      onUpdateElement(selectedElement.id, { bold: !selectedElement.bold })
                    }
                    className={`rounded-lg border p-2 ${
                      selectedElement.bold
                        ? 'border-purple-500 bg-purple-50 text-purple-700'
                        : 'border-purple-100 text-slate-600'
                    }`}
                    title="Bold"
                  >
                    <Bold className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      onUpdateElement(selectedElement.id, { italic: !selectedElement.italic })
                    }
                    className={`rounded-lg border p-2 ${
                      selectedElement.italic
                        ? 'border-purple-500 bg-purple-50 text-purple-700'
                        : 'border-purple-100 text-slate-600'
                    }`}
                    title="Italic"
                  >
                    <Italic className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      onUpdateElement(selectedElement.id, {
                        underline: !selectedElement.underline,
                      })
                    }
                    className={`rounded-lg border p-2 ${
                      selectedElement.underline
                        ? 'border-purple-500 bg-purple-50 text-purple-700'
                        : 'border-purple-100 text-slate-600'
                    }`}
                    title="Underline"
                  >
                    <Underline className="h-3.5 w-3.5" />
                  </button>
                </div>

                <div className="flex items-center gap-1">
                  {(
                    [
                      ['left', AlignLeft],
                      ['center', AlignCenter],
                      ['right', AlignRight],
                    ] as const
                  ).map(([align, Icon]) => (
                    <button
                      key={align}
                      type="button"
                      onClick={() => onUpdateElement(selectedElement.id, { align })}
                      className={`rounded-lg border p-2 ${
                        selectedElement.align === align
                          ? 'border-purple-500 bg-purple-50 text-purple-700'
                          : 'border-purple-100 text-slate-600'
                      }`}
                      title={`Align ${align}`}
                    >
                      <Icon className="h-3.5 w-3.5" />
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Image Element Controls */}
          {selectedElement.type === 'image' && (
            <div className="space-y-3.5">
              <button
                type="button"
                onClick={onOpenReplaceImage}
                className="w-full rounded-xl border border-purple-200 bg-[#F5F3FF] px-3 py-2 text-xs font-semibold text-purple-800 hover:bg-purple-100"
              >
                Replace Image
              </button>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Alt Text</label>
                <input
                  type="text"
                  value={selectedElement.alt}
                  onChange={(e) => onUpdateElement(selectedElement.id, { alt: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-purple-200 px-3 py-1.5 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Fit</label>
                  <select
                    value={selectedElement.object_fit}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, {
                        object_fit: e.target.value as ImageFit,
                      })
                    }
                    className="mt-1 w-full rounded-xl border border-purple-200 px-2.5 py-1.5 text-xs"
                  >
                    <option value="cover">Cover</option>
                    <option value="contain">Contain</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">
                    Radius ({selectedElement.border_radius}px)
                  </label>
                  <input
                    type="range"
                    min={0}
                    max={36}
                    value={selectedElement.border_radius}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, {
                        border_radius: Number(e.target.value),
                      })
                    }
                    className="mt-2.5 w-full accent-purple-600"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Shape Element Controls */}
          {selectedElement.type === 'shape' && (
            <div className="space-y-3.5">
              <div>
                <label className="block text-xs font-semibold text-slate-700">Shape Style</label>
                <select
                  value={selectedElement.shape_kind}
                  onChange={(e) =>
                    onUpdateElement(selectedElement.id, {
                      shape_kind: e.target.value as ShapeKind,
                    })
                  }
                  className="mt-1 w-full rounded-xl border border-purple-200 px-3 py-1.5 text-xs"
                >
                  <option value="rounded">Rounded Card</option>
                  <option value="rectangle">Rectangle</option>
                  <option value="pill">Pill</option>
                  <option value="circle">Circle / Oval</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Label Text</label>
                <input
                  type="text"
                  value={selectedElement.label}
                  onChange={(e) => onUpdateElement(selectedElement.id, { label: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-purple-200 px-3 py-1.5 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Fill</label>
                  <input
                    type="color"
                    value={selectedElement.fill_color}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, { fill_color: e.target.value })
                    }
                    className="mt-1 h-8 w-full cursor-pointer rounded-lg border border-purple-200"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Border</label>
                  <input
                    type="color"
                    value={selectedElement.border_color}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, { border_color: e.target.value })
                    }
                    className="mt-1 h-8 w-full cursor-pointer rounded-lg border border-purple-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">
                  Opacity ({Math.round(selectedElement.opacity * 100)}%)
                </label>
                <input
                  type="range"
                  min={0.1}
                  max={1}
                  step={0.05}
                  value={selectedElement.opacity}
                  onChange={(e) =>
                    onUpdateElement(selectedElement.id, { opacity: Number(e.target.value) })
                  }
                  className="mt-1.5 w-full accent-purple-600"
                />
              </div>
            </div>
          )}

          {/* Chart Element Controls */}
          {selectedElement.type === 'chart' && (
            <div className="space-y-3.5">
              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Chart Type</label>
                  <select
                    value={selectedElement.chart_type}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, {
                        chart_type: e.target.value as ChartType,
                      })
                    }
                    className="mt-1 w-full rounded-xl border border-purple-200 px-2.5 py-1.5 text-xs"
                  >
                    <option value="bar">Bar</option>
                    <option value="line">Line</option>
                    <option value="pie">Pie</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700">Accent</label>
                  <input
                    type="color"
                    value={selectedElement.color}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, { color: e.target.value })
                    }
                    className="mt-1 h-8 w-full cursor-pointer rounded-lg border border-purple-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700">Chart Title</label>
                <input
                  type="text"
                  value={selectedElement.title}
                  onChange={(e) => onUpdateElement(selectedElement.id, { title: e.target.value })}
                  className="mt-1 w-full rounded-xl border border-purple-200 px-3 py-1.5 text-xs"
                />
              </div>

              <div>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-700">Data Points</span>
                  <button
                    type="button"
                    onClick={() =>
                      onUpdateElement(selectedElement.id, {
                        data: [
                          ...selectedElement.data,
                          { label: `Item ${selectedElement.data.length + 1}`, value: 50 },
                        ],
                      })
                    }
                    className="inline-flex items-center gap-1 text-xs font-semibold text-purple-700 hover:underline"
                  >
                    <Plus className="h-3 w-3" />
                    Add row
                  </button>
                </div>

                <div className="mt-2 space-y-1.5">
                  {selectedElement.data.map((pt, idx) => (
                    <div key={idx} className="flex items-center gap-1.5">
                      <input
                        type="text"
                        value={pt.label}
                        onChange={(e) => {
                          const next = selectedElement.data.map((row, i) =>
                            i === idx ? { ...row, label: e.target.value } : row,
                          )
                          onUpdateElement(selectedElement.id, { data: next })
                        }}
                        className="min-w-0 flex-1 rounded-lg border border-purple-200 px-2 py-1 text-xs"
                      />
                      <input
                        type="number"
                        value={pt.value}
                        onChange={(e) => {
                          const next = selectedElement.data.map((row, i) =>
                            i === idx ? { ...row, value: Number(e.target.value) || 0 } : row,
                          )
                          onUpdateElement(selectedElement.id, { data: next })
                        }}
                        className="w-16 rounded-lg border border-purple-200 px-2 py-1 text-xs"
                      />
                      <button
                        type="button"
                        disabled={selectedElement.data.length <= 1}
                        onClick={() =>
                          onUpdateElement(selectedElement.id, {
                            data: selectedElement.data.filter((_, i) => i !== idx),
                          })
                        }
                        className="rounded p-1 text-slate-400 hover:text-rose-600 disabled:opacity-30"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Position & Sizing Controls */}
          <div className="border-t border-purple-100 pt-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Position &amp; Size (%)
            </h3>
            <div className="mt-2.5 grid grid-cols-2 gap-2.5">
              {(
                [
                  ['X %', 'x', 0, 95],
                  ['Y %', 'y', 0, 95],
                  ['Width %', 'width', 8, 100],
                  ['Height %', 'height', 6, 100],
                ] as const
              ).map(([label, key, min, max]) => (
                <div key={key}>
                  <label className="block text-[11px] font-medium text-slate-600">{label}</label>
                  <input
                    type="number"
                    min={min}
                    max={max}
                    value={Math.round(selectedElement[key])}
                    onChange={(e) =>
                      onUpdateElement(selectedElement.id, {
                        [key]: Math.max(min, Math.min(max, Number(e.target.value) || min)),
                      })
                    }
                    className="mt-1 w-full rounded-lg border border-purple-200 px-2 py-1 text-xs"
                  />
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="border-b border-purple-100 pb-3">
            <h2 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-purple-700">
              <Palette className="h-3.5 w-3.5" />
              Slide &amp; Theme Design
            </h2>
          </div>

          <div className="space-y-3">
            <div>
              <label className="block text-xs font-semibold text-slate-700">Slide Layout</label>
              <select
                value={slide.layout}
                onChange={(e) =>
                  onUpdateSlide({ layout: e.target.value as SlideLayout })
                }
                className="mt-1 w-full rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs text-slate-900"
              >
                {SLIDE_LAYOUTS.map((item) => (
                  <option key={item.value} value={item.value}>
                    {item.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">Slide Type</label>
              <select
                value={slide.slide_type}
                onChange={(e) =>
                  onUpdateSlide({ slide_type: e.target.value as SlideType })
                }
                className="mt-1 w-full rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs capitalize text-slate-900"
              >
                {SLIDE_TYPES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <div className="flex items-center justify-between">
                <label className="text-xs font-semibold text-slate-700">Slide Background</label>
                {slide.background_color && (
                  <button
                    type="button"
                    onClick={() => onUpdateSlide({ background_color: null })}
                    className="text-[11px] font-semibold text-purple-700 hover:underline"
                  >
                    Reset to theme
                  </button>
                )}
              </div>
              <input
                type="color"
                value={slide.background_color || theme.background_color}
                onChange={(e) => onUpdateSlide({ background_color: e.target.value })}
                className="mt-1.5 h-9 w-full cursor-pointer rounded-xl border border-purple-200"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Canvas Padding ({slide.padding ?? 32}px)
              </label>
              <input
                type="range"
                min={12}
                max={64}
                step={4}
                value={slide.padding ?? 32}
                onChange={(e) => onUpdateSlide({ padding: Number(e.target.value) })}
                className="mt-1.5 w-full accent-purple-600"
              />
            </div>
          </div>

          <div className="border-t border-purple-100 pt-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              Presentation Themes
            </h3>
            <p className="mt-0.5 text-[11px] text-slate-400">
              Applies consistently across all slides while preserving content.
            </p>

            <div className="mt-3 grid grid-cols-2 gap-2">
              {PRESENTATION_THEMES.map((preset) => {
                const active = preset.theme_id === theme.theme_id
                return (
                  <button
                    key={preset.theme_id}
                    type="button"
                    onClick={() => onUpdateTheme(preset)}
                    className={`rounded-xl border p-2.5 text-left transition ${
                      active
                        ? 'border-purple-600 ring-1 ring-purple-300'
                        : 'border-purple-100 hover:border-purple-300'
                    }`}
                    style={{ backgroundColor: preset.background_color }}
                  >
                    <div className="flex items-center gap-1.5">
                      <span
                        className="h-3 w-3 rounded-full"
                        style={{ backgroundColor: preset.accent_color }}
                      />
                      <span
                        className="truncate text-[11px] font-bold"
                        style={{ color: preset.text_color }}
                      >
                        {preset.name}
                      </span>
                    </div>
                  </button>
                )
              })}
            </div>
          </div>
        </div>
      )}
    </aside>
  )
}
