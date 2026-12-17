import { env } from '../config/env'
import type {
  AssistantChatPayload,
  AssistantResponse,
  AssistantSuggestPayload,
} from '../types/assistant'
import type {
  Deliverable,
  DeliverableGeneratePayload,
  DeliverableListResponse,
  DeliverableType,
} from '../types/deliverable'
import type {
  AuthResponse,
  LoginPayload,
  LogoutResponse,
  SignupPayload,
  User,
} from '../types/auth'
import type {
  AIAnalysisResponse,
  AIProviderStatus,
  AISummaryResponse,
  DocumentContentResponse,
  DocumentDeleteResponse,
  DocumentListResponse,
  ProjectDocument,
} from '../types/document'
import type { DatabaseHealthResponse, HealthResponse } from '../types/health'
import type {
  GeneratePresentationPayload,
  Presentation,
  PresentationUpdatePayload,
} from '../types/presentation'
import type {
  CreateProjectPayload,
  DeleteProjectResponse,
  Project,
  ProjectListResponse,
  UpdateProjectPayload,
} from '../types/project'
import type {
  ActivityItem,
  Collaborator,
  CollaboratorRole,
  CommentItem,
  FlowSyncRun,
  UsageSummary,
  Workflow,
  WorkflowRun,
  WorkflowStep,
} from '../types/product'

export class ApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function parseErrorMessage(response: Response, fallback: string): Promise<string> {
  try {
    const body = (await response.json()) as {
      detail?: string | Array<{ msg?: string }>
      message?: string
    }
    if (typeof body.detail === 'string' && body.detail.trim()) {
      return body.detail
    }
    if (Array.isArray(body.detail) && body.detail.length > 0 && body.detail[0]?.msg) {
      return body.detail[0].msg
    }
    if (typeof body.message === 'string' && body.message.trim()) {
      return body.message
    }
  } catch {
    // Ignore non-JSON error responses and fall back to the default message.
  }
  return fallback
}

async function authorizedRequest<T>(
  path: string,
  token: string,
  options: {
    method?: string
    body?: unknown
    fallbackError: string
    timeoutMs?: number
  },
): Promise<T> {
  const headers: Record<string, string> = {
    Authorization: `Bearer ${token}`,
  }
  const controller = new AbortController()
  const timeoutMs = options.timeoutMs ?? 60000
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs)

  const init: RequestInit = {
    method: options.method ?? 'GET',
    headers,
    signal: controller.signal,
  }
  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(options.body)
  }

  try {
    const response = await fetch(`${env.apiBaseUrl}${path}`, init)
    if (!response.ok) {
      const message = await parseErrorMessage(response, options.fallbackError)
      throw new ApiError(message, response.status)
    }
    return (await response.json()) as T
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError(
        'Request timed out while waiting for the server. Please try again.',
        504,
      )
    }
    throw err
  } finally {
    window.clearTimeout(timeoutId)
  }
}

export async function fetchBackendHealth(): Promise<HealthResponse> {
  const response = await fetch(`${env.apiBaseUrl}/api/health`)
  if (!response.ok) {
    throw new ApiError(`Backend health check failed with status ${response.status}`, response.status)
  }
  return (await response.json()) as HealthResponse
}

export async function fetchDatabaseHealth(): Promise<DatabaseHealthResponse> {
  const response = await fetch(`${env.apiBaseUrl}/api/health/db`)
  const data = (await response.json()) as DatabaseHealthResponse
  if (!response.ok && response.status !== 503) {
    throw new ApiError(`Database health check failed with status ${response.status}`, response.status)
  }
  return data
}

export async function signupUser(payload: SignupPayload): Promise<AuthResponse> {
  const response = await fetch(`${env.apiBaseUrl}/api/auth/signup`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    const message = await parseErrorMessage(response, 'Unable to create account.')
    throw new ApiError(message, response.status)
  }
  return (await response.json()) as AuthResponse
}

export async function loginUser(payload: LoginPayload): Promise<AuthResponse> {
  const response = await fetch(`${env.apiBaseUrl}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!response.ok) {
    const message = await parseErrorMessage(response, 'Invalid email or password.')
    throw new ApiError(message, response.status)
  }
  return (await response.json()) as AuthResponse
}

export async function fetchCurrentUser(token: string): Promise<User> {
  return authorizedRequest<User>('/api/auth/me', token, {
    fallbackError: 'Session is invalid or expired.',
  })
}

export async function logoutUser(token: string): Promise<LogoutResponse> {
  return authorizedRequest<LogoutResponse>('/api/auth/logout', token, {
    method: 'POST',
    fallbackError: 'Unable to complete logout.',
  })
}

export async function fetchProjects(token: string): Promise<ProjectListResponse> {
  return authorizedRequest<ProjectListResponse>('/api/projects/', token, {
    fallbackError: 'Unable to load your projects.',
  })
}

export async function fetchProjectById(token: string, projectId: string): Promise<Project> {
  return authorizedRequest<Project>(`/api/projects/${encodeURIComponent(projectId)}`, token, {
    fallbackError: 'Unable to load project details.',
  })
}

export async function createProject(
  token: string,
  payload: CreateProjectPayload = {},
): Promise<Project> {
  return authorizedRequest<Project>('/api/projects/', token, {
    method: 'POST',
    body: payload,
    fallbackError: 'Unable to create presentation.',
  })
}

export async function updateProject(
  token: string,
  projectId: string,
  payload: UpdateProjectPayload,
): Promise<Project> {
  return authorizedRequest<Project>(`/api/projects/${encodeURIComponent(projectId)}`, token, {
    method: 'PATCH',
    body: payload,
    fallbackError: 'Unable to update project.',
  })
}

export async function duplicateProject(token: string, projectId: string): Promise<Project> {
  return authorizedRequest<Project>(
    `/api/projects/${encodeURIComponent(projectId)}/duplicate`,
    token,
    {
      method: 'POST',
      fallbackError: 'Unable to duplicate project.',
    },
  )
}

export async function deleteProject(
  token: string,
  projectId: string,
): Promise<DeleteProjectResponse> {
  return authorizedRequest<DeleteProjectResponse>(
    `/api/projects/${encodeURIComponent(projectId)}`,
    token,
    {
      method: 'DELETE',
      fallbackError: 'Unable to delete project.',
    },
  )
}

export function uploadProjectDocument(
  token: string,
  projectId: string,
  file: File,
  onProgress?: (percent: number) => void,
): Promise<ProjectDocument> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open(
      'POST',
      `${env.apiBaseUrl}/api/projects/${encodeURIComponent(projectId)}/documents`,
    )
    xhr.setRequestHeader('Authorization', `Bearer ${token}`)

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100))
      }
    }

    xhr.onload = () => {
      let parsed: unknown = null
      try {
        parsed = JSON.parse(xhr.responseText)
      } catch {
        // Ignore non-JSON bodies.
      }

      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(parsed as ProjectDocument)
        return
      }

      const detail =
        parsed &&
        typeof parsed === 'object' &&
        'detail' in parsed &&
        typeof (parsed as { detail?: unknown }).detail === 'string'
          ? (parsed as { detail: string }).detail
          : 'Document upload failed.'
      reject(new ApiError(detail, xhr.status))
    }

    xhr.onerror = () => {
      reject(new ApiError('Network error while uploading document.', 0))
    }

    const formData = new FormData()
    formData.append('file', file)
    xhr.send(formData)
  })
}

export async function fetchProjectDocuments(
  token: string,
  projectId: string,
): Promise<DocumentListResponse> {
  return authorizedRequest<DocumentListResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/documents`,
    token,
    { fallbackError: 'Unable to load project documents.' },
  )
}

export async function fetchDocumentContent(
  token: string,
  projectId: string,
  documentId: string,
): Promise<DocumentContentResponse> {
  return authorizedRequest<DocumentContentResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(documentId)}/content`,
    token,
    { fallbackError: 'Unable to load extracted document text.' },
  )
}

export async function deleteProjectDocument(
  token: string,
  projectId: string,
  documentId: string,
): Promise<DocumentDeleteResponse> {
  return authorizedRequest<DocumentDeleteResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(documentId)}`,
    token,
    {
      method: 'DELETE',
      fallbackError: 'Unable to delete document.',
    },
  )
}

export async function fetchAIStatus(token: string): Promise<AIProviderStatus> {
  return authorizedRequest<AIProviderStatus>('/api/ai/status', token, {
    fallbackError: 'Unable to check AI provider status.',
  })
}

export async function summarizeDocument(
  token: string,
  projectId: string,
  documentId: string,
): Promise<AISummaryResponse> {
  return authorizedRequest<AISummaryResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(documentId)}/summarize`,
    token,
    {
      method: 'POST',
      fallbackError: 'Unable to summarize document.',
    },
  )
}

export async function analyzeDocument(
  token: string,
  projectId: string,
  documentId: string,
): Promise<AIAnalysisResponse> {
  return authorizedRequest<AIAnalysisResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/documents/${encodeURIComponent(documentId)}/analyze`,
    token,
    {
      method: 'POST',
      fallbackError: 'Unable to analyze document.',
    },
  )
}

export async function generatePresentation(
  token: string,
  projectId: string,
  payload: GeneratePresentationPayload,
): Promise<Presentation> {
  return authorizedRequest<Presentation>(
    `/api/projects/${encodeURIComponent(projectId)}/generate`,
    token,
    {
      method: 'POST',
      body: payload,
      fallbackError: 'Unable to generate presentation.',
      timeoutMs: env.aiGenerationTimeoutMs,
    },
  )
}

export async function fetchPresentation(
  token: string,
  projectId: string,
): Promise<Presentation | null> {
  const response = await fetch(
    `${env.apiBaseUrl}/api/projects/${encodeURIComponent(projectId)}/presentation`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    },
  )
  if (response.status === 404) {
    return null
  }
  if (!response.ok) {
    const message = await parseErrorMessage(response, 'Unable to load saved presentation.')
    throw new ApiError(message, response.status)
  }
  return (await response.json()) as Presentation
}

export async function regeneratePresentation(
  token: string,
  projectId: string,
  payload: Partial<GeneratePresentationPayload> = {},
): Promise<Presentation> {
  return authorizedRequest<Presentation>(
    `/api/projects/${encodeURIComponent(projectId)}/presentation/regenerate`,
    token,
    {
      method: 'POST',
      body: payload,
      fallbackError: 'Unable to regenerate presentation.',
      timeoutMs: env.aiGenerationTimeoutMs,
    },
  )
}

export async function savePresentation(
  token: string,
  projectId: string,
  payload: PresentationUpdatePayload,
): Promise<Presentation> {
  return authorizedRequest<Presentation>(
    `/api/projects/${encodeURIComponent(projectId)}/presentation`,
    token,
    {
      method: 'PUT',
      body: payload,
      fallbackError: 'Unable to save presentation changes.',
    },
  )
}

export async function exportPresentationFile(
  token: string,
  projectId: string,
  format: 'pptx' | 'pdf',
  fallbackTitle: string,
): Promise<{ blob: Blob; filename: string }> {
  const controller = new AbortController()
  const timeoutId = window.setTimeout(() => controller.abort(), 120000)

  try {
    const response = await fetch(
      `${env.apiBaseUrl}/api/projects/${encodeURIComponent(projectId)}/presentation/export/${format}`,
      {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
        },
        signal: controller.signal,
      },
    )

    if (!response.ok) {
      const message = await parseErrorMessage(
        response,
        `Unable to export presentation as ${format.toUpperCase()}.`,
      )
      throw new ApiError(message, response.status)
    }

    const disposition = response.headers.get('Content-Disposition') || ''
    const match = disposition.match(/filename="?([^"]+)"?/i)
    const safeFallback =
      (fallbackTitle || 'PPTato_Presentation')
        .replace(/[<>:"/\\|?*]+/g, '')
        .trim()
        .replace(/\s+/g, '_') || 'PPTato_Presentation'
    const filename = match?.[1] || `${safeFallback}.${format}`

    return {
      blob: await response.blob(),
      filename,
    }
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Export timed out. Please try again.', 504)
    }
    throw err
  } finally {
    window.clearTimeout(timeoutId)
  }
}

export async function sendAssistantChat(
  token: string,
  projectId: string,
  payload: AssistantChatPayload,
): Promise<AssistantResponse> {
  return authorizedRequest<AssistantResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/presentation/assistant/chat`,
    token,
    {
      method: 'POST',
      body: payload,
      fallbackError: 'AI assistant could not process your request.',
      timeoutMs: 120000,
    },
  )
}

export async function requestAssistantSuggestion(
  token: string,
  projectId: string,
  payload: AssistantSuggestPayload,
): Promise<AssistantResponse> {
  return authorizedRequest<AssistantResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/presentation/assistant/suggest`,
    token,
    {
      method: 'POST',
      body: payload,
      fallbackError: 'AI assistant could not generate suggestions.',
      timeoutMs: 120000,
    },
  )
}

export async function fetchDeliverables(
  token: string,
  projectId: string,
  deliverableType?: DeliverableType,
): Promise<DeliverableListResponse> {
  const query = deliverableType ? `?deliverable_type=${encodeURIComponent(deliverableType)}` : ''
  return authorizedRequest<DeliverableListResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/deliverables${query}`,
    token,
    { fallbackError: 'Unable to load deliverables.' },
  )
}

export async function generateDeliverable(
  token: string,
  projectId: string,
  payload: DeliverableGeneratePayload,
): Promise<Deliverable> {
  return authorizedRequest<Deliverable>(
    `/api/projects/${encodeURIComponent(projectId)}/deliverables/generate`,
    token,
    {
      method: 'POST',
      body: payload,
      fallbackError: 'Unable to generate deliverable.',
      timeoutMs: env.aiGenerationTimeoutMs,
    },
  )
}

export async function updateDeliverable(
  token: string,
  projectId: string,
  deliverableId: string,
  payload: { title?: string; content: unknown },
): Promise<Deliverable> {
  return authorizedRequest<Deliverable>(
    `/api/projects/${encodeURIComponent(projectId)}/deliverables/${encodeURIComponent(deliverableId)}`,
    token,
    {
      method: 'PATCH',
      body: payload,
      fallbackError: 'Unable to save deliverable changes.',
    },
  )
}

export async function regenerateDeliverable(
  token: string,
  projectId: string,
  deliverableId: string,
): Promise<Deliverable> {
  return authorizedRequest<Deliverable>(
    `/api/projects/${encodeURIComponent(projectId)}/deliverables/${encodeURIComponent(deliverableId)}/regenerate`,
    token,
    {
      method: 'POST',
      fallbackError: 'Unable to regenerate deliverable.',
      timeoutMs: env.aiGenerationTimeoutMs,
    },
  )
}

export async function deleteDeliverable(
  token: string,
  projectId: string,
  deliverableId: string,
): Promise<{ message: string; id: string }> {
  return authorizedRequest<{ message: string; id: string }>(
    `/api/projects/${encodeURIComponent(projectId)}/deliverables/${encodeURIComponent(deliverableId)}`,
    token,
    {
      method: 'DELETE',
      fallbackError: 'Unable to delete deliverable.',
    },
  )
}

export async function exportDeliverableFile(
  token: string,
  projectId: string,
  deliverableId: string,
  format: 'pdf' | 'docx',
  fallbackTitle: string,
  includeAnswers = true,
): Promise<{ blob: Blob; filename: string }> {
  const response = await fetch(
    `${env.apiBaseUrl}/api/projects/${encodeURIComponent(projectId)}/deliverables/${encodeURIComponent(deliverableId)}/export/${format}`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ include_answers: includeAnswers }),
    },
  )

  if (!response.ok) {
    const message = await parseErrorMessage(
      response,
      `Unable to export deliverable as ${format.toUpperCase()}.`,
    )
    throw new ApiError(message, response.status)
  }

  const disposition = response.headers.get('Content-Disposition') || ''
  const match = disposition.match(/filename="?([^"]+)"?/i)
  const safeBase =
    (fallbackTitle || 'PPTato_Deliverable')
      .replace(/[<>:"/\\|?*]+/g, '')
      .trim()
      .replace(/\s+/g, '_') || 'PPTato_Deliverable'
  return {
    blob: await response.blob(),
    filename: match?.[1] || `${safeBase}.${format}`,
  }
}

export async function fetchCollaborators(token: string, projectId: string): Promise<{ items: Collaborator[]; total: number }> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/collaborators`, token, {
    fallbackError: 'Unable to load collaborators.',
  })
}

export async function inviteCollaborator(token: string, projectId: string, email: string, role: CollaboratorRole): Promise<Collaborator> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/collaborators`, token, {
    method: 'POST',
    body: { email, role },
    fallbackError: 'Unable to invite collaborator.',
  })
}

export async function updateCollaborator(token: string, projectId: string, userId: string, role: CollaboratorRole): Promise<Collaborator> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/collaborators/${encodeURIComponent(userId)}`, token, {
    method: 'PATCH',
    body: { role },
    fallbackError: 'Unable to update collaborator.',
  })
}

export async function removeCollaborator(token: string, projectId: string, userId: string): Promise<{ message: string; id: string }> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/collaborators/${encodeURIComponent(userId)}`, token, {
    method: 'DELETE',
    fallbackError: 'Unable to remove collaborator.',
  })
}

export async function fetchComments(token: string, projectId: string): Promise<{ items: CommentItem[]; total: number }> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/comments`, token, {
    fallbackError: 'Unable to load comments.',
  })
}

export async function createComment(token: string, projectId: string, content: string, slideId?: string): Promise<CommentItem> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/comments`, token, {
    method: 'POST',
    body: { content, slide_id: slideId ?? null },
    fallbackError: 'Unable to add comment.',
  })
}

export async function resolveComment(token: string, projectId: string, commentId: string, resolved: boolean): Promise<CommentItem> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/comments/${encodeURIComponent(commentId)}`, token, {
    method: 'PATCH',
    body: { resolved },
    fallbackError: 'Unable to update comment.',
  })
}

export async function fetchActivity(token: string, projectId: string): Promise<{ items: ActivityItem[]; total: number }> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/activity`, token, {
    fallbackError: 'Unable to load activity.',
  })
}

export async function fetchFlowSyncRuns(token: string, projectId: string): Promise<{ items: FlowSyncRun[]; total: number }> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/flowsync/runs`, token, {
    fallbackError: 'Unable to load FlowSync history.',
  })
}

export async function createFlowSyncRun(token: string, projectId: string, documentId: string): Promise<FlowSyncRun> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/flowsync/runs`, token, {
    method: 'POST',
    body: { document_id: documentId },
    fallbackError: 'Unable to create synchronization run.',
  })
}

export async function approveFlowSync(token: string, projectId: string, runId: string, itemIds: string[] = []): Promise<FlowSyncRun> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/flowsync/runs/${encodeURIComponent(runId)}/approve`, token, {
    method: 'POST',
    body: { item_ids: itemIds },
    fallbackError: 'Unable to approve synchronization run.',
  })
}

export async function applyFlowSync(token: string, projectId: string, runId: string): Promise<FlowSyncRun> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/flowsync/runs/${encodeURIComponent(runId)}/apply`, token, {
    method: 'POST',
    fallbackError: 'Unable to apply synchronization run.',
  })
}

export async function rollbackFlowSync(token: string, projectId: string, runId: string): Promise<FlowSyncRun> {
  return authorizedRequest(`/api/projects/${encodeURIComponent(projectId)}/flowsync/runs/${encodeURIComponent(runId)}/rollback`, token, {
    method: 'POST',
    fallbackError: 'Unable to roll back synchronization run.',
  })
}

export async function fetchWorkflows(token: string): Promise<{ items: Workflow[]; total: number }> {
  return authorizedRequest('/api/workflows', token, { fallbackError: 'Unable to load workflows.' })
}

export async function createWorkflow(token: string, payload: {
  name: string
  description: string
  project_id?: string
  source_document_id?: string
  steps: WorkflowStep[]
}): Promise<Workflow> {
  return authorizedRequest('/api/workflows', token, {
    method: 'POST',
    body: payload,
    fallbackError: 'Unable to create workflow.',
  })
}

export async function executeWorkflow(token: string, workflowId: string): Promise<WorkflowRun> {
  return authorizedRequest(`/api/workflows/${encodeURIComponent(workflowId)}/run`, token, {
    method: 'POST',
    fallbackError: 'Unable to execute workflow.',
  })
}

export async function fetchWorkflowRuns(token: string, workflowId: string): Promise<{ items: WorkflowRun[]; total: number }> {
  return authorizedRequest(`/api/workflows/${encodeURIComponent(workflowId)}/runs`, token, {
    fallbackError: 'Unable to load workflow history.',
  })
}

export async function retryWorkflowRun(token: string, runId: string): Promise<WorkflowRun> {
  return authorizedRequest(`/api/workflows/runs/${encodeURIComponent(runId)}/retry`, token, {
    method: 'POST',
    fallbackError: 'Unable to retry workflow run.',
  })
}

export async function cancelWorkflowRun(token: string, runId: string): Promise<WorkflowRun> {
  return authorizedRequest(`/api/workflows/runs/${encodeURIComponent(runId)}/cancel`, token, {
    method: 'POST',
    fallbackError: 'Unable to cancel workflow run.',
  })
}

export async function fetchUsage(token: string): Promise<UsageSummary> {
  return authorizedRequest('/api/usage', token, { fallbackError: 'Unable to load usage.' })
}
