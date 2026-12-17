export type CollaboratorRole = 'editor' | 'viewer'

export interface Collaborator {
  id: string
  user_id: string
  name: string
  email: string
  role: CollaboratorRole
  created_at: string
}

export interface CommentItem {
  id: string
  project_id: string
  slide_id: string | null
  parent_id: string | null
  author_id: string
  author_name: string
  content: string
  resolved: boolean
  created_at: string
  updated_at: string
}

export interface ActivityItem {
  id: string
  project_id: string
  actor_id: string
  actor_name: string
  action: string
  details: Record<string, unknown>
  created_at: string
}

export interface FlowSyncItem {
  target_type: 'presentation' | 'slide' | 'deliverable'
  target_id: string
  label: string
  confidence: 'verified' | 'suggested'
  before: string
  after: string
  status: 'pending' | 'approved' | 'completed' | 'failed' | 'skipped'
}

export interface FlowSyncRun {
  id: string
  project_id: string
  document_id: string
  from_version: number
  to_version: number
  status: 'pending' | 'approved' | 'completed' | 'failed' | 'rolled_back'
  impact_analysis: FlowSyncItem[]
  snapshot: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface WorkflowStep {
  type:
    | 'generate_presentation'
    | 'ai_review'
    | 'generate_speaker_notes'
    | 'generate_handout'
    | 'generate_report'
    | 'generate_quiz'
    | 'export_presentation'
  name: string
  config: Record<string, unknown>
}

export interface Workflow {
  id: string
  owner_id: string
  project_id: string | null
  source_document_id: string | null
  name: string
  description: string
  steps: WorkflowStep[]
  created_at: string
  updated_at: string
}

export interface WorkflowRun {
  id: string
  workflow_id: string
  owner_id: string
  project_id: string | null
  status: 'pending' | 'running' | 'completed' | 'partial' | 'failed' | 'cancelled'
  claimed_by: string | null
  steps: Array<{
    step_index: number
    type: WorkflowStep['type']
    name: string
    status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped' | 'cancelled'
    error: string | null
    result: Record<string, unknown>
  }>
  created_at: string
  updated_at: string
}

export interface UsageSummary {
  total_operations: number
  current_month_operations: number
  ai_operations: number
  export_operations: number
  remaining_ai_allowance: number | null
  remaining_export_allowance: number | null
  by_category: Record<string, number>
  recent: Array<{
    operation: string
    category: string
    metadata: Record<string, unknown>
    created_at: string
  }>
}
