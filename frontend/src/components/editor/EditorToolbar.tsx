import {
  AlertCircle,
  ArrowLeft,
  BarChart3,
  CheckCircle2,
  Download,
  ImagePlus,
  Loader2,
  Plus,
  Redo2,
  RefreshCw,
  Save,
  Shapes,
  Sparkles,
  Type,
  Undo2,
} from 'lucide-react'
import { PotatoMascot } from '../PotatoMascot'

export type SaveStatus = 'saved' | 'saving' | 'dirty' | 'error'

interface EditorToolbarProps {
  title: string
  saveStatus: SaveStatus
  saveError: string | null
  canUndo: boolean
  canRedo: boolean
  onTitleChange: (nextTitle: string) => void
  onUndo: () => void
  onRedo: () => void
  onSaveNow: () => void
  onAddSlide: () => void
  onAddText: () => void
  onAddShape: () => void
  onAddChart: () => void
  onOpenImagePicker: () => void
  onOpenExport: () => void
  assistantOpen: boolean
  onToggleAssistant: () => void
  onBackToProject: () => void
}

export function EditorToolbar({
  title,
  saveStatus,
  saveError,
  canUndo,
  canRedo,
  onTitleChange,
  onUndo,
  onRedo,
  onSaveNow,
  onAddSlide,
  onAddText,
  onAddShape,
  onAddChart,
  onOpenImagePicker,
  onOpenExport,
  assistantOpen,
  onToggleAssistant,
  onBackToProject,
}: EditorToolbarProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-purple-100 bg-white px-3 py-2.5 shadow-2xs sm:px-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        {/* Left: Back, Mascot, Title */}
        <div className="flex min-w-0 flex-1 items-center gap-2.5">
          <button
            type="button"
            onClick={onBackToProject}
            title="Back to Documents & AI Settings"
            className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-purple-50"
          >
            <ArrowLeft className="h-3.5 w-3.5 text-purple-600" />
            <span className="hidden sm:inline">Sources &amp; AI</span>
          </button>

          <PotatoMascot className="hidden h-8 w-8 shrink-0 sm:block" mood="presenting" />

          <div className="min-w-0 flex-1 max-w-sm">
            <input
              type="text"
              value={title}
              onChange={(e) => onTitleChange(e.target.value)}
              aria-label="Presentation title"
              maxLength={180}
              className="w-full rounded-lg border border-transparent bg-transparent px-2 py-1 text-sm font-bold text-slate-900 transition hover:border-purple-200 focus:border-purple-400 focus:bg-[#FAF9FF] focus:outline-none sm:text-base"
            />
          </div>
        </div>

        {/* Center: Insert & Slide Actions */}
        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={onUndo}
            disabled={!canUndo}
            title="Undo (Ctrl+Z)"
            aria-label="Undo"
            className="rounded-lg border border-purple-100 bg-white p-2 text-slate-700 transition hover:bg-purple-50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Undo2 className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={onRedo}
            disabled={!canRedo}
            title="Redo (Ctrl+Y)"
            aria-label="Redo"
            className="rounded-lg border border-purple-100 bg-white p-2 text-slate-700 transition hover:bg-purple-50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Redo2 className="h-4 w-4" />
          </button>

          <span className="mx-1 hidden h-5 w-px bg-purple-100 sm:inline-block" />

          <button
            type="button"
            onClick={onAddText}
            className="inline-flex items-center gap-1 rounded-lg border border-purple-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-purple-50"
          >
            <Type className="h-3.5 w-3.5 text-purple-600" />
            <span className="hidden md:inline">Text</span>
          </button>

          <button
            type="button"
            onClick={onOpenImagePicker}
            className="inline-flex items-center gap-1 rounded-lg border border-purple-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-purple-50"
          >
            <ImagePlus className="h-3.5 w-3.5 text-purple-600" />
            <span className="hidden md:inline">Image</span>
          </button>

          <button
            type="button"
            onClick={onAddShape}
            className="inline-flex items-center gap-1 rounded-lg border border-purple-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-purple-50"
          >
            <Shapes className="h-3.5 w-3.5 text-purple-600" />
            <span className="hidden md:inline">Shape</span>
          </button>

          <button
            type="button"
            onClick={onAddChart}
            className="inline-flex items-center gap-1 rounded-lg border border-purple-200 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-700 transition hover:bg-purple-50"
          >
            <BarChart3 className="h-3.5 w-3.5 text-purple-600" />
            <span className="hidden md:inline">Chart</span>
          </button>

          <button
            type="button"
            onClick={onAddSlide}
            className="inline-flex items-center gap-1 rounded-lg bg-purple-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-purple-700"
          >
            <Plus className="h-3.5 w-3.5" />
            <span>New Slide</span>
          </button>
        </div>

        {/* Right: Autosave Indicator & Export */}
        <div className="flex items-center gap-2">
          {saveStatus === 'saving' && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-purple-50 px-3 py-1 text-xs font-medium text-purple-700">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Saving...
            </span>
          )}
          {saveStatus === 'saved' && (
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Saved
            </span>
          )}
          {saveStatus === 'dirty' && (
            <button
              type="button"
              onClick={onSaveNow}
              className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-800 ring-1 ring-amber-200 hover:bg-amber-100"
            >
              <Save className="h-3.5 w-3.5" />
              Save now
            </button>
          )}
          {saveStatus === 'error' && (
            <button
              type="button"
              onClick={onSaveNow}
              title={saveError || 'Save failed'}
              className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700 ring-1 ring-rose-200 hover:bg-rose-100"
            >
              <AlertCircle className="h-3.5 w-3.5" />
              Retry save
              <RefreshCw className="h-3 w-3" />
            </button>
          )}

          <button
            type="button"
            onClick={onOpenExport}
            className="inline-flex items-center gap-1.5 rounded-lg border border-purple-200 bg-white px-3 py-1.5 text-xs font-semibold text-purple-800 transition hover:border-purple-300 hover:bg-purple-50"
          >
            <Download className="h-3.5 w-3.5 text-purple-600" />
            <span>Export</span>
          </button>

          <button
            type="button"
            onClick={onToggleAssistant}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
              assistantOpen
                ? 'bg-purple-600 text-white shadow-xs'
                : 'border border-purple-200 bg-[#F5F3FF] text-purple-800 hover:bg-purple-100'
            }`}
          >
            <Sparkles className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">AI Assistant</span>
          </button>
        </div>
      </div>
    </header>
  )
}
