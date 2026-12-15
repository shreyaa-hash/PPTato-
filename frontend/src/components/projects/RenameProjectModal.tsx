import { Loader2, X } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import type { Project } from '../../types/project'

interface RenameProjectModalProps {
  project: Project | null
  onClose: () => void
  onSubmit: (projectId: string, newTitle: string) => Promise<void>
}

export function RenameProjectModal({ project, onClose, onSubmit }: RenameProjectModalProps) {
  const [title, setTitle] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isSaving, setIsSaving] = useState(false)

  useEffect(() => {
    if (project) {
      setTitle(project.title)
      setError(null)
      setIsSaving(false)
    }
  }, [project])

  useEffect(() => {
    if (!project) return
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !isSaving) {
        onClose()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [project, isSaving, onClose])

  if (!project) return null

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!project) return

    const trimmed = title.trim()
    if (!trimmed) {
      setError('Project title cannot be empty.')
      return
    }
    if (trimmed.length > 120) {
      setError('Project title must be 120 characters or fewer.')
      return
    }

    setError(null)
    setIsSaving(true)
    try {
      await onSubmit(project.id, trimmed)
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to rename project.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="rename-project-title"
    >
      <div className="w-full max-w-md rounded-2xl border border-purple-100 bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h2 id="rename-project-title" className="text-lg font-bold text-slate-900">
            Rename presentation
          </h2>
          <button
            type="button"
            onClick={onClose}
            disabled={isSaving}
            aria-label="Close rename modal"
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-purple-50 hover:text-slate-600 disabled:opacity-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={(e) => void handleSubmit(e)} className="mt-4 space-y-4">
          <div>
            <label htmlFor="project-title-input" className="block text-sm font-medium text-slate-700">
              Presentation title
            </label>
            <input
              id="project-title-input"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={120}
              autoFocus
              disabled={isSaving}
              className="mt-1.5 w-full rounded-xl border border-purple-200 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-100 disabled:bg-slate-50"
            />
            {error && <p className="mt-1.5 text-xs font-medium text-rose-600">{error}</p>}
          </div>

          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={isSaving}
              className="rounded-xl border border-purple-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-purple-50 disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSaving}
              className="inline-flex items-center gap-2 rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:opacity-60"
            >
              {isSaving && <Loader2 className="h-4 w-4 animate-spin" />}
              <span>{isSaving ? 'Saving...' : 'Save title'}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
