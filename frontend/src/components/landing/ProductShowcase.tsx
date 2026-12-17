import {
  Check,
  ChevronDown,
  Download,
  FileText,
  LayoutTemplate,
  MoreHorizontal,
  PanelRight,
  Plus,
  Sparkles,
  Type,
  Undo2,
} from 'lucide-react'
import { useState } from 'react'
import { PotatoMascot } from '../PotatoMascot'

const SLIDES = [
  {
    label: 'A more thoughtful way to travel',
    kind: 'Cover',
    metric: '28%',
    metricLabel: 'less time planning',
    bars: [38, 56, 49, 76, 63, 90],
  },
  {
    label: 'Small changes, real impact',
    kind: 'Insights',
    metric: '4.8k',
    metricLabel: 'travellers reached',
    bars: [34, 50, 42, 69, 61, 88],
  },
  {
    label: 'A clear path to what comes next',
    kind: 'Roadmap',
    metric: 'Q4',
    metricLabel: 'next milestone',
    bars: [28, 44, 58, 57, 78, 92],
  },
] as const

interface ProductShowcaseProps {
  variant?: 'hero' | 'detail'
}

function SlideMiniature({ index, active }: { index: number; active: boolean }) {
  return (
    <span className={`showcase-thumbnail-art showcase-thumbnail-art-${index + 1}`} aria-hidden="true">
      {index === 0 ? (
        <>
          <span className="showcase-mini-kicker" />
          <span className="showcase-mini-title" />
          <span className="showcase-mini-line" />
        </>
      ) : index === 1 ? (
        <>
          <span className="showcase-mini-title" />
          <span className="showcase-mini-bars">
            {[35, 54, 43, 76, 62].map((height, bar) => (
              <i key={bar} style={{ height: `${height}%` }} />
            ))}
          </span>
        </>
      ) : (
        <>
          <span className="showcase-mini-title" />
          <span className="showcase-mini-roadmap">
            <i />
            <i />
            <i />
          </span>
        </>
      )}
      <span className="showcase-thumbnail-number">{String(index + 1).padStart(2, '0')}</span>
      {active && <span className="sr-only">Selected</span>}
    </span>
  )
}

export function ProductShowcase({ variant = 'hero' }: ProductShowcaseProps) {
  const [activeSlide, setActiveSlide] = useState(1)
  const slide = SLIDES[activeSlide]

  return (
    <div className={`product-showcase product-showcase-${variant}`}>
      {variant === 'hero' && (
        <>
          <div className="showcase-float-card showcase-float-cover" aria-hidden="true">
            <span className="showcase-float-label">01 / TITLE</span>
            <strong>Make room for<br />the next idea.</strong>
            <span className="showcase-cover-mark" />
          </div>
          <div className="showcase-float-card showcase-float-roadmap" aria-hidden="true">
            <span className="showcase-float-label">03 / ROADMAP</span>
            <strong>What comes next</strong>
            <span className="showcase-roadmap-line"><i /><i /><i /></span>
            <small>Research&nbsp;&nbsp; · &nbsp;&nbsp;Pilot&nbsp;&nbsp; · &nbsp;&nbsp;Launch</small>
          </div>
          <div className="showcase-status-pill">
            <span className="showcase-status-dot" />
            <span>Editable slide deck</span>
            <Check aria-hidden="true" />
          </div>
        </>
      )}

      <div className="showcase-editor" aria-label="Interactive sample presentation editor preview">
        <div className="showcase-toolbar">
          <div className="showcase-toolbar-brand">
            <span className="showcase-app-mark"><LayoutTemplate aria-hidden="true" /></span>
            <span className="showcase-deck-name">Field Notes <small>Q3 impact</small></span>
            <ChevronDown aria-hidden="true" />
          </div>
          <div className="showcase-toolbar-actions" aria-label="Preview tools">
            <span title="Undo"><Undo2 aria-hidden="true" /></span>
            <span title="Text"><Type aria-hidden="true" /></span>
            <span title="Add slide"><Plus aria-hidden="true" /></span>
            <span className="showcase-share-action"><Download aria-hidden="true" /> Export</span>
          </div>
        </div>

        <div className="showcase-editor-body">
          <aside className="showcase-slide-rail" aria-label="Choose a sample slide">
            <div className="showcase-rail-heading">
              <span>Slides</span>
              <Plus aria-hidden="true" />
            </div>
            {SLIDES.map((item, index) => (
              <button
                type="button"
                key={item.kind}
                className={`showcase-slide-option${activeSlide === index ? ' is-active' : ''}`}
                onClick={() => setActiveSlide(index)}
                aria-pressed={activeSlide === index}
                aria-label={`Show slide ${index + 1}: ${item.label}`}
              >
                <SlideMiniature index={index} active={activeSlide === index} />
                <span>{String(index + 1).padStart(2, '0')}</span>
              </button>
            ))}
            <span className="showcase-add-slide" aria-hidden="true">
              <Plus aria-hidden="true" />
            </span>
          </aside>

          <div className="showcase-canvas">
            <div className="showcase-canvas-topline">
              <span>{slide.kind} / PRESENTATION</span>
              <span>16:9</span>
            </div>
            <div className="showcase-slide-canvas">
              <div className="showcase-slide-heading">
                <span className="showcase-slide-eyebrow">FIELD NOTES&nbsp; / &nbsp;2025</span>
                <h3>{slide.label}</h3>
                <p>Thoughtful travel starts with a little more room to explore.</p>
              </div>
              <div className="showcase-chart">
                <div className="showcase-chart-copy">
                  <span>PLANNING, REIMAGINED</span>
                  <strong>{slide.metric}</strong>
                  <small>{slide.metricLabel}</small>
                </div>
                <div className="showcase-chart-graphic" aria-label="Illustrative rising trend chart">
                  <div className="showcase-chart-grid"><i /><i /><i /></div>
                  <div className="showcase-chart-bars">
                    {slide.bars.map((height, index) => (
                      <i key={index} style={{ height: `${height}%` }} />
                    ))}
                  </div>
                  <div className="showcase-chart-labels">
                    <span>JAN</span><span>MAR</span><span>MAY</span><span>JUL</span><span>SEP</span><span>DEC</span>
                  </div>
                </div>
              </div>
              <div className="showcase-slide-footer">
                <span>FIELD NOTES STUDIO</span>
                <span>{String(activeSlide + 1).padStart(2, '0')}</span>
              </div>
            </div>
            <div className="showcase-canvas-foot">
              <span>Slide {String(activeSlide + 1).padStart(2, '0')} of {SLIDES.length}</span>
              <span>100%</span>
            </div>
          </div>

          <aside className="showcase-inspector" aria-label="Sample formatting panel">
            <div className="showcase-inspector-heading">
              <span>Design</span>
              <PanelRight aria-hidden="true" />
            </div>
            <div className="showcase-inspector-section">
              <span>Theme</span>
              <div className="showcase-theme-preview">
                <i /><i /><i /><i />
              </div>
              <small>Field Notes</small>
            </div>
            <div className="showcase-inspector-section">
              <span>Typography</span>
              <div className="showcase-type-preview">
                <strong>Ag</strong><small>Editorial</small>
              </div>
            </div>
            <div className="showcase-inspector-section">
              <span>Layout</span>
              <div className="showcase-layout-preview">
                <i /><i /><i />
              </div>
            </div>
            <div className="showcase-inspector-assist">
              <Sparkles aria-hidden="true" />
              <span>Refine with AI</span>
              <MoreHorizontal aria-hidden="true" />
            </div>
          </aside>
        </div>
      </div>

      {variant === 'hero' && (
        <>
          <div className="showcase-ai-card">
            <div className="showcase-ai-heading">
              <span className="showcase-ai-icon"><Sparkles aria-hidden="true" /></span>
              <span>AI Assistant</span>
              <span className="showcase-ai-ready">Ready</span>
            </div>
            <p>Turn this research document into a 10-slide executive presentation.</p>
            <div className="showcase-ai-result">
              <FileText aria-hidden="true" />
              <span>Story arc drafted</span>
              <Check aria-hidden="true" />
            </div>
          </div>
          <div className="showcase-mascot-note">
            <PotatoMascot className="h-8 w-8" mood="happy" />
            <span>Meet Tato, your deck companion</span>
          </div>
        </>
      )}
    </div>
  )
}
