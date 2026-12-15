import { CheckCircle2, Loader2, Plus, RefreshCw, X } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { DashboardLayout } from '../components/dashboard/DashboardLayout'
import { PotatoMascot } from '../components/PotatoMascot'
import { DeleteProjectModal } from '../components/projects/DeleteProjectModal'
import { EmptyProjectsState } from '../components/projects/EmptyProjectsState'
import { ProjectCard } from '../components/projects/ProjectCard'
import { RenameProjectModal } from '../components/projects/RenameProjectModal'
import { useAuth } from '../context/AuthContext'
import {
  ApiError,
  createProject,
  deleteProject,
  duplicateProject,
  fetchProjects,
  updateProject,
} from '../services/api'
import type { Project } from '../types/project'

export function DashboardPage() {
  const { user, token, logout } = useAuth()
  const navigate = useNavigate()

  const [projects, setProjects] = useState<Project[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [isCreating, setIsCreating] = useState(false)
  const [duplicatingId, setDuplicatingId] = useState<string | null>(null)

  const [loadError, setLoadError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [successBanner, setSuccessBanner] = useState<string | null>(null)

  const [renameTarget, setRenameTarget] = useState<Project | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<Project | null>(null)

  const handleUnauthorized = useCallback(
    async (err: unknown): Promise<boolean> => {
      if (err instanceof ApiError && err.status === 401) {
        await logout()
        navigate('/login', { replace: true })
        return true
      }
      return false
    },
    [logout, navigate],
  )

  const loadProjects = useCallback(async () => {
    if (!token) return
    setIsLoading(true)
    setLoadError(null)
    try {
      const response = await fetchProjects(token)
      setProjects(response.items)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setLoadError(err instanceof Error ? err.message : 'Unable to load your projects.')
    } finally {
      setIsLoading(false)
    }
  }, [token, handleUnauthorized])

  useEffect(() => {
    void loadProjects()
  }, [loadProjects])

  async function handleCreateProject() {
    if (!token || isCreating) return
    setIsCreating(true)
    setActionError(null)
    setSuccessBanner(null)
    try {
      const created = await createProject(token, { title: 'Untitled Presentation' })
      navigate(`/projects/${created.id}`)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setActionError(err instanceof Error ? err.message : 'Unable to create presentation.')
    } finally {
      setIsCreating(false)
    }
  }

  async function handleRenameSubmit(projectId: string, newTitle: string) {
    if (!token) return
    setActionError(null)
    setSuccessBanner(null)
    try {
      await updateProject(token, projectId, { title: newTitle })
      await loadProjects()
      setSuccessBanner(`Renamed presentation to "${newTitle}".`)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      throw err
    }
  }

  async function handleDuplicate(project: Project) {
    if (!token || duplicatingId) return
    setDuplicatingId(project.id)
    setActionError(null)
    setSuccessBanner(null)
    try {
      const copy = await duplicateProject(token, project.id)
      await loadProjects()
      setSuccessBanner(`Created "${copy.title}".`)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setActionError(err instanceof Error ? err.message : 'Unable to duplicate project.')
    } finally {
      setDuplicatingId(null)
    }
  }

  async function handleDeleteConfirm(projectId: string) {
    if (!token) return
    setActionError(null)
    setSuccessBanner(null)
    try {
      await deleteProject(token, projectId)
      await loadProjects()
      setSuccessBanner('Presentation deleted.')
    } catch (err) {
      if (await handleUnauthorized(err)) return
      throw err
    }
  }

  const firstName = user?.name?.split(' ')[0] || 'there'

  return (
    <DashboardLayout
      title="Dashboard"
      onCreateProject={() => void handleCreateProject()}
      isCreating={isCreating}
    >
      {/* Welcome Banner */}
      <section className="rounded-3xl border border-purple-100 bg-white p-6 shadow-xs sm:p-8">
        <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
          <div className="flex items-center gap-4">
            <div className="hidden rounded-2xl bg-[#F5F3FF] p-2.5 sm:block">
              <PotatoMascot className="h-14 w-14" mood="presenting" />
            </div>
            <div>
              <span className="inline-flex items-center rounded-full bg-purple-50 px-3 py-1 text-xs font-semibold text-purple-700 ring-1 ring-purple-200/80">
                Ideas in. Magic out.
              </span>
              <h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
                Welcome back, {firstName}!
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                Create a new presentation draft or pick up where you left off.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => void handleCreateProject()}
            disabled={isCreating}
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-purple-600 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isCreating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Plus className="h-4 w-4" />
            )}
            <span>{isCreating ? 'Creating...' : 'Create Presentation'}</span>
          </button>
        </div>
      </section>

      {/* Feedback Banners */}
      {successBanner && (
        <div
          role="status"
          className="mt-6 flex items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800 sm:text-sm"
        >
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
            <span>{successBanner}</span>
          </div>
          <button
            type="button"
            onClick={() => setSuccessBanner(null)}
            aria-label="Dismiss notification"
            className="rounded-md p-1 text-emerald-700 hover:bg-emerald-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {actionError && (
        <div
          role="alert"
          className="mt-6 flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700 sm:text-sm"
        >
          <span>{actionError}</span>
          <button
            type="button"
            onClick={() => setActionError(null)}
            aria-label="Dismiss error"
            className="rounded-md p-1 text-rose-700 hover:bg-rose-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Recent Projects Section */}
      <section className="mt-8">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-lg font-bold text-slate-900">Recent Projects</h3>
            <p className="text-xs text-slate-500">
              {isLoading
                ? 'Loading your presentations...'
                : `${projects.length} ${projects.length === 1 ? 'presentation' : 'presentations'}`}
            </p>
          </div>

          <button
            type="button"
            onClick={() => void loadProjects()}
            disabled={isLoading}
            className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-purple-50 disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>

        {isLoading ? (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-64 animate-pulse rounded-2xl border border-purple-100 bg-white p-5"
              >
                <div className="aspect-[16/9] rounded-xl bg-purple-50" />
                <div className="mt-4 h-4 w-2/3 rounded bg-purple-100" />
                <div className="mt-2 h-3 w-1/3 rounded bg-slate-100" />
              </div>
            ))}
          </div>
        ) : loadError ? (
          <div className="rounded-2xl border border-rose-200 bg-white p-8 text-center">
            <p className="text-sm font-semibold text-rose-700">{loadError}</p>
            <button
              type="button"
              onClick={() => void loadProjects()}
              className="mt-4 rounded-xl bg-purple-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-purple-700"
            >
              Try again
            </button>
          </div>
        ) : projects.length === 0 ? (
          <EmptyProjectsState
            onCreate={() => void handleCreateProject()}
            isCreating={isCreating}
          />
        ) : (
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((project) => (
              <ProjectCard
                key={project.id}
                project={project}
                isDuplicating={duplicatingId === project.id}
                onRename={setRenameTarget}
                onDuplicate={(item) => void handleDuplicate(item)}
                onDelete={setDeleteTarget}
              />
            ))}
          </div>
        )}
      </section>

      <RenameProjectModal
        project={renameTarget}
        onClose={() => setRenameTarget(null)}
        onSubmit={handleRenameSubmit}
      />

      <DeleteProjectModal
        project={deleteTarget}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDeleteConfirm}
      />
    </DashboardLayout>
  )
}
