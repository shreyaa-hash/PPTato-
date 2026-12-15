import type { DocumentFileType } from './document'

export type SlideType =
  | 'title'
  | 'introduction'
  | 'content'
  | 'comparison'
  | 'process'
  | 'summary'
  | 'conclusion'

export type SlideLayout =
  | 'title-hero'
  | 'title-bullets'
  | 'two-column'
  | 'process-steps'
  | 'summary-grid'
  | 'conclusion-cta'

export type TextAlign = 'left' | 'center' | 'right'
export type ShapeKind = 'rectangle' | 'rounded' | 'circle' | 'pill'
export type ChartType = 'bar' | 'line' | 'pie'
export type ImageFit = 'contain' | 'cover'

export interface PresentationTheme {
  theme_id: string
  name: string
  background_color: string
  accent_color: string
  text_color: string
  muted_color: string
  font_family: string
}

export interface ChartDataPoint {
  label: string
  value: number
}

export interface BaseSlideElement {
  id: string
  x: number
  y: number
  width: number
  height: number
}

export interface TextElement extends BaseSlideElement {
  type: 'text'
  text: string
  font_family: string
  font_size: number
  color: string
  bold: boolean
  italic: boolean
  underline: boolean
  align: TextAlign
}

export interface ImageElement extends BaseSlideElement {
  type: 'image'
  src: string
  alt: string
  object_fit: ImageFit
  border_radius: number
}

export interface ShapeElement extends BaseSlideElement {
  type: 'shape'
  shape_kind: ShapeKind
  fill_color: string
  border_color: string
  border_width: number
  opacity: number
  label: string
}

export interface ChartElement extends BaseSlideElement {
  type: 'chart'
  chart_type: ChartType
  title: string
  color: string
  data: ChartDataPoint[]
}

export type SlideElement = TextElement | ImageElement | ShapeElement | ChartElement

export interface PresentationSlide {
  id: string
  slide_number: number
  slide_type: SlideType
  layout: SlideLayout
  title: string
  subtitle: string | null
  key_points: string[]
  content: string
  notes: string | null
  background_color?: string | null
  padding?: number
  elements?: SlideElement[]
}

export interface SourceDocumentRef {
  id: string
  original_filename: string
  file_type: DocumentFileType
}

export interface GenerationSettings {
  title: string
  topic: string
  purpose: string
  audience: string
  slide_count: number
  language: string
  tone: string
  additional_instructions: string | null
  source_document_ids: string[]
}

export interface Presentation {
  id: string
  project_id: string
  owner_id: string
  title: string
  description: string
  language: string
  audience: string
  tone: string
  purpose: string
  theme: PresentationTheme
  revision: number
  source_documents: SourceDocumentRef[]
  generation_settings: GenerationSettings
  generation_metadata: Record<string, unknown>
  slides: PresentationSlide[]
  status: 'ready'
  created_at: string
  updated_at: string
}

export interface GeneratePresentationPayload {
  title?: string | null
  topic?: string | null
  purpose: string
  audience: string
  slide_count: number
  language: string
  tone: string
  additional_instructions?: string | null
  source_document_ids: string[]
}

export interface PresentationUpdatePayload {
  title: string
  description: string
  theme: PresentationTheme
  slides: PresentationSlide[]
  expected_revision?: number
}
