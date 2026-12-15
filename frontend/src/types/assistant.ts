import type { SlideLayout, SlideType } from './presentation'

export type AssistantActionType =
  | 'chat'
  | 'improve_slide'
  | 'rewrite'
  | 'expand'
  | 'shorten'
  | 'to_bullets'
  | 'generate_content'
  | 'review_presentation'

export type RewriteTone =
  | 'professional'
  | 'academic'
  | 'simple_english'
  | 'persuasive'
  | 'concise'

export interface AssistantElementSummary {
  type: 'text' | 'image' | 'shape' | 'chart'
  label: string
}

export interface AssistantSlideInput {
  id: string
  slide_number: number
  slide_type: SlideType
  layout: SlideLayout
  title: string
  subtitle: string | null
  key_points: string[]
  content: string
  elements: AssistantElementSummary[]
}

export interface AssistantChatTurn {
  role: 'user' | 'assistant'
  content: string
}

export interface AssistantProposedSlide {
  title: string
  subtitle: string | null
  slide_type: SlideType
  layout: SlideLayout
  key_points: string[]
  content: string
}

export interface AssistantProposedChange {
  change_type: 'update_slide' | 'add_slide' | 'none'
  target_slide_id: string | null
  summary: string
  updated_slide: AssistantProposedSlide | null
  new_slide: AssistantProposedSlide | null
}

export interface AssistantResponse {
  action: AssistantActionType
  reply: string
  provider: string
  model: string
  proposed_change: AssistantProposedChange | null
}

export interface AssistantChatPayload {
  message: string
  selected_slide_id?: string | null
  presentation_title?: string
  theme_name?: string
  slides?: AssistantSlideInput[]
  history?: AssistantChatTurn[]
}

export interface AssistantSuggestPayload {
  action: AssistantActionType
  selected_slide_id?: string | null
  tone?: RewriteTone
  instructions?: string | null
  presentation_title?: string
  theme_name?: string
  slides?: AssistantSlideInput[]
}
