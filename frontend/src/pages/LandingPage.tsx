import {
  ArrowDownRight,
  ArrowRight,
  ChartNoAxesColumn,
  Check,
  FileText,
  Mic,
  Presentation,
  Sparkles,
} from 'lucide-react'
import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import { ProductShowcase } from '../components/landing/ProductShowcase'
import { PotatoMascot } from '../components/PotatoMascot'
import { useAuth } from '../context/AuthContext'
import './landing.css'

const WORKFLOW = [
  {
    number: '01',
    icon: FileText,
    title: 'Share your idea',
    description: 'Start with a prompt, an outline, or a document you already have.',
  },
  {
    number: '02',
    icon: Sparkles,
    title: 'Generate your slides',
    description: 'Shape a clear story with structured, editable slides.',
  },
  {
    number: '03',
    icon: Presentation,
    title: 'Refine and present',
    description: 'Make each slide yours, then export a deck ready to share.',
  },
] as const

const DELIVERABLES = [
  {
    icon: Mic,
    title: 'Speaker notes',
    description: 'A helpful narrative, slide by slide.',
    preview: ['Opening thought', 'Key point to land', 'Transition to next'],
  },
  {
    icon: FileText,
    title: 'Handouts',
    description: 'A clear takeaway to share after the talk.',
    preview: ['Overview', 'Key takeaways', 'Sources'],
  },
  {
    icon: ChartNoAxesColumn,
    title: 'Reports',
    description: 'Turn presentation content into a written summary.',
    preview: ['Executive summary', 'Findings', 'Recommendations'],
  },
  {
    icon: Check,
    title: 'Quizzes',
    description: 'Create a knowledge check from your presentation.',
    preview: ['Question 01', 'Multiple choice', 'Answer key included'],
  },
] as const

function useLandingReveals() {
  useEffect(() => {
    if (
      window.matchMedia('(prefers-reduced-motion: reduce)').matches ||
      !('IntersectionObserver' in window)
    ) {
      return
    }

    const elements = document.querySelectorAll<HTMLElement>('[data-landing-reveal]')
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('landing-reveal-visible')
            observer.unobserve(entry.target)
          }
        })
      },
      { threshold: 0.12, rootMargin: '0px 0px -24px 0px' },
    )

    elements.forEach((element) => {
      element.classList.add('landing-reveal-pending')
      observer.observe(element)
    })

    return () => observer.disconnect()
  }, [])
}

export function LandingPage() {
  const { isAuthenticated } = useAuth()
  useLandingReveals()

  const createPath = isAuthenticated ? '/dashboard' : '/signup'

  return (
    <div className="landing-page flex min-h-screen flex-col">
      <Navbar />

      <main className="flex-1">
        <section className="landing-hero">
          <div className="landing-container landing-hero-grid">
            <div className="landing-hero-copy">
              <p className="landing-eyebrow">
                <span className="landing-eyebrow-mark"><Sparkles aria-hidden="true" /></span>
                Your AI presentation workspace
              </p>
              <h1>Ideas deserve <span>better slides.</span></h1>
              <p className="landing-hero-description">
                Turn prompts, documents and raw ideas into polished, editable presentations.
                Create, refine and present — all in one AI-powered workspace.
              </p>
              <div className="landing-hero-actions">
                <Link to={createPath} className="landing-button landing-button-primary">
                  Create a presentation <ArrowRight aria-hidden="true" />
                </Link>
                <a href="#features" className="landing-button landing-button-secondary">
                  Explore features
                </a>
              </div>
              <ul className="landing-capability-list" aria-label="PPTato capabilities">
                <li><Sparkles aria-hidden="true" /> Prompt to presentation</li>
                <li><Check aria-hidden="true" /> Fully editable slides</li>
                <li><ArrowDownRight aria-hidden="true" /> PPTX and PDF export</li>
              </ul>
            </div>

            <div className="landing-hero-visual" aria-label="PPTato product preview">
              <ProductShowcase />
            </div>
          </div>
          <div className="landing-hero-foot">
            <span>ONE WORKSPACE, FROM FIRST THOUGHT TO FINAL SLIDE</span>
            <a href="#features" aria-label="Explore how PPTato works">
              <ArrowDownRight aria-hidden="true" />
            </a>
          </div>
        </section>

        <section id="features" className="landing-section landing-workflow">
          <div className="landing-container">
            <div className="landing-section-heading" data-landing-reveal>
              <p className="landing-eyebrow">A better way to begin</p>
              <h2>From a rough idea to a ready-to-present deck.</h2>
              <p>One calm, connected flow for the work that happens before you present.</p>
            </div>

            <ol className="landing-workflow-list">
              {WORKFLOW.map(({ number, icon: Icon, title, description }, index) => (
                <li className="landing-workflow-step" key={number} data-landing-reveal>
                  <div className="landing-workflow-marker">
                    <span>{number}</span>
                    <Icon aria-hidden="true" />
                  </div>
                  <div>
                    <p className="landing-step-label">STEP {number}</p>
                    <h3>{title}</h3>
                    <p>{description}</p>
                  </div>
                  {index < WORKFLOW.length - 1 && (
                    <span className="landing-workflow-connector" aria-hidden="true" />
                  )}
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section id="preview" className="landing-section landing-editor-section">
          <div className="landing-container">
            <div className="landing-editor-heading" data-landing-reveal>
              <div>
                <p className="landing-eyebrow">A workspace built around your story</p>
                <h2>Every slide. Yours to shape.</h2>
              </div>
              <p>
                Move through your deck, refine the content, and shape the look — with the
                presentation always in view.
              </p>
            </div>
            <div className="landing-detail-preview" data-landing-reveal>
              <ProductShowcase variant="detail" />
            </div>
            <div className="landing-editor-notes" data-landing-reveal>
              <span><Check aria-hidden="true" /> Navigate slide by slide</span>
              <span><Check aria-hidden="true" /> Adjust layouts and themes</span>
              <span><Check aria-hidden="true" /> Refine content with AI</span>
            </div>
          </div>
        </section>

        <section id="assistant" className="landing-section landing-assistant-section">
          <div className="landing-container landing-assistant-grid">
            <div className="landing-assistant-copy" data-landing-reveal>
              <p className="landing-eyebrow">A thoughtful creative partner</p>
              <h2>Your ideas, refined with AI.</h2>
              <p>
                Ask for a tighter headline, a clearer explanation, or a fresh way to tell the
                story. Keep what works and make every edit your own.
              </p>
              <ul>
                <li><Check aria-hidden="true" /> Improve and rewrite slide content</li>
                <li><Check aria-hidden="true" /> Expand or shorten your key points</li>
                <li><Check aria-hidden="true" /> Get suggestions in presentation context</li>
              </ul>
              <Link to={createPath} className="landing-text-link">
                Explore the workspace <ArrowRight aria-hidden="true" />
              </Link>
            </div>

            <div className="landing-conversation" data-landing-reveal>
              <div className="landing-conversation-top">
                <div className="landing-conversation-brand">
                  <span><PotatoMascot className="h-7 w-7" mood="happy" /></span>
                  <div><strong>PPTato Assistant</strong><small>Slide 04 · Market opportunity</small></div>
                </div>
                <span className="landing-online-indicator">In context</span>
              </div>
              <div className="landing-conversation-thread">
                <div className="landing-user-message">
                  Can you make this point sharper and easier to remember?
                </div>
                <div className="landing-assistant-message">
                  <span className="landing-assistant-label"><Sparkles aria-hidden="true" /> A clearer version</span>
                  <p>“Good ideas travel further when the story is simple.”</p>
                  <div className="landing-message-actions">
                    <span><Check aria-hidden="true" /> Use suggestion</span>
                    <span>Try another</span>
                  </div>
                </div>
                <div className="landing-prompt-suggestions">
                  <span>Shorten this</span>
                  <span>Make it more confident</span>
                  <span>Suggest a new slide</span>
                </div>
              </div>
              <div className="landing-conversation-input">
                <span>Ask about your presentation...</span>
                <span aria-hidden="true">
                  <ArrowRight aria-hidden="true" />
                </span>
              </div>
            </div>
          </div>
        </section>

        <section id="deliverables" className="landing-section landing-deliverables-section">
          <div className="landing-container">
            <div className="landing-deliverables-heading" data-landing-reveal>
              <div>
                <p className="landing-eyebrow">The story keeps going</p>
                <h2>Everything beyond slides.</h2>
              </div>
              <p>Give your presentation a life beyond the screen, with useful formats ready to share.</p>
            </div>

            <div className="landing-deliverables-grid">
              {DELIVERABLES.map(({ icon: Icon, title, description, preview }, index) => (
                <article
                  className={`landing-deliverable-card landing-deliverable-${index + 1}`}
                  key={title}
                  data-landing-reveal
                >
                  <div className="landing-deliverable-info">
                    <span className="landing-deliverable-icon"><Icon aria-hidden="true" /></span>
                    <h3>{title}</h3>
                    <p>{description}</p>
                  </div>
                  <ul className="landing-deliverable-preview" aria-label={`${title} preview`}>
                    {preview.map((item, itemIndex) => (
                      <li key={item}>
                        <span>{String(itemIndex + 1).padStart(2, '0')}</span>
                        {item}
                        {index === 0 && <span className="landing-preview-line" />}
                      </li>
                    ))}
                  </ul>
                </article>
              ))}
              <article className="landing-export-card" data-landing-reveal>
                <div className="landing-export-copy">
                  <span className="landing-deliverable-icon"><Presentation aria-hidden="true" /></span>
                  <h3>Ready when you are.</h3>
                  <p>Take your work with you. Export the presentation as a PowerPoint or PDF.</p>
                </div>
                <div className="landing-export-formats" aria-label="Available presentation export formats">
                  <span><strong>P</strong> PowerPoint <small>.PPTX</small></span>
                  <span><strong>PDF</strong> Portable document <small>.PDF</small></span>
                </div>
              </article>
            </div>
          </div>
        </section>

        <section className="landing-final-cta">
          <div className="landing-container landing-final-cta-inner" data-landing-reveal>
            <div>
              <p className="landing-eyebrow">Make your next idea count</p>
              <h2>Your next great presentation starts here.</h2>
              <p>Bring your ideas. Let PPTato help shape the story.</p>
            </div>
            <Link to={createPath} className="landing-button landing-button-primary">
              Create your first presentation <ArrowRight aria-hidden="true" />
            </Link>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  )
}
