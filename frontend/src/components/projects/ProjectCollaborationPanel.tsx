import { useEffect, useState } from 'react'
import {
  createComment,
  fetchActivity,
  fetchCollaborators,
  fetchComments,
  fetchFlowSyncRuns,
  inviteCollaborator,
  removeCollaborator,
  resolveComment,
  createFlowSyncRun,
  approveFlowSync,
  applyFlowSync,
  rollbackFlowSync,
} from '../../services/api'
import type { ActivityItem, Collaborator, CollaboratorRole, CommentItem, FlowSyncRun } from '../../types/product'

export function ProjectCollaborationPanel({
  token,
  projectId,
  canManage,
  documents,
}: {
  token: string
  projectId: string
  canManage: boolean
  documents: Array<{ id: string; original_filename: string }>
}) {
  const [tab, setTab] = useState<'collaborators' | 'comments' | 'activity' | 'flowsync'>('collaborators')
  const [collaborators, setCollaborators] = useState<Collaborator[]>([])
  const [comments, setComments] = useState<CommentItem[]>([])
  const [activity, setActivity] = useState<ActivityItem[]>([])
  const [flowRuns, setFlowRuns] = useState<FlowSyncRun[]>([])
  const [selectedDocument, setSelectedDocument] = useState('')
  const [email, setEmail] = useState('')
  const [role, setRole] = useState<CollaboratorRole>('viewer')
  const [comment, setComment] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    setError(null)
    try {
      const [collaboratorData, commentData, activityData, flowData] = await Promise.all([
        fetchCollaborators(token, projectId),
        fetchComments(token, projectId),
        fetchActivity(token, projectId),
        fetchFlowSyncRuns(token, projectId),
      ])
      setCollaborators(collaboratorData.items)
      setComments(commentData.items)
      setActivity(activityData.items)
      setFlowRuns(flowData.items)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load collaboration.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [token, projectId])

  async function handleInvite() {
    if (!email.trim()) return
    try {
      await inviteCollaborator(token, projectId, email, role)
      setEmail('')
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to invite collaborator.')
    }
  }

  async function handleComment() {
    if (!comment.trim()) return
    try {
      await createComment(token, projectId, comment)
      setComment('')
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to add comment.')
    }
  }

  return (
    <section className="rounded-2xl border border-purple-100 bg-white p-5">
      <div className="flex gap-2 border-b border-purple-100 pb-3">
        {(['collaborators', 'comments', 'activity', 'flowsync'] as const).map((name) => (
          <button key={name} onClick={() => setTab(name)} className={`rounded-lg px-3 py-2 text-xs font-semibold capitalize ${tab === name ? 'bg-purple-600 text-white' : 'text-slate-600'}`}>
            {name}
          </button>
        ))}
      </div>
      {error && <p role="alert" className="mt-3 rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">{error}</p>}
      {loading ? (
        <p className="mt-4 text-sm text-slate-500">Loading...</p>
      ) : tab === 'collaborators' ? (
        <div className="mt-4 space-y-3">
          {canManage && (
            <div className="flex flex-wrap gap-2">
              <input value={email} onChange={(event) => setEmail(event.target.value)} placeholder="Registered user email" className="min-w-48 flex-1 rounded-lg border border-purple-100 px-3 py-2 text-sm" />
              <select value={role} onChange={(event) => setRole(event.target.value as CollaboratorRole)} className="rounded-lg border border-purple-100 px-3 py-2 text-sm">
                <option value="viewer">Viewer</option><option value="editor">Editor</option>
              </select>
              <button onClick={() => void handleInvite()} className="rounded-lg bg-purple-600 px-3 py-2 text-sm font-semibold text-white">Invite</button>
            </div>
          )}
          {collaborators.map((item) => (
            <div key={item.id} className="flex items-center justify-between rounded-xl bg-[#FAF9FF] px-3 py-2.5">
              <div><p className="text-sm font-semibold text-slate-800">{item.name}</p><p className="text-xs text-slate-500">{item.email}</p></div>
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-purple-100 px-2 py-1 text-xs font-semibold text-purple-700">{item.role}</span>
                {canManage && <button onClick={() => void removeCollaborator(token, projectId, item.user_id).then(load)} className="text-xs font-semibold text-rose-600">Remove</button>}
              </div>
            </div>
          ))}
          {collaborators.length === 0 && <p className="text-sm text-slate-500">No collaborators yet.</p>}
        </div>
      ) : tab === 'comments' ? (
        <div className="mt-4 space-y-3">
          <div className="flex gap-2"><input value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Add project feedback..." className="flex-1 rounded-lg border border-purple-100 px-3 py-2 text-sm" /><button onClick={() => void handleComment()} className="rounded-lg bg-purple-600 px-3 py-2 text-sm font-semibold text-white">Comment</button></div>
          {comments.map((item) => (
            <div key={item.id} className="rounded-xl border border-purple-100 p-3">
              <div className="flex justify-between gap-3"><p className="text-sm font-semibold">{item.author_name}</p><button onClick={() => void resolveComment(token, projectId, item.id, !item.resolved).then(load)} className="text-xs text-purple-700">{item.resolved ? 'Reopen' : 'Resolve'}</button></div>
              <p className="mt-1 text-sm text-slate-600">{item.content}</p>
              {item.resolved && <p className="mt-2 text-xs font-semibold text-emerald-700">Resolved</p>}
            </div>
          ))}
          {comments.length === 0 && <p className="text-sm text-slate-500">No comments yet.</p>}
        </div>
      ) : tab === 'activity' ? (
        <div className="mt-4 space-y-2">
          {activity.map((item) => <div key={item.id} className="rounded-xl bg-[#FAF9FF] px-3 py-2.5"><p className="text-sm font-semibold text-slate-700">{item.action.replaceAll('_', ' ')}</p><p className="text-xs text-slate-500">{item.actor_name}</p></div>)}
          {activity.length === 0 && <p className="text-sm text-slate-500">No activity yet.</p>}
        </div>
      ) : (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap gap-2">
            <select value={selectedDocument} onChange={(event) => setSelectedDocument(event.target.value)} className="min-w-48 flex-1 rounded-lg border border-purple-100 px-3 py-2 text-sm">
              <option value="">Select source document</option>
              {documents.map((doc) => <option key={doc.id} value={doc.id}>{doc.original_filename}</option>)}
            </select>
            <button
              disabled={!selectedDocument}
              onClick={() => void createFlowSyncRun(token, projectId, selectedDocument).then(load)}
              className="rounded-lg bg-purple-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50"
            >
              Analyze changes
            </button>
          </div>
          {flowRuns.map((run) => (
            <div key={run.id} className="rounded-xl border border-purple-100 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div><p className="text-sm font-semibold text-slate-800">Source v{run.from_version} → v{run.to_version}</p><p className="text-xs capitalize text-slate-500">{run.status}</p></div>
                {run.status === 'pending' && <button onClick={() => void approveFlowSync(token, projectId, run.id).then(load)} className="rounded-lg border border-purple-200 px-3 py-1.5 text-xs font-semibold text-purple-700">Approve</button>}
                {run.status === 'approved' && <button onClick={() => void applyFlowSync(token, projectId, run.id).then(load)} className="rounded-lg bg-purple-600 px-3 py-1.5 text-xs font-semibold text-white">Apply</button>}
                {run.status === 'completed' && <button onClick={() => void rollbackFlowSync(token, projectId, run.id).then(load)} className="rounded-lg border border-amber-200 px-3 py-1.5 text-xs font-semibold text-amber-700">Rollback</button>}
              </div>
              <div className="mt-2 space-y-1">
                {run.impact_analysis.map((item) => <p key={`${item.target_type}-${item.target_id}`} className="text-xs text-slate-600">{item.label}: {item.before} → {item.after} ({item.confidence})</p>)}
              </div>
            </div>
          ))}
          {flowRuns.length === 0 && <p className="text-sm text-slate-500">No synchronization runs yet.</p>}
        </div>
      )}
    </section>
  )
}
