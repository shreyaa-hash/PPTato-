import { Copy, ExternalLink, FileSliders, Loader2, Pencil, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Project } from '../../types/project'
import { formatUpdatedAt } from '../../utils/formatDate'

interface ProjectCardProps {
  project: Project
  isDuplicating: boolean
  onRename: (project: Project) => void
  onDuplicate: (project: Project) => void
  onDelete: (project: Project) => void
}

export function ProjectCard({
  project,
  isDuplicating,
  onRename,
  onDuplicate,
  onDelete,
}: ProjectCardProps) {
  return (
    <article className="pptato-card-hover group flex flex-col justify-between rounded-xl border border-app-border bg-white p-4 shadow-xs transition hover:border-purple-300">
      <div>
        {/* Minimal slide thumbnail preview */}
        <Link
          to={`/projects/${project.id}`}
          className="flex aspect-[16/9] flex-col justify-between rounded-[10px] border border-app-border bg-lavender p-4 transition group-hover:border-purple-300"
        >
          <div className="flex items-center justify-between">
            <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold capitalize text-purple-700 ring-1 ring-purple-200/80">
              {project.status}
            </span>
            <FileSliders className="h-4 w-4 text-purple-500" />
          </div>

          <div>
            <div className="h-2 w-2/3 rounded-full bg-purple-200/80" />
            <div className="mt-2 h-2 w-1/2 rounded-full bg-purple-200/50" />
          </div>
        </Link>

        <div className="mt-4">
          <Link
            to={`/projects/${project.id}`}
            className="line-clamp-1 text-base font-semibold text-slate-900 transition hover:text-purple-700"
            title={project.title}
          >
            {project.title}
          </Link>
          <p
            className="mt-1 text-xs text-slate-500"
            title={new Date(project.updated_at).toLocaleString()}
          >
            {formatUpdatedAt(project.updated_at)}
          </p>
        </div>
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-purple-50 pt-3.5">
        <Link
          to={`/projects/${project.id}`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-purple-700 transition hover:text-purple-800"
        >
          <span>Open</span>
          <ExternalLink className="h-3.5 w-3.5" />
        </Link>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => onRename(project)}
            title="Rename project"
            aria-label={`Rename ${project.title}`}
            className="rounded-lg p-2 text-slate-500 transition hover:bg-purple-50 hover:text-purple-700"
          >
            <Pencil className="h-4 w-4" />
          </button>

          <button
            type="button"
            onClick={() => onDuplicate(project)}
            disabled={isDuplicating}
            title="Duplicate project"
            aria-label={`Duplicate ${project.title}`}
            className="rounded-lg p-2 text-slate-500 transition hover:bg-purple-50 hover:text-purple-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isDuplicating ? (
              <Loader2 className="h-4 w-4 animate-spin text-purple-600" />
            ) : (
              <Copy className="h-4 w-4" />
            )}
          </button>

          <button
            type="button"
            onClick={() => onDelete(project)}
            title="Delete project"
            aria-label={`Delete ${project.title}`}
            className="rounded-lg p-2 text-slate-500 transition hover:bg-rose-50 hover:text-rose-600"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>
    </article>
  )
}
