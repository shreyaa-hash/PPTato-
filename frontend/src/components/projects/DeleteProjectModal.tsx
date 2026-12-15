import { AlertTriangle, Loader2, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { Project } from '../../types/project'

interface DeleteProjectModalProps {
  project: Project | null
  onClose: () => void
  onConfirm: (projectId: string) => Promise<void>
}

export function DeleteProjectModal({ project, onClose, onConfirm }: DeleteProjectModalProps) {
  const [error, setError] = useState<string | null>(null)
  const [isDeleting, setIsDeleting] = useState(false)

  useEffect(() => {
    if (project) {
      setError(null)
      setIsDeleting(false)
    }
  }, [project])

  useEffect(() => {
    if (!project) return
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !isDeleting) {
        onClose()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [project, isDeleting, onClose])

  if (!project) return null

  async function handleDelete() {
    if (!project) return
    setError(null)
    setIsDeleting(true)
    try {
      await onConfirm(project.id)
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to delete project.')
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="delete-project-title"
    >
      <div className="w-full max-w-md rounded-2xl border border-purple-100 bg-white p-6 shadow-xl">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-rose-50 text-rose-600">
              <AlertTriangle className="h-5 w-5" />
            </div>
            <div>
              <h2 id="delete-project-title" className="text-lg font-bold text-slate-900">
                Delete presentation?
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">This action cannot be undone.</p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            disabled={isDeleting}
            aria-label="Close delete confirmation"
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-purple-50 hover:text-slate-600 disabled:opacity-50"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <p className="mt-4 text-sm text-slate-600">
          Are you sure you want to permanently delete{' '}
          <span className="font-semibold text-slate-900">&ldquo;{project.title}&rdquo;</span>?
        </p>

        {error && (
          <p className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
            {error}
          </p>
        )}

        <div className="mt-6 flex justify-end gap-2.5">
          <button
            type="button"
            onClick={onClose}
            disabled={isDeleting}
            className="rounded-xl border border-purple-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-purple-50 disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={() => void handleDelete()}
            disabled={isDeleting}
            className="inline-flex items-center gap-2 rounded-xl bg-rose-600 px-4 py-2 text-sm font-semibold text-white shadow-sm transition hover:bg-rose-700 disabled:opacity-60"
          >
            {isDeleting && <Loader2 className="h-4 w-4 animate-spin" />}
            <span>{isDeleting ? 'Deleting...' : 'Delete'}</span>
          </button>
        </div>
      </div>
    </div>
  )
}
