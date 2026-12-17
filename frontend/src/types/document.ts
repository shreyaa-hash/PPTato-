export type DocumentFileType = 'pdf' | 'docx' | 'pptx'
export type ExtractionStatus = 'completed' | 'empty' | 'failed'

export interface ExtractionMetadata {
  page_count: number | null
  slide_count: number | null
  char_count: number
  truncated: boolean
  message: string | null
}

export interface ProjectDocument {
  id: string
  owner_id: string
  project_id: string
  original_filename: string
  file_type: DocumentFileType
  mime_type: string
  file_size: number
  extraction_status: ExtractionStatus
  extraction_metadata: ExtractionMetadata
  created_at: string
  updated_at: string
}

export interface DocumentListResponse {
  items: ProjectDocument[]
  total: number
}

export interface DocumentContentResponse {
  id: string
  project_id: string
  original_filename: string
  file_type: DocumentFileType
  extraction_status: ExtractionStatus
  extraction_metadata: ExtractionMetadata
  extracted_text: string
}

export interface DocumentDeleteResponse {
  message: string
  id: string
}

export interface AIProviderStatus {
  provider: 'gemini' | 'proxion' | 'ollama'
  configured: boolean
  reachable: boolean
  model: string
  message: string
}

export interface DocumentSummaryOutput {
  title: string
  executive_summary: string
  key_topics: string[]
  key_points: string[]
}

export interface AISummaryResponse {
  provider: string
  model: string
  document_id: string
  summary: DocumentSummaryOutput
}

export interface ContentSection {
  heading: string
  summary: string
}

export interface ContentUnderstandingOutput {
  subject: string
  audience: string
  sections: ContentSection[]
  key_facts: string[]
  key_concepts: string[]
}

export interface AIAnalysisResponse {
  provider: string
  model: string
  document_id: string
  analysis: ContentUnderstandingOutput
}
