import {
  ArrowRight,
  CheckCircle2,
  FileText,
  Layers,
  PenLine,
  Sparkles,
  Wand2,
} from 'lucide-react'
import { Link } from 'react-router-dom'
import { Footer } from '../components/Footer'
import { Navbar } from '../components/Navbar'
import { PotatoMascot } from '../components/PotatoMascot'
import { useAuth } from '../context/AuthContext'

const FEATURES = [
  {
    icon: Sparkles,
    title: 'AI Presentation Creation',
    description:
      'Turn a rough topic or outline into a structured, cohesive slide deck with clear narrative flow and balanced layouts.',
  },
  {
    icon: PenLine,
    title: 'Effortless Slide Editing',
    description:
      'Refine talking points, tighten copy, and adjust slide structure inside a focused workspace built for clarity.',
  },
  {
    icon: FileText,
    title: 'Document-to-Presentation',
    description:
      'Convert briefs, notes, and source documents into executive-ready presentations without manual copy-pasting.',
  },
] as const

export function LandingPage() {
  const { isAuthenticated } = useAuth()

  return (
    <div className="flex min-h-screen flex-col bg-[#FAF9FF] text-slate-900">
      <Navbar />

      <main className="flex-1">
        {/* Hero Section */}
        <section className="mx-auto max-w-6xl px-4 pb-16 pt-14 sm:px-6 sm:pt-20 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <div className="inline-flex items-center gap-2 rounded-full border border-purple-200 bg-purple-50 px-3.5 py-1.5 text-xs font-semibold text-purple-700">
                <Wand2 className="h-3.5 w-3.5" />
                <span>Ideas in. Magic out.</span>
              </div>

              <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl lg:text-[3.25rem] lg:leading-[1.12]">
                Turn raw ideas into{' '}
                <span className="text-purple-600">polished presentations</span> in minutes.
              </h1>

              <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
                PPTato is your calm, AI-powered presentation workspace. Draft decks from a prompt,
                convert documents into slides, and refine every frame with ease.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link
                  to={isAuthenticated ? '/dashboard' : '/signup'}
                  className="inline-flex items-center gap-2 rounded-xl bg-purple-600 px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-purple-600"
                >
                  <span>Create your presentation</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>

                <a
                  href="#features"
                  className="inline-flex items-center gap-2 rounded-xl border border-purple-200 bg-white px-6 py-3 text-sm font-semibold text-slate-700 transition hover:border-purple-300 hover:bg-purple-50"
                >
                  Explore features
                </a>
              </div>

              <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-purple-600" />
                  Clean slide structure
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-purple-600" />
                  PowerPoint (.pptx) ready architecture
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-purple-600" />
                  Built for fast iteration
                </span>
              </div>
            </div>

            {/* Mascot & Brand Card */}
            <div className="lg:col-span-5">
              <div className="rounded-3xl border border-purple-100 bg-white p-7 shadow-sm">
                <div className="flex flex-col items-center rounded-2xl bg-[#F5F3FF] px-6 py-8 text-center">
                  <PotatoMascot className="h-28 w-28" mood="presenting" />
                  <span className="mt-4 rounded-full bg-white px-3 py-1 text-xs font-semibold text-purple-700 ring-1 ring-purple-200">
                    Meet Tato, your deck companion
                  </span>
                  <p className="mt-3 max-w-xs text-sm text-slate-600">
                    &ldquo;Drop in a brief or document, and we&rsquo;ll organize it into crisp,
                    editable slides.&rdquo;
                  </p>
                </div>

                <div className="mt-5 grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-xl bg-[#FAF9FF] p-3 ring-1 ring-purple-100">
                    <p className="text-xs font-medium text-slate-500">Step 1</p>
                    <p className="mt-0.5 text-xs font-semibold text-slate-800">Share Idea</p>
                  </div>
                  <div className="rounded-xl bg-[#FAF9FF] p-3 ring-1 ring-purple-100">
                    <p className="text-xs font-medium text-slate-500">Step 2</p>
                    <p className="mt-0.5 text-xs font-semibold text-slate-800">Shape Slides</p>
                  </div>
                  <div className="rounded-xl bg-[#FAF9FF] p-3 ring-1 ring-purple-100">
                    <p className="text-xs font-medium text-slate-500">Step 3</p>
                    <p className="mt-0.5 text-xs font-semibold text-slate-800">Present</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="border-y border-purple-100 bg-white py-16 sm:py-20">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-wider text-purple-600">
                Capabilities
              </p>
              <h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                Everything you need to go from draft to deck
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
                Designed to feel approachable on day one while staying structured for real team
                workflows.
              </p>
            </div>

            <div className="mt-10 grid gap-6 md:grid-cols-3">
              {FEATURES.map((feature) => {
                const Icon = feature.icon
                return (
                  <article
                    key={feature.title}
                    className="rounded-2xl border border-purple-100 bg-[#FAF9FF] p-6 transition hover:border-purple-200 hover:bg-white hover:shadow-sm"
                  >
                    <div className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-purple-100 text-purple-700">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="mt-4 text-lg font-semibold text-slate-900">{feature.title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-slate-600">
                      {feature.description}
                    </p>
                  </article>
                )
              })}
            </div>
          </div>
        </section>

        {/* Product Preview / Mockup Section */}
        <section id="preview" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
          <div className="text-center">
            <p className="text-xs font-semibold uppercase tracking-wider text-purple-600">
              Product Preview
            </p>
            <h2 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              A focused workspace built around your slides
            </h2>
            <p className="mx-auto mt-3 max-w-2xl text-sm text-slate-600 sm:text-base">
              Outline slides on the left, edit content on a distraction-free canvas, and guide
              revisions with natural prompts.
            </p>
          </div>

          {/* Static SaaS Workspace Mockup */}
          <div className="mt-10 overflow-hidden rounded-2xl border border-purple-200/80 bg-white shadow-sm">
            {/* Mockup Window Chrome */}
            <div className="flex items-center justify-between border-b border-purple-100 bg-[#F5F3FF] px-4 py-3">
              <div className="flex items-center gap-2">
                <span className="h-2.5 w-2.5 rounded-full bg-purple-300" />
                <span className="h-2.5 w-2.5 rounded-full bg-purple-200" />
                <span className="h-2.5 w-2.5 rounded-full bg-purple-200" />
                <span className="ml-3 text-xs font-semibold text-slate-700">
                  Q4 Product Launch Deck.pptx
                </span>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-2.5 py-1 text-[11px] font-medium text-purple-700 ring-1 ring-purple-200">
                <Layers className="h-3 w-3" />
                Workspace Preview
              </span>
            </div>

            <div className="grid gap-0 lg:grid-cols-12">
              {/* Left Slide Rail */}
              <aside className="border-b border-purple-100 bg-[#FAF9FF] p-4 lg:col-span-3 lg:border-b-0 lg:border-r">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  Slides (4)
                </p>
                <div className="mt-3 space-y-2.5">
                  <div className="rounded-lg border border-purple-100 bg-white p-2.5 text-xs text-slate-500">
                    1 · Title &amp; Vision
                  </div>
                  <div className="rounded-lg border-2 border-purple-500 bg-purple-50/70 p-2.5 text-xs font-semibold text-purple-900">
                    2 · Growth Highlights
                  </div>
                  <div className="rounded-lg border border-purple-100 bg-white p-2.5 text-xs text-slate-500">
                    3 · Customer Roadmap
                  </div>
                  <div className="rounded-lg border border-purple-100 bg-white p-2.5 text-xs text-slate-500">
                    4 · Next Steps
                  </div>
                </div>
              </aside>

              {/* Center Slide Canvas */}
              <div className="bg-slate-50/70 p-6 sm:p-8 lg:col-span-6">
                <div className="rounded-xl border border-purple-100 bg-white p-6 shadow-xs">
                  <span className="inline-block rounded-md bg-purple-50 px-2.5 py-1 text-[11px] font-semibold text-purple-700">
                    Slide 02
                  </span>
                  <h3 className="mt-3 text-xl font-bold text-slate-900">
                    Q4 Momentum &amp; Key Metrics
                  </h3>
                  <p className="mt-1.5 text-xs text-slate-500">
                    Clear narrative summary paired with structured metric cards.
                  </p>

                  <div className="mt-5 grid grid-cols-3 gap-3">
                    <div className="rounded-lg bg-[#F5F3FF] p-3">
                      <p className="text-[11px] text-slate-500">Deck Speed</p>
                      <p className="mt-1 text-base font-bold text-purple-700">3.4x</p>
                    </div>
                    <div className="rounded-lg bg-[#F5F3FF] p-3">
                      <p className="text-[11px] text-slate-500">Slides Ready</p>
                      <p className="mt-1 text-base font-bold text-purple-700">12</p>
                    </div>
                    <div className="rounded-lg bg-[#F5F3FF] p-3">
                      <p className="text-[11px] text-slate-500">Export</p>
                      <p className="mt-1 text-base font-bold text-purple-700">.pptx</p>
                    </div>
                  </div>
                </div>
              </div>

              {/* Right Assistant Panel */}
              <aside className="border-t border-purple-100 bg-white p-4 lg:col-span-3 lg:border-l lg:border-t-0">
                <div className="flex items-center gap-2">
                  <PotatoMascot className="h-7 w-7" mood="happy" />
                  <p className="text-xs font-semibold text-slate-800">PPTato Assistant</p>
                </div>
                <div className="mt-3 rounded-xl bg-[#FAF9FF] p-3 text-xs leading-relaxed text-slate-600 ring-1 ring-purple-100">
                  &ldquo;Summarize our Q4 launch memo into 8 clean slides with an executive
                  overview.&rdquo;
                </div>
                <div className="mt-3 rounded-xl border border-dashed border-purple-200 bg-purple-50/40 p-3 text-[11px] text-purple-700">
                  Ideas in. Magic out.
                </div>
              </aside>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  )
}
