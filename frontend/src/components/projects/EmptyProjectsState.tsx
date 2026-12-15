import { Loader2, Plus } from 'lucide-react'
import { PotatoMascot } from '../PotatoMascot'

interface EmptyProjectsStateProps {
  onCreate: () => void
  isCreating: boolean
}

export function EmptyProjectsState({ onCreate, isCreating }: EmptyProjectsStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-3xl border border-dashed border-purple-200 bg-white px-6 py-14 text-center">
      <div className="rounded-3xl bg-[#F5F3FF] p-4">
        <PotatoMascot className="h-20 w-20" mood="presenting" />
      </div>
      <h3 className="mt-5 text-lg font-bold text-slate-900">No presentations yet</h3>
      <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-500">
        Your workspace is ready! Create your first presentation project to start organizing your
        decks.
      </p>
      <button
        type="button"
        onClick={onCreate}
        disabled={isCreating}
        className="mt-6 inline-flex items-center gap-2 rounded-xl bg-purple-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isCreating ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : (
          <Plus className="h-4 w-4" />
        )}
        <span>{isCreating ? 'Creating presentation...' : 'Create Presentation'}</span>
      </button>
    </div>
  )
}
