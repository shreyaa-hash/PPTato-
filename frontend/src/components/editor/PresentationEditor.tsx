import { useCallback, useEffect, useRef, useState } from 'react'
import {
  createDefaultChartElement,
  createDefaultImageElement,
  createDefaultShapeElement,
  createDefaultTextElement,
  makeElementId,
} from '../../data/themes'
import { ApiError, exportPresentationFile, savePresentation } from '../../services/api'
import type { AssistantProposedChange } from '../../types/assistant'
import type {
  Presentation,
  PresentationSlide,
  PresentationTheme,
  SlideElement,
} from '../../types/presentation'
import { AIAssistantPanel } from './AIAssistantPanel'
import { DeleteSlideModal } from './DeleteSlideModal'
import { EditorToolbar, type SaveStatus } from './EditorToolbar'
import { ExportCenterModal } from './ExportCenterModal'
import { ImageInsertModal } from './ImageInsertModal'
import { PropertiesInspector } from './PropertiesInspector'
import { SlideCanvas } from './SlideCanvas'
import { SlideThumbnailsSidebar } from './SlideThumbnailsSidebar'

interface PresentationEditorProps {
  token: string
  projectId: string
  initialPresentation: Presentation
  onPresentationSaved: (updated: Presentation) => void
  onBackToProject: () => void
  onUnauthorized: () => void
}

interface EditorSnapshot {
  title: string
  description: string
  theme: PresentationTheme
  slides: PresentationSlide[]
}

const MAX_HISTORY = 40
const AUTOSAVE_DELAY_MS = 1200

function toSnapshot(pres: Presentation): EditorSnapshot {
  return {
    title: pres.title,
    description: pres.description,
    theme: pres.theme,
    slides: pres.slides.map((s) => ({
      ...s,
      key_points: [...s.key_points],
      elements: s.elements ? s.elements.map((el) => ({ ...el })) : [],
    })),
  }
}

function renumberSlides(slides: PresentationSlide[]): PresentationSlide[] {
  return slides.map((s, idx) => ({ ...s, slide_number: idx + 1 }))
}

export function PresentationEditor({
  token,
  projectId,
  initialPresentation,
  onPresentationSaved,
  onBackToProject,
  onUnauthorized,
}: PresentationEditorProps) {
  const [snapshot, setSnapshot] = useState<EditorSnapshot>(() => toSnapshot(initialPresentation))
  const [past, setPast] = useState<EditorSnapshot[]>([])
  const [future, setFuture] = useState<EditorSnapshot[]>([])

  const [activeSlideId, setActiveSlideId] = useState<string>(
    () => initialPresentation.slides[0]?.id || '',
  )
  const [selectedElementId, setSelectedElementId] = useState<string | null>(null)

  const [saveStatus, setSaveStatus] = useState<SaveStatus>('saved')
  const [saveError, setSaveError] = useState<string | null>(null)

  const [imageModalOpen, setImageModalOpen] = useState(false)
  const [replaceImageTargetId, setReplaceImageTargetId] = useState<string | null>(null)
  const [deleteSlideTarget, setDeleteSlideTarget] = useState<PresentationSlide | null>(null)
  const [exportModalOpen, setExportModalOpen] = useState(false)
  const [assistantOpen, setAssistantOpen] = useState(false)

  const revisionRef = useRef<number>(initialPresentation.revision ?? 1)
  const localVersionRef = useRef<number>(0)
  const savedVersionRef = useRef<number>(0)
  const inFlightRef = useRef<boolean>(false)

  const activeSlide =
    snapshot.slides.find((s) => s.id === activeSlideId) || snapshot.slides[0]
  const selectedElement =
    (activeSlide?.elements ?? []).find((el) => el.id === selectedElementId) || null

  const applyEdit = useCallback(
    (updater: (prev: EditorSnapshot) => EditorSnapshot) => {
      setSnapshot((prev) => {
        const next = updater(prev)
        setPast((h) => [...h.slice(-(MAX_HISTORY - 1)), prev])
        setFuture([])
        localVersionRef.current += 1
        setSaveStatus('dirty')
        setSaveError(null)
        return next
      })
    },
    [],
  )

  const handleUndo = useCallback(() => {
    setPast((prevPast) => {
      if (prevPast.length === 0) return prevPast
      const previous = prevPast[prevPast.length - 1]
      setSnapshot((current) => {
        setFuture((f) => [current, ...f.slice(0, MAX_HISTORY - 1)])
        return previous
      })
      localVersionRef.current += 1
      setSaveStatus('dirty')
      setSelectedElementId(null)
      return prevPast.slice(0, -1)
    })
  }, [])

  const handleRedo = useCallback(() => {
    setFuture((prevFuture) => {
      if (prevFuture.length === 0) return prevFuture
      const next = prevFuture[0]
      setSnapshot((current) => {
        setPast((p) => [...p.slice(-(MAX_HISTORY - 1)), current])
        return next
      })
      localVersionRef.current += 1
      setSaveStatus('dirty')
      setSelectedElementId(null)
      return prevFuture.slice(1)
    })
  }, [])

  const performSave = useCallback(
    async (targetSnapshot: EditorSnapshot, targetVersion: number): Promise<boolean> => {
      if (inFlightRef.current) return false
      inFlightRef.current = true
      setSaveStatus('saving')
      setSaveError(null)

      try {
        const saved = await savePresentation(token, projectId, {
          title: targetSnapshot.title.trim() || 'Untitled Presentation',
          description: targetSnapshot.description,
          theme: targetSnapshot.theme,
          slides: renumberSlides(targetSnapshot.slides),
          expected_revision: revisionRef.current,
        })
        revisionRef.current = saved.revision
        savedVersionRef.current = targetVersion
        onPresentationSaved(saved)

        if (localVersionRef.current === targetVersion) {
          setSaveStatus('saved')
        } else {
          setSaveStatus('dirty')
        }
        return true
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          onUnauthorized()
          return false
        }
        setSaveStatus('error')
        setSaveError(err instanceof Error ? err.message : 'Failed to save changes.')
        return false
      } finally {
        inFlightRef.current = false
      }
    },
    [token, projectId, onPresentationSaved, onUnauthorized],
  )

  async function handleExportPresentation(format: 'pptx' | 'pdf'): Promise<string> {
    if (saveStatus === 'dirty' || saveStatus === 'error') {
      const ok = await performSave(snapshot, localVersionRef.current)
      if (!ok) {
        throw new Error('Please save your latest changes before exporting.')
      }
    }

    try {
      const { blob, filename } = await exportPresentationFile(
        token,
        projectId,
        format,
        snapshot.title,
      )
      const blobUrl = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = blobUrl
      link.download = filename
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(blobUrl), 1000)
      return filename
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        onUnauthorized()
      }
      throw err
    }
  }

  // Debounced autosave
  useEffect(() => {
    if (saveStatus !== 'dirty') return
    const targetVersion = localVersionRef.current
    const timer = window.setTimeout(() => {
      void performSave(snapshot, targetVersion)
    }, AUTOSAVE_DELAY_MS)
    return () => window.clearTimeout(timer)
  }, [snapshot, saveStatus, performSave])

  // Keyboard shortcuts for Undo / Redo
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      const mod = event.ctrlKey || event.metaKey
      if (!mod) return
      if (event.key.toLowerCase() === 'z' && !event.shiftKey) {
        event.preventDefault()
        handleUndo()
      } else if (
        event.key.toLowerCase() === 'y' ||
        (event.key.toLowerCase() === 'z' && event.shiftKey)
      ) {
        event.preventDefault()
        handleRedo()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [handleUndo, handleRedo])

  function updateActiveSlide(patch: Partial<PresentationSlide>) {
    if (!activeSlide) return
    applyEdit((prev) => ({
      ...prev,
      slides: prev.slides.map((s) => (s.id === activeSlide.id ? { ...s, ...patch } : s)),
    }))
  }

  function updateElement(elementId: string, patch: Partial<SlideElement>) {
    if (!activeSlide) return
    applyEdit((prev) => ({
      ...prev,
      slides: prev.slides.map((s) => {
        if (s.id !== activeSlide.id) return s
        return {
          ...s,
          elements: (s.elements ?? []).map((el) =>
            el.id === elementId ? ({ ...el, ...patch } as SlideElement) : el,
          ),
        }
      }),
    }))
  }

  function deleteElement(elementId: string) {
    if (!activeSlide) return
    if (selectedElementId === elementId) setSelectedElementId(null)
    applyEdit((prev) => ({
      ...prev,
      slides: prev.slides.map((s) =>
        s.id === activeSlide.id
          ? { ...s, elements: (s.elements ?? []).filter((el) => el.id !== elementId) }
          : s,
      ),
    }))
  }

  function insertElement(element: SlideElement) {
    if (!activeSlide) return
    applyEdit((prev) => ({
      ...prev,
      slides: prev.slides.map((s) =>
        s.id === activeSlide.id ? { ...s, elements: [...(s.elements ?? []), element] } : s,
      ),
    }))
    setSelectedElementId(element.id)
  }

  function handleAddSlide() {
    const newId = makeElementId()
    const newSlide: PresentationSlide = {
      id: newId,
      slide_number: snapshot.slides.length + 1,
      slide_type: 'content',
      layout: 'title-bullets',
      title: 'New Slide',
      subtitle: null,
      key_points: ['First key point', 'Second key point'],
      content: '',
      notes: null,
      background_color: null,
      padding: 32,
      elements: [],
    }
    applyEdit((prev) => ({
      ...prev,
      slides: renumberSlides([...prev.slides, newSlide]),
    }))
    setActiveSlideId(newId)
    setSelectedElementId(null)
  }

  function handleDuplicateSlide(slideId: string) {
    const idx = snapshot.slides.findIndex((s) => s.id === slideId)
    if (idx === -1) return
    const source = snapshot.slides[idx]
    const copyId = makeElementId()
    const copy: PresentationSlide = {
      ...source,
      id: copyId,
      title: `${source.title} (Copy)`,
      key_points: [...source.key_points],
      elements: (source.elements ?? []).map((el) => ({ ...el, id: makeElementId() })),
    }
    applyEdit((prev) => {
      const next = [...prev.slides]
      next.splice(idx + 1, 0, copy)
      return { ...prev, slides: renumberSlides(next) }
    })
    setActiveSlideId(copyId)
    setSelectedElementId(null)
  }

  function handleDeleteSlideConfirm(slideId: string) {
    if (snapshot.slides.length <= 1) return
    const idx = snapshot.slides.findIndex((s) => s.id === slideId)
    const remaining = renumberSlides(snapshot.slides.filter((s) => s.id !== slideId))
    applyEdit((prev) => ({ ...prev, slides: remaining }))
    if (activeSlideId === slideId) {
      const fallback = remaining[Math.max(0, idx - 1)] || remaining[0]
      if (fallback) setActiveSlideId(fallback.id)
      setSelectedElementId(null)
    }
  }

  function handleReorderSlides(fromIndex: number, toIndex: number) {
    applyEdit((prev) => {
      const next = [...prev.slides]
      const [moved] = next.splice(fromIndex, 1)
      if (!moved) return prev
      next.splice(toIndex, 0, moved)
      return { ...prev, slides: renumberSlides(next) }
    })
  }

  function handleApplyAssistantChange(change: AssistantProposedChange) {
    if (change.change_type === 'update_slide' && change.updated_slide && change.target_slide_id) {
      const patch = change.updated_slide
      const targetId = change.target_slide_id
      applyEdit((prev) => ({
        ...prev,
        slides: prev.slides.map((s) =>
          s.id === targetId
            ? {
                ...s,
                title: patch.title,
                subtitle: patch.subtitle,
                slide_type: patch.slide_type,
                layout: patch.layout,
                key_points: [...patch.key_points],
                content: patch.content,
              }
            : s,
        ),
      }))
      setActiveSlideId(targetId)
      return
    }

    if (change.change_type === 'add_slide' && change.new_slide) {
      const proposed = change.new_slide
      const newId = makeElementId()
      const idx = snapshot.slides.findIndex((s) => s.id === activeSlide?.id)
      const insertIdx = idx >= 0 ? idx + 1 : snapshot.slides.length
      const newSlide: PresentationSlide = {
        id: newId,
        slide_number: insertIdx + 1,
        slide_type: proposed.slide_type,
        layout: proposed.layout,
        title: proposed.title,
        subtitle: proposed.subtitle,
        key_points: [...proposed.key_points],
        content: proposed.content,
        notes: null,
        background_color: null,
        padding: 32,
        elements: [],
      }
      applyEdit((prev) => {
        const next = [...prev.slides]
        next.splice(insertIdx, 0, newSlide)
        return { ...prev, slides: renumberSlides(next) }
      })
      setActiveSlideId(newId)
      setSelectedElementId(null)
    }
  }

  if (!activeSlide) return null

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF9FF]">
      <EditorToolbar
        title={snapshot.title}
        saveStatus={saveStatus}
        saveError={saveError}
        canUndo={past.length > 0}
        canRedo={future.length > 0}
        onTitleChange={(nextTitle) => applyEdit((prev) => ({ ...prev, title: nextTitle }))}
        onUndo={handleUndo}
        onRedo={handleRedo}
        onSaveNow={() => void performSave(snapshot, localVersionRef.current)}
        onAddSlide={handleAddSlide}
        onAddText={() => insertElement(createDefaultTextElement(snapshot.theme))}
        onAddShape={() => insertElement(createDefaultShapeElement(snapshot.theme))}
        onAddChart={() => insertElement(createDefaultChartElement(snapshot.theme))}
        onOpenImagePicker={() => {
          setReplaceImageTargetId(null)
          setImageModalOpen(true)
        }}
        onOpenExport={() => setExportModalOpen(true)}
        assistantOpen={assistantOpen}
        onToggleAssistant={() => setAssistantOpen((prev) => !prev)}
        onBackToProject={onBackToProject}
      />

      {saveStatus === 'error' && saveError && (
        <div
          role="alert"
          className="border-b border-rose-200 bg-rose-50 px-4 py-2 text-center text-xs font-medium text-rose-700"
        >
          Autosave failed: {saveError}
        </div>
      )}

      <div className="flex flex-1 flex-col lg:flex-row">
        <SlideThumbnailsSidebar
          slides={snapshot.slides}
          activeSlideId={activeSlide.id}
          theme={snapshot.theme}
          onSelectSlide={(id) => {
            setActiveSlideId(id)
            setSelectedElementId(null)
          }}
          onDuplicateSlide={handleDuplicateSlide}
          onRequestDeleteSlide={setDeleteSlideTarget}
          onReorderSlides={handleReorderSlides}
          onAddSlide={handleAddSlide}
        />

        <main className="flex flex-1 items-center justify-center overflow-auto bg-[#F3F0FA] p-4 sm:p-8">
          <SlideCanvas
            slide={activeSlide}
            theme={snapshot.theme}
            selectedElementId={selectedElementId}
            onSelectElement={setSelectedElementId}
            onUpdateSlide={updateActiveSlide}
            onUpdateElement={updateElement}
            onDeleteElement={deleteElement}
          />
        </main>

        <PropertiesInspector
          slide={activeSlide}
          theme={snapshot.theme}
          selectedElement={selectedElement}
          onUpdateSlide={updateActiveSlide}
          onUpdateTheme={(nextTheme) => applyEdit((prev) => ({ ...prev, theme: nextTheme }))}
          onUpdateElement={updateElement}
          onDeleteElement={deleteElement}
          onOpenReplaceImage={() => {
            if (selectedElement?.type === 'image') {
              setReplaceImageTargetId(selectedElement.id)
              setImageModalOpen(true)
            }
          }}
        />

        <AIAssistantPanel
          isOpen={assistantOpen}
          token={token}
          projectId={projectId}
          presentationTitle={snapshot.title}
          themeName={snapshot.theme.name}
          slides={snapshot.slides}
          activeSlide={activeSlide}
          onClose={() => setAssistantOpen(false)}
          onApplyChange={handleApplyAssistantChange}
          onUnauthorized={onUnauthorized}
        />
      </div>

      <ImageInsertModal
        isOpen={imageModalOpen}
        title={replaceImageTargetId ? 'Replace Image' : 'Insert Image'}
        onClose={() => {
          setImageModalOpen(false)
          setReplaceImageTargetId(null)
        }}
        onInsert={(src, alt) => {
          if (replaceImageTargetId) {
            updateElement(replaceImageTargetId, { src, alt })
          } else {
            insertElement(createDefaultImageElement(src, alt))
          }
        }}
      />

      <DeleteSlideModal
        slide={deleteSlideTarget}
        onClose={() => setDeleteSlideTarget(null)}
        onConfirm={handleDeleteSlideConfirm}
      />

      <ExportCenterModal
        isOpen={exportModalOpen}
        presentationTitle={snapshot.title}
        slideCount={snapshot.slides.length}
        onClose={() => setExportModalOpen(false)}
        onExport={handleExportPresentation}
      />
    </div>
  )
}
