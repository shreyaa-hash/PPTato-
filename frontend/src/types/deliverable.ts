export type DeliverableType = 'speaker_notes' | 'handout' | 'report' | 'quiz'
export type SpeakerTone = 'professional' | 'conversational' | 'academic' | 'persuasive'
export type HandoutFormat = 'concise' | 'detailed'
export type ReportLength = 'short' | 'standard' | 'comprehensive'
export type QuizDifficulty = 'easy' | 'medium' | 'hard'
export type QuizQuestionType = 'multiple_choice' | 'true_false' | 'short_answer' | 'long_answer'

export interface SpeakerNoteSlide {
  slide_number: number
  slide_title: string
  speaking_script: string
  bullet_explanations: string[]
  talking_points: string[]
  transition_to_next: string
  estimated_minutes: number
}

export interface SpeakerNotesContent {
  opening_statement: string
  closing_statement: string
  total_estimated_minutes: number
  slides: SpeakerNoteSlide[]
}

export interface HandoutSlideSection {
  slide_number: number
  heading: string
  explanation: string
  important_points: string[]
}

export interface DefinitionItem {
  term: string
  definition: string
}

export interface HandoutContent {
  format: HandoutFormat
  summary: string
  slide_explanations: HandoutSlideSection[]
  key_definitions: DefinitionItem[]
  examples: string[]
  learning_takeaways: string[]
  discussion_questions: string[]
}

export interface ReportSection {
  heading: string
  content: string
  key_findings: string[]
}

export interface ReportContent {
  report_title: string
  executive_summary: string
  introduction: string
  sections: ReportSection[]
  conclusions: string
  recommendations: string[]
  references: string[]
}

export interface QuizQuestion {
  question_number: number
  question_type: QuizQuestionType
  question: string
  options: string[]
  correct_answer: string
  explanation: string
}

export interface QuizContent {
  difficulty: QuizDifficulty
  instructions: string
  questions: QuizQuestion[]
}

export interface Deliverable {
  id: string
  project_id: string
  presentation_id: string
  owner_id: string
  deliverable_type: DeliverableType
  title: string
  settings: Record<string, unknown>
  content: SpeakerNotesContent | HandoutContent | ReportContent | QuizContent
  generation_metadata: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface DeliverableListResponse {
  items: Deliverable[]
  total: number
}

export interface DeliverableGeneratePayload {
  deliverable_type: DeliverableType
  title?: string | null
  tone?: SpeakerTone
  handout_format?: HandoutFormat
  include_discussion_questions?: boolean
  report_length?: ReportLength
  difficulty?: QuizDifficulty
  question_count?: number
  question_types?: QuizQuestionType[]
}
