import { BarChart3, RefreshCw, Workflow as WorkflowIcon } from 'lucide-react'
import { useEffect, useState } from 'react'
import { DashboardLayout } from '../components/dashboard/DashboardLayout'
import { useAuth } from '../context/AuthContext'
import { createWorkflow, executeWorkflow, fetchUsage, fetchWorkflows } from '../services/api'
import type { UsageSummary, Workflow, WorkflowStep } from '../types/product'

export function ProductPage() {
  const { token } = useAuth()
  const [tab, setTab] = useState<'usage' | 'workflows'>('usage')
  const [usage, setUsage] = useState<UsageSummary | null>(null)
  const [workflows, setWorkflows] = useState<Workflow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [creating, setCreating] = useState(false)
  const [executingId, setExecutingId] = useState<string | null>(null)

  async function load() {
    if (!token) return
    setLoading(true)
    setError(null)
    try {
      const [usageData, workflowData] = await Promise.all([
        fetchUsage(token),
        fetchWorkflows(token),
      ])
      setUsage(usageData)
      setWorkflows(workflowData.items)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load workspace settings.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [token])

  async function handleCreateWorkflow() {
    if (!token || creating) return
    setCreating(true)
    setError(null)
    const steps: WorkflowStep[] = [
      { type: 'generate_presentation', name: 'Generate presentation', config: {} },
      { type: 'generate_report', name: 'Generate report', config: {} },
    ]
    try {
      const workflow = await createWorkflow(token, {
        name: 'Presentation + Report',
        description: 'Reusable workflow for generating a deck and report.',
        steps,
      })
      setWorkflows((current) => [workflow, ...current])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to create workflow.')
    } finally {
      setCreating(false)
    }
  }

  async function handleExecute(workflowId: string) {
    if (!token || executingId) return
    setExecutingId(workflowId)
    setError(null)
    try {
      await executeWorkflow(token, workflowId)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to execute workflow.')
    } finally {
      setExecutingId(null)
    }
  }

  return (
    <DashboardLayout title="Usage & Workflows">
      <div className="mb-6 flex gap-2 rounded-2xl border border-purple-100 bg-white p-2">
        <button onClick={() => setTab('usage')} className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold ${tab === 'usage' ? 'bg-purple-600 text-white' : 'text-slate-600'}`}>
          <BarChart3 className="h-4 w-4" /> Usage
        </button>
        <button onClick={() => setTab('workflows')} className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-semibold ${tab === 'workflows' ? 'bg-purple-600 text-white' : 'text-slate-600'}`}>
          <WorkflowIcon className="h-4 w-4" /> Workflows
        </button>
      </div>

      {error && <div role="alert" className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</div>}
      {loading ? (
        <div className="rounded-2xl border border-purple-100 bg-white p-8 text-sm text-slate-500">Loading...</div>
      ) : tab === 'usage' ? (
        <section className="grid gap-4 md:grid-cols-2">
          <div className="rounded-2xl border border-purple-100 bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Current month</p>
            <p className="mt-2 text-3xl font-bold text-slate-900">{usage?.current_month_operations ?? 0}</p>
            <p className="mt-1 text-sm text-slate-500">AI and export operations</p>
          </div>
          <div className="rounded-2xl border border-purple-100 bg-white p-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">AI allowance</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">
              {usage?.remaining_ai_allowance === null ? 'Unlimited demo usage' : `${usage?.remaining_ai_allowance ?? 0} remaining`}
            </p>
            <p className="mt-1 text-sm text-slate-500">Gemini quota errors remain provider-reported and manual editing stays available.</p>
          </div>
          <div className="rounded-2xl border border-purple-100 bg-white p-5 md:col-span-2">
            <h2 className="font-bold text-slate-900">Usage by operation</h2>
            <div className="mt-4 grid gap-2 sm:grid-cols-2">
              {Object.entries(usage?.by_category ?? {}).map(([name, count]) => (
                <div key={name} className="flex justify-between rounded-xl bg-[#FAF9FF] px-4 py-3 text-sm">
                  <span className="text-slate-600">{name}</span><strong>{count}</strong>
                </div>
              ))}
              {Object.keys(usage?.by_category ?? {}).length === 0 && <p className="text-sm text-slate-500">No usage recorded yet.</p>}
            </div>
          </div>
        </section>
      ) : (
        <section className="rounded-2xl border border-purple-100 bg-white p-5">
          <div className="flex items-center justify-between">
            <div><h2 className="font-bold text-slate-900">Reusable workflows</h2><p className="text-sm text-slate-500">Run the existing PPTato capabilities in sequence.</p></div>
            <button onClick={() => void handleCreateWorkflow()} disabled={creating} className="rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">
              {creating ? 'Creating...' : 'Create workflow'}
            </button>
          </div>
          <div className="mt-4 space-y-3">
            {workflows.map((workflow) => (
              <div key={workflow.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-purple-100 p-4">
                <div><p className="font-semibold text-slate-900">{workflow.name}</p><p className="text-xs text-slate-500">{workflow.steps.length} steps</p></div>
                <button onClick={() => void handleExecute(workflow.id)} disabled={executingId === workflow.id} className="inline-flex items-center gap-2 rounded-lg border border-purple-200 px-3 py-2 text-xs font-semibold text-purple-700 disabled:opacity-60">
                  <RefreshCw className={`h-3.5 w-3.5 ${executingId === workflow.id ? 'animate-spin' : ''}`} />
                  {executingId === workflow.id ? 'Running...' : 'Run'}
                </button>
              </div>
            ))}
            {workflows.length === 0 && <p className="rounded-xl bg-[#FAF9FF] p-4 text-sm text-slate-500">No workflows yet. Create a reusable workflow to get started.</p>}
          </div>
        </section>
      )}
    </DashboardLayout>
  )
}
