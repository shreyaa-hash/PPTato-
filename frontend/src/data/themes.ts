import type {
  ChartElement,
  ImageElement,
  PresentationTheme,
  ShapeElement,
  TextElement,
} from '../types/presentation'

export const PRESENTATION_THEMES: PresentationTheme[] = [
  {
    theme_id: 'pptato-lavender',
    name: 'PPTato Lavender',
    background_color: '#FFFFFF',
    accent_color: '#7C3AED',
    text_color: '#0F172A',
    muted_color: '#475569',
    font_family: 'Inter, system-ui, sans-serif',
  },
  {
    theme_id: 'midnight-plum',
    name: 'Midnight Plum',
    background_color: '#1E1B4B',
    accent_color: '#A78BFA',
    text_color: '#F8FAFC',
    muted_color: '#CBD5E1',
    font_family: 'Inter, system-ui, sans-serif',
  },
  {
    theme_id: 'clean-slate',
    name: 'Clean Slate',
    background_color: '#F8FAFC',
    accent_color: '#2563EB',
    text_color: '#0F172A',
    muted_color: '#475569',
    font_family: '"Plus Jakarta Sans", Inter, system-ui, sans-serif',
  },
  {
    theme_id: 'warm-sand',
    name: 'Warm Sand',
    background_color: '#FFFBF5',
    accent_color: '#B45309',
    text_color: '#292524',
    muted_color: '#57534E',
    font_family: 'Georgia, Cambria, serif',
  },
  {
    theme_id: 'forest-sage',
    name: 'Forest Sage',
    background_color: '#F4FBF7',
    accent_color: '#047857',
    text_color: '#064E3B',
    muted_color: '#374151',
    font_family: 'Inter, system-ui, sans-serif',
  },
  {
    theme_id: 'charcoal-gold',
    name: 'Charcoal Studio',
    background_color: '#18181B',
    accent_color: '#F59E0B',
    text_color: '#FAFAFA',
    muted_color: '#A1A1AA',
    font_family: '"Segoe UI", system-ui, sans-serif',
  },
]

export const FONT_FAMILY_OPTIONS = [
  { label: 'Inter (Clean Sans)', value: 'Inter, system-ui, sans-serif' },
  { label: 'System UI', value: 'system-ui, -apple-system, sans-serif' },
  { label: 'Georgia (Editorial Serif)', value: 'Georgia, Cambria, serif' },
  { label: 'Monospace', value: 'ui-monospace, Consolas, monospace' },
] as const

export function makeElementId(): string {
  return `el_${Math.random().toString(36).slice(2, 10)}`
}

export function createDefaultTextElement(theme: PresentationTheme): TextElement {
  return {
    id: makeElementId(),
    type: 'text',
    x: 12,
    y: 66,
    width: 42,
    height: 16,
    text: 'Click to edit text',
    font_family: theme.font_family,
    font_size: 18,
    color: theme.text_color,
    bold: false,
    italic: false,
    underline: false,
    align: 'left',
  }
}

export function createDefaultShapeElement(theme: PresentationTheme): ShapeElement {
  return {
    id: makeElementId(),
    type: 'shape',
    x: 56,
    y: 24,
    width: 32,
    height: 24,
    shape_kind: 'rounded',
    fill_color: '#EDE9FE',
    border_color: theme.accent_color,
    border_width: 2,
    opacity: 0.95,
    label: 'Callout',
  }
}

export function createDefaultChartElement(theme: PresentationTheme): ChartElement {
  return {
    id: makeElementId(),
    type: 'chart',
    x: 52,
    y: 34,
    width: 40,
    height: 44,
    chart_type: 'bar',
    title: 'Key Metrics',
    color: theme.accent_color,
    data: [
      { label: 'Q1', value: 42 },
      { label: 'Q2', value: 68 },
      { label: 'Q3', value: 84 },
      { label: 'Q4', value: 96 },
    ],
  }
}

export function createDefaultImageElement(src: string, alt = 'Slide visual'): ImageElement {
  return {
    id: makeElementId(),
    type: 'image',
    x: 56,
    y: 24,
    width: 34,
    height: 44,
    src,
    alt,
    object_fit: 'cover',
    border_radius: 12,
  }
}
