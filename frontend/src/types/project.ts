export type ProjectStatus = 'draft' | 'ready' | 'archived'

export interface Project {
  id: string
  owner_id: string
  title: string
  description: string | null
  status: ProjectStatus
  created_at: string
  updated_at: string
}

export interface ProjectListResponse {
  items: Project[]
  total: number
}

export interface CreateProjectPayload {
  title?: string
  description?: string | null
}

export interface UpdateProjectPayload {
  title?: string
  description?: string | null
  status?: ProjectStatus
}

export interface DeleteProjectResponse {
  message: string
  id: string
}
