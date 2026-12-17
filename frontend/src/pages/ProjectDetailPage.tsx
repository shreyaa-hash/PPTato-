import {
  AlertCircle,
  ArrowLeft,
  Calendar,
  CheckCircle2,
  Clock,
  Loader2,
  Pencil,
  SlidersHorizontal,
  Sparkles,
  X,
} from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { DashboardLayout } from '../components/dashboard/DashboardLayout'
import { DeliverableStudio } from '../components/deliverables/DeliverableStudio'
import { AIInsightModal } from '../components/documents/AIInsightModal'
import { DocumentContentModal } from '../components/documents/DocumentContentModal'
import { DocumentListSection } from '../components/documents/DocumentListSection'
import { DocumentUploadZone } from '../components/documents/DocumentUploadZone'
import { PresentationEditor } from '../components/editor/PresentationEditor'
import { PresentationGeneratorForm } from '../components/presentation/PresentationGeneratorForm'
import { PresentationPreview } from '../components/presentation/PresentationPreview'
import { RenameProjectModal } from '../components/projects/RenameProjectModal'
import { ProjectCollaborationPanel } from '../components/projects/ProjectCollaborationPanel'
import { useAuth } from '../context/AuthContext'
import {
  analyzeDocument,
  ApiError,
  deleteProjectDocument,
  fetchAIStatus,
  fetchDocumentContent,
  fetchPresentation,
  fetchProjectById,
  fetchProjectDocuments,
  generatePresentation,
  regeneratePresentation,
  summarizeDocument,
  updateProject,
  uploadProjectDocument,
} from '../services/api'
import type {
  AIAnalysisResponse,
  AIProviderStatus,
  AISummaryResponse,
  DocumentContentResponse,
  ProjectDocument,
} from '../types/document'
import type { GeneratePresentationPayload, Presentation } from '../types/presentation'
import type { Project } from '../types/project'
import { formatUpdatedAt } from '../utils/formatDate'

export function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>()
  const { user, token, logout } = useAuth()
  const navigate = useNavigate()

  const [project, setProject] = useState<Project | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [renameOpen, setRenameOpen] = useState(false)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)

  // Documents state
  const [documents, setDocuments] = useState<ProjectDocument[]>([])
  const [docsLoading, setDocsLoading] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [deletingDocId, setDeletingDocId] = useState<string | null>(null)

  // Extracted text modal state
  const [contentModalOpen, setContentModalOpen] = useState(false)
  const [contentLoading, setContentLoading] = useState(false)
  const [contentError, setContentError] = useState<string | null>(null)
  const [activeContent, setActiveContent] = useState<DocumentContentResponse | null>(null)

  // AI state
  const [aiStatus, setAiStatus] = useState<AIProviderStatus | null>(null)
  const [activeAiDocId, setActiveAiDocId] = useState<string | null>(null)
  const [activeAiMode, setActiveAiMode] = useState<'summary' | 'analysis' | null>(null)
  const [aiError, setAiError] = useState<string | null>(null)
  const [summaryResult, setSummaryResult] = useState<AISummaryResponse | null>(null)
  const [analysisResult, setAnalysisResult] = useState<AIAnalysisResponse | null>(null)

  // Presentation generation, preview & studio editor state
  const [presentation, setPresentation] = useState<Presentation | null>(null)
  const [editorOpen, setEditorOpen] = useState(false)
  const [showGeneratorForm, setShowGeneratorForm] = useState(false)
  const [isGenerating, setIsGenerating] = useState(false)
  const [isRegenerating, setIsRegenerating] = useState(false)
  const [generationError, setGenerationError] = useState<string | null>(null)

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

  const loadWorkspaceData = useCallback(async () => {
    if (!token || !projectId) return
    setIsLoading(true)
    setDocsLoading(true)
    setError(null)
    try {
      const [projectData, docsData, aiStatusData, presentationData] = await Promise.all([
        fetchProjectById(token, projectId),
        fetchProjectDocuments(token, projectId),
        fetchAIStatus(token).catch(() => null),
        fetchPresentation(token, projectId).catch(() => null),
      ])
      setProject(projectData)
      setDocuments(docsData.items)
      setAiStatus(aiStatusData)
      setPresentation(presentationData)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setError(err instanceof Error ? err.message : 'Unable to load this presentation.')
    } finally {
      setIsLoading(false)
      setDocsLoading(false)
    }
  }, [token, projectId, handleUnauthorized])

  useEffect(() => {
    void loadWorkspaceData()
  }, [loadWorkspaceData])

  async function handleRename(id: string, newTitle: string) {
    if (!token) return
    try {
      const updated = await updateProject(token, id, { title: newTitle })
      setProject(updated)
      setSuccessMessage(`Renamed presentation to "${updated.title}".`)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      throw err
    }
  }

  async function handleFileUpload(file: File) {
    if (!token || !projectId || isUploading) return
    setSelectedFile(file)
    setIsUploading(true)
    setUploadProgress(0)
    setUploadError(null)
    setSuccessMessage(null)

    try {
      const created = await uploadProjectDocument(token, projectId, file, setUploadProgress)
      setDocuments((prev) => [created, ...prev])
      setSuccessMessage(
        `Uploaded "${created.original_filename}" (${created.extraction_status}).`,
      )
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setUploadError(err instanceof Error ? err.message : 'Unable to upload document.')
    } finally {
      setIsUploading(false)
      setSelectedFile(null)
      setUploadProgress(0)
    }
  }

  async function handleViewText(doc: ProjectDocument) {
    if (!token || !projectId) return
    setContentModalOpen(true)
    setContentLoading(true)
    setContentError(null)
    setActiveContent(null)

    try {
      const content = await fetchDocumentContent(token, projectId, doc.id)
      setActiveContent(content)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setContentError(err instanceof Error ? err.message : 'Unable to load extracted text.')
    } finally {
      setContentLoading(false)
    }
  }

  async function handleDeleteDocument(doc: ProjectDocument) {
    if (!token || !projectId || deletingDocId) return
    setDeletingDocId(doc.id)
    setUploadError(null)
    setSuccessMessage(null)

    try {
      await deleteProjectDocument(token, projectId, doc.id)
      setDocuments((prev) => prev.filter((item) => item.id !== doc.id))
      setSuccessMessage(`Deleted "${doc.original_filename}".`)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setUploadError(err instanceof Error ? err.message : 'Unable to delete document.')
    } finally {
      setDeletingDocId(null)
    }
  }

  async function handleSummarize(doc: ProjectDocument) {
    if (!token || !projectId || activeAiDocId) return
    setActiveAiDocId(doc.id)
    setActiveAiMode('summary')
    setAiError(null)
    try {
      const result = await summarizeDocument(token, projectId, doc.id)
      setSummaryResult(result)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setAiError(err instanceof Error ? err.message : 'AI summarization failed.')
    } finally {
      setActiveAiDocId(null)
      setActiveAiMode(null)
    }
  }

  async function handleAnalyze(doc: ProjectDocument) {
    if (!token || !projectId || activeAiDocId) return
    setActiveAiDocId(doc.id)
    setActiveAiMode('analysis')
    setAiError(null)
    try {
      const result = await analyzeDocument(token, projectId, doc.id)
      setAnalysisResult(result)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setAiError(err instanceof Error ? err.message : 'AI content analysis failed.')
    } finally {
      setActiveAiDocId(null)
      setActiveAiMode(null)
    }
  }

  async function handleGeneratePresentation(payload: GeneratePresentationPayload) {
    if (!token || !projectId || isGenerating) return
    setIsGenerating(true)
    setGenerationError(null)
    setSuccessMessage(null)

    try {
      const generated = await generatePresentation(token, projectId, payload)
      setPresentation(generated)
      setShowGeneratorForm(false)
      setEditorOpen(true)
      setProject((prev) =>
        prev ? { ...prev, status: 'ready', updated_at: generated.updated_at } : prev,
      )
      setSuccessMessage(`Generated "${generated.title}" (${generated.slides.length} slides).`)
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setGenerationError(err instanceof Error ? err.message : 'Unable to generate presentation.')
    } finally {
      setIsGenerating(false)
    }
  }

  async function handleRegeneratePresentation() {
    if (!token || !projectId || isRegenerating) return
    setIsRegenerating(true)
    setGenerationError(null)
    setSuccessMessage(null)

    try {
      const regenerated = await regeneratePresentation(token, projectId, {})
      setPresentation(regenerated)
      setProject((prev) => (prev ? { ...prev, updated_at: regenerated.updated_at } : prev))
      setSuccessMessage(
        `Regenerated "${regenerated.title}" (${regenerated.slides.length} slides).`,
      )
    } catch (err) {
      if (await handleUnauthorized(err)) return
      setGenerationError(
        err instanceof Error
          ? `${err.message} Your previous presentation was preserved.`
          : 'Unable to regenerate presentation. Previous presentation preserved.',
      )
    } finally {
      setIsRegenerating(false)
    }
  }

  const aiReady = Boolean(aiStatus?.configured && aiStatus?.reachable)

  if (editorOpen && presentation && token && projectId) {
    return (
      <PresentationEditor
        token={token}
        projectId={projectId}
        initialPresentation={presentation}
        onPresentationSaved={(updated) => {
          setPresentation(updated)
          setProject((prev) => (prev ? { ...prev, updated_at: updated.updated_at } : prev))
        }}
        onBackToProject={() => setEditorOpen(false)}
        onUnauthorized={() => {
          void logout()
          navigate('/login', { replace: true })
        }}
      />
    )
  }

  return (
    <DashboardLayout title={project?.title || 'Presentation Project'}>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/dashboard"
          className="inline-flex items-center gap-2 rounded-xl border border-purple-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:bg-purple-50 sm:text-sm"
        >
          <ArrowLeft className="h-4 w-4 text-purple-600" />
          <span>Back to Dashboard</span>
        </Link>

        {project && (
          <div className="flex flex-wrap items-center gap-2">
            {presentation && (
              <button
                type="button"
                onClick={() => setEditorOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 px-4 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-purple-700 sm:text-sm"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" />
                <span>Open Slide Editor</span>
              </button>
            )}
            <button
              type="button"
              onClick={() => setRenameOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 transition hover:bg-purple-50 sm:text-sm"
            >
              <Pencil className="h-3.5 w-3.5 text-purple-600" />
              <span>Rename</span>
            </button>
          </div>
        )}
      </div>

      {successMessage && (
        <div
          role="status"
          className="mb-6 flex items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800 sm:text-sm"
        >
          <div className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
            <span>{successMessage}</span>
          </div>
          <button
            type="button"
            onClick={() => setSuccessMessage(null)}
            aria-label="Dismiss message"
            className="rounded-md p-1 text-emerald-700 hover:bg-emerald-100"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {isLoading ? (
        <div className="flex flex-col items-center justify-center rounded-3xl border border-purple-100 bg-white py-16">
          <Loader2 className="h-8 w-8 animate-spin text-purple-600" />
          <p className="mt-3 text-sm font-medium text-slate-500">Loading presentation...</p>
        </div>
      ) : error || !project ? (
        <div className="rounded-3xl border border-rose-200 bg-white p-8 text-center">
          <h2 className="text-lg font-bold text-slate-900">Presentation unavailable</h2>
          <p className="mt-2 text-sm text-rose-700">{error || 'Project not found.'}</p>
          <Link
            to="/dashboard"
            className="mt-5 inline-flex items-center gap-2 rounded-xl bg-purple-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-purple-700"
          >
            Return to Dashboard
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Project Header Card */}
          <section className="rounded-3xl border border-purple-100 bg-white p-6 shadow-xs sm:p-8">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-2.5">
                  <span className="inline-flex items-center gap-1 rounded-full bg-purple-50 px-3 py-1 text-xs font-semibold capitalize text-purple-700 ring-1 ring-purple-200">
                    {project.status}
                  </span>
                  <span className="font-mono text-xs text-slate-400">ID: {project.id}</span>
                </div>
                <h2 className="mt-3 text-2xl font-bold tracking-tight text-slate-900">
                  {project.title}
                </h2>
                {project.description && (
                  <p className="mt-2 text-sm text-slate-600">{project.description}</p>
                )}
              </div>

              {aiStatus && (
                <div
                  className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium ring-1 ${
                    aiReady
                      ? 'bg-emerald-50 text-emerald-700 ring-emerald-200'
                      : 'bg-amber-50 text-amber-800 ring-amber-200'
                  }`}
                >
                  <Sparkles className="h-3.5 w-3.5" />
                  <span>
                    {aiReady
                      ? `AI Ready (${aiStatus.provider} · ${aiStatus.model})`
                      : 'AI Provider Unavailable'}
                  </span>
                </div>
              )}
            </div>

            <dl className="mt-6 grid gap-4 rounded-2xl border border-purple-100 bg-[#FAF9FF] p-4 sm:grid-cols-2">
              <div className="flex items-center gap-3">
                <Clock className="h-4 w-4 text-purple-600" />
                <div>
                  <dt className="text-[11px] font-medium text-slate-500">Last Updated</dt>
                  <dd className="text-xs font-semibold text-slate-800">
                    {formatUpdatedAt(project.updated_at)} (
                    {new Date(project.updated_at).toLocaleString()})
                  </dd>
                </div>
              </div>
              <div className="flex items-center gap-3">
                <Calendar className="h-4 w-4 text-purple-600" />
                <div>
                  <dt className="text-[11px] font-medium text-slate-500">Created</dt>
                  <dd className="text-xs font-semibold text-slate-800">
                    {new Date(project.created_at).toLocaleString()}
                  </dd>
                </div>
              </div>
            </dl>
          </section>

          {/* Non-blocking AI Provider Warning */}
          {aiStatus && !aiReady && (
            <div className="flex items-start gap-2.5 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <div>
                <p className="font-semibold">AI actions are currently unavailable</p>
                <p className="mt-0.5 text-amber-800">
                  {aiStatus.message} Document upload, text extraction, and viewing continue to work
                  normally.
                </p>
              </div>
            </div>
          )}

          {aiError && (
            <div
              role="alert"
              className="flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700"
            >
              <span>{aiError}</span>
              <button
                type="button"
                onClick={() => setAiError(null)}
                aria-label="Dismiss AI error"
                className="rounded-md p-1 hover:bg-rose-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          )}

          {/* Presentation Preview or Generation Form */}
          {presentation && !showGeneratorForm ? (
            <>
              {generationError && (
                <div
                  role="alert"
                  className="flex items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-700"
                >
                  <span>{generationError}</span>
                  <button
                    type="button"
                    onClick={() => setGenerationError(null)}
                    aria-label="Dismiss generation error"
                    className="rounded-md p-1 hover:bg-rose-100"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              )}
              <PresentationPreview
                presentation={presentation}
                aiReady={aiReady}
                isRegenerating={isRegenerating}
                onRegenerate={() => void handleRegeneratePresentation()}
                onOpenSettings={() => {
                  setGenerationError(null)
                  setShowGeneratorForm(true)
                }}
              />
            </>
          ) : (
            <PresentationGeneratorForm
              projectTitle={project.title}
              documents={documents}
              aiReady={aiReady}
              isGenerating={isGenerating}
              initialSettings={presentation?.generation_settings ?? null}
              error={generationError}
              onSubmit={handleGeneratePresentation}
              onCancel={presentation ? () => setShowGeneratorForm(false) : undefined}
            />
          )}

          {/* Deliverable Studio (available once a presentation exists) */}
          {presentation && token && projectId && (
            <DeliverableStudio
              token={token}
              projectId={projectId}
              aiReady={aiReady}
              onUnauthorized={() => {
                void logout()
                navigate('/login', { replace: true })
              }}
            />
          )}

          {token && projectId && (
            <ProjectCollaborationPanel
              token={token}
              projectId={projectId}
              canManage={project.owner_id === user?.id}
              documents={documents}
            />
          )}

          {/* Document Upload */}
          <DocumentUploadZone
            isUploading={isUploading}
            uploadProgress={uploadProgress}
            selectedFile={selectedFile}
            error={uploadError}
            onFileSelected={(file) => void handleFileUpload(file)}
          />

          {/* Uploaded Documents List */}
          <section className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                Uploaded Documents ({documents.length})
              </h3>
            </div>

            <DocumentListSection
              documents={documents}
              isLoading={docsLoading}
              deletingId={deletingDocId}
              activeAiDocId={activeAiDocId}
              activeAiMode={activeAiMode}
              aiConfigured={aiReady}
              onViewText={(doc) => void handleViewText(doc)}
              onSummarize={(doc) => void handleSummarize(doc)}
              onAnalyze={(doc) => void handleAnalyze(doc)}
              onDelete={(doc) => void handleDeleteDocument(doc)}
            />
          </section>
        </div>
      )}

      <RenameProjectModal
        project={renameOpen ? project : null}
        onClose={() => setRenameOpen(false)}
        onSubmit={handleRename}
      />

      <DocumentContentModal
        isOpen={contentModalOpen}
        isLoading={contentLoading}
        error={contentError}
        content={activeContent}
        onClose={() => setContentModalOpen(false)}
      />

      <AIInsightModal
        summaryResult={summaryResult}
        analysisResult={analysisResult}
        onClose={() => {
          setSummaryResult(null)
          setAnalysisResult(null)
        }}
      />
    </DashboardLayout>
  )
}
