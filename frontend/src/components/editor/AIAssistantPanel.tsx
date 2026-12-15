import {
  Check,
  Loader2,
  Send,
  Sparkles,
  Trash2,
  Wand2,
  X,
} from 'lucide-react'
import { useState, type FormEvent } from 'react'
import {
  requestAssistantSuggestion,
  sendAssistantChat,
} from '../../services/api'
import type {
  AssistantActionType,
  AssistantChatTurn,
  AssistantProposedChange,
  AssistantSlideInput,
  RewriteTone,
} from '../../types/assistant'
import type { PresentationSlide } from '../../types/presentation'
import { PotatoMascot } from '../PotatoMascot'

interface SessionMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  model?: string
  proposedChange?: AssistantProposedChange | null
  decision?: 'pending' | 'applied' | 'discarded'
}

interface AIAssistantPanelProps {
  isOpen: boolean
  token: string
  projectId: string
  presentationTitle: string
  themeName: string
  slides: PresentationSlide[]
  activeSlide: PresentationSlide
  onClose: () => void
  onApplyChange: (change: AssistantProposedChange) => void
  onUnauthorized: () => void
}

const SUGGESTED_PROMPTS = [
  'Improve the clarity and wording of this slide',
  'Convert this slide into concise bullet points',
  'Suggest a new slide with a concrete example',
  'Review the whole presentation for tone and structure',
]

function sanitizeSlidesForAssistant(slides: PresentationSlide[]): AssistantSlideInput[] {
  return slides.map((s) => ({
    id: s.id,
    slide_number: s.slide_number,
    slide_type: s.slide_type,
    layout: s.layout,
    title: s.title,
    subtitle: s.subtitle,
    key_points: s.key_points,
    content: s.content,
    elements: (s.elements ?? []).map((el) => {
      if (el.type === 'text') return { type: 'text', label: el.text.slice(0, 80) }
      if (el.type === 'image') return { type: 'image', label: el.alt.slice(0, 80) }
      if (el.type === 'shape') return { type: 'shape', label: el.label.slice(0, 80) }
      return { type: 'chart', label: `${el.chart_type}: ${el.title}`.slice(0, 80) }
    }),
  }))
}

export function AIAssistantPanel({
  isOpen,
  token,
  projectId,
  presentationTitle,
  themeName,
  slides,
  activeSlide,
  onClose,
  onApplyChange,
  onUnauthorized,
}: AIAssistantPanelProps) {
  const [messages, setMessages] = useState<SessionMessage[]>([])
  const [input, setInput] = useState('')
  const [rewriteTone, setRewriteTone] = useState<RewriteTone>('professional')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!isOpen) return null

  function buildHistory(): AssistantChatTurn[] {
    return messages.slice(-8).map((m) => ({
      role: m.role,
      content: m.content,
    }))
  }

  async function handleChatSend(promptText: string) {
    const trimmed = promptText.trim()
    if (!trimmed || isLoading) return

    setError(null)
    const userMsg: SessionMessage = {
      id: `u_${Date.now()}`,
      role: 'user',
      content: trimmed,
    }
    setMessages((prev) => [...prev, userMsg])
    setInput('')
    setIsLoading(true)

    try {
      const res = await sendAssistantChat(token, projectId, {
        message: trimmed,
        selected_slide_id: activeSlide.id,
        presentation_title: presentationTitle,
        theme_name: themeName,
        slides: sanitizeSlidesForAssistant(slides),
        history: buildHistory(),
      })

      setMessages((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: 'assistant',
          content: res.reply,
          model: res.model,
          proposedChange: res.proposed_change,
          decision: res.proposed_change ? 'pending' : undefined,
        },
      ])
    } catch (err) {
      if (err instanceof Error && 'status' in err && (err as { status: number }).status === 401) {
        onUnauthorized()
        return
      }
      setError(err instanceof Error ? err.message : 'AI assistant request failed.')
    } finally {
      setIsLoading(false)
    }
  }

  async function handleQuickAction(
    action: AssistantActionType,
    label: string,
    tone?: RewriteTone,
  ) {
    if (isLoading) return
    setError(null)

    const userMsg: SessionMessage = {
      id: `u_${Date.now()}`,
      role: 'user',
      content: `${label} (Slide ${activeSlide.slide_number}: "${activeSlide.title}")`,
    }
    setMessages((prev) => [...prev, userMsg])
    setIsLoading(true)

    try {
      const res = await requestAssistantSuggestion(token, projectId, {
        action,
        selected_slide_id: activeSlide.id,
        tone,
        presentation_title: presentationTitle,
        theme_name: themeName,
        slides: sanitizeSlidesForAssistant(slides),
      })

      setMessages((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: 'assistant',
          content: res.reply,
          model: res.model,
          proposedChange: res.proposed_change,
          decision: res.proposed_change ? 'pending' : undefined,
        },
      ])
    } catch (err) {
      if (err instanceof Error && 'status' in err && (err as { status: number }).status === 401) {
        onUnauthorized()
        return
      }
      setError(err instanceof Error ? err.message : 'AI assistant action failed.')
    } finally {
      setIsLoading(false)
    }
  }

  function handleDecision(messageId: string, decision: 'applied' | 'discarded') {
    const targetMsg = messages.find((m) => m.id === messageId)
    if (decision === 'applied' && targetMsg?.proposedChange) {
      onApplyChange(targetMsg.proposedChange)
    }
    setMessages((prev) =>
      prev.map((m) => (m.id === messageId ? { ...m, decision } : m)),
    )
  }

  function handleFormSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    void handleChatSend(input)
  }

  return (
    <aside className="flex w-full flex-col border-t border-purple-200 bg-white lg:max-h-[calc(100vh-140px)] lg:w-96 lg:shrink-0 lg:border-l lg:border-t-0">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-purple-100 px-4 py-3">
        <div className="flex items-center gap-2">
          <PotatoMascot className="h-7 w-7" mood="happy" />
          <div>
            <h2 className="flex items-center gap-1 text-xs font-bold text-slate-900">
              <Sparkles className="h-3.5 w-3.5 text-purple-600" />
              AI Assistant
            </h2>
            <p className="text-[10px] text-slate-500">
              Active: Slide {activeSlide.slide_number}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          {messages.length > 0 && (
            <button
              type="button"
              onClick={() => {
                setMessages([])
                setError(null)
              }}
              title="Clear conversation"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-purple-50 hover:text-slate-700"
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          )}
          <button
            type="button"
            onClick={onClose}
            aria-label="Close AI assistant"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-purple-50 hover:text-slate-700"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="border-b border-purple-100 bg-[#FAF9FF] p-3">
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void handleQuickAction('improve_slide', 'Improve slide')}
            className="rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-purple-800 hover:bg-purple-50 disabled:opacity-50"
          >
            Improve Slide
          </button>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void handleQuickAction('expand', 'Expand slide')}
            className="rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
          >
            Expand
          </button>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void handleQuickAction('shorten', 'Shorten slide')}
            className="rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
          >
            Shorten
          </button>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void handleQuickAction('to_bullets', 'Convert to bullets')}
            className="rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
          >
            To Bullets
          </button>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void handleQuickAction('generate_content', 'Suggest new slide')}
            className="rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
          >
            New Slide Idea
          </button>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => void handleQuickAction('review_presentation', 'Review presentation')}
            className="rounded-lg border border-purple-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-purple-50 disabled:opacity-50"
          >
            Review Deck
          </button>
        </div>

        <div className="mt-2 flex items-center gap-1.5">
          <select
            value={rewriteTone}
            onChange={(e) => setRewriteTone(e.target.value as RewriteTone)}
            disabled={isLoading}
            aria-label="Rewrite tone"
            className="flex-1 rounded-lg border border-purple-200 bg-white px-2 py-1 text-[11px] text-slate-700"
          >
            <option value="professional">Professional tone</option>
            <option value="academic">Academic tone</option>
            <option value="simple_english">Simple English</option>
            <option value="persuasive">Persuasive tone</option>
            <option value="concise">Concise tone</option>
          </select>
          <button
            type="button"
            disabled={isLoading}
            onClick={() =>
              void handleQuickAction(
                'rewrite',
                `Rewrite (${rewriteTone.replace('_', ' ')})`,
                rewriteTone,
              )
            }
            className="inline-flex items-center gap-1 rounded-lg bg-purple-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-purple-700 disabled:opacity-50"
          >
            <Wand2 className="h-3 w-3" />
            Rewrite
          </button>
        </div>
      </div>

      {/* Chat Thread */}
      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.length === 0 ? (
          <div className="space-y-3">
            <p className="text-xs text-slate-500">
              Ask me to improve wording, change tone, add slides, or review your deck. Nothing is
              applied until you click <strong>Apply</strong>.
            </p>
            <div className="space-y-1.5">
              {SUGGESTED_PROMPTS.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  onClick={() => void handleChatSend(prompt)}
                  className="block w-full rounded-xl border border-purple-100 bg-[#FAF9FF] px-3 py-2 text-left text-xs text-slate-700 transition hover:border-purple-300 hover:bg-purple-50"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`rounded-2xl p-3 text-xs leading-relaxed ${
                msg.role === 'user'
                  ? 'ml-6 bg-purple-600 text-white'
                  : 'mr-3 border border-purple-100 bg-[#FAF9FF] text-slate-800'
              }`}
            >
              <p className="whitespace-pre-wrap">{msg.content}</p>

              {/* Proposed Change Preview */}
              {msg.proposedChange &&
                msg.proposedChange.change_type !== 'none' &&
                (msg.proposedChange.updated_slide || msg.proposedChange.new_slide) && (
                  <div className="mt-3 rounded-xl border border-purple-200 bg-white p-3 text-slate-800">
                    <div className="flex items-center justify-between gap-2">
                      <span className="rounded bg-purple-100 px-2 py-0.5 text-[10px] font-bold uppercase text-purple-800">
                        {msg.proposedChange.change_type === 'add_slide'
                          ? 'Proposed New Slide'
                          : 'Proposed Slide Edit'}
                      </span>
                      {msg.decision === 'applied' && (
                        <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                          <Check className="h-3 w-3" />
                          Applied
                        </span>
                      )}
                      {msg.decision === 'discarded' && (
                        <span className="text-[11px] font-medium text-slate-400">Discarded</span>
                      )}
                    </div>

                    {msg.proposedChange.summary && (
                      <p className="mt-1.5 text-[11px] text-slate-500">
                        {msg.proposedChange.summary}
                      </p>
                    )}

                    {(() => {
                      const preview =
                        msg.proposedChange.updated_slide || msg.proposedChange.new_slide
                      if (!preview) return null
                      return (
                        <div className="mt-2 space-y-1 border-t border-purple-50 pt-2">
                          <p className="text-xs font-bold text-slate-900">{preview.title}</p>
                          {preview.subtitle && (
                            <p className="text-[11px] text-slate-600">{preview.subtitle}</p>
                          )}
                          {preview.content && (
                            <p className="text-[11px] text-slate-600">{preview.content}</p>
                          )}
                          {preview.key_points.length > 0 && (
                            <ul className="list-disc space-y-0.5 pl-4 text-[11px] text-slate-700">
                              {preview.key_points.map((pt, idx) => (
                                <li key={idx}>{pt}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                      )
                    })()}

                    {msg.decision === 'pending' && (
                      <div className="mt-3 flex gap-2">
                        <button
                          type="button"
                          onClick={() => handleDecision(msg.id, 'applied')}
                          className="flex-1 rounded-lg bg-purple-600 px-3 py-1.5 text-[11px] font-semibold text-white hover:bg-purple-700"
                        >
                          Apply
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDecision(msg.id, 'discarded')}
                          className="flex-1 rounded-lg border border-purple-200 bg-white px-3 py-1.5 text-[11px] font-semibold text-slate-700 hover:bg-purple-50"
                        >
                          Discard
                        </button>
                      </div>
                    )}
                  </div>
                )}
            </div>
          ))
        )}

        {isLoading && (
          <div className="flex items-center gap-2 rounded-xl border border-purple-100 bg-[#FAF9FF] px-3 py-2 text-xs text-purple-700">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            <span>PPTato Assistant is thinking...</span>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700"
          >
            {error}
          </div>
        )}
      </div>

      {/* Input Form */}
      <form onSubmit={handleFormSubmit} className="border-t border-purple-100 p-3">
        <div className="flex items-center gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask PPTato to improve or add slides..."
            disabled={isLoading}
            className="min-w-0 flex-1 rounded-xl border border-purple-200 bg-white px-3 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-purple-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={isLoading || !input.trim()}
            aria-label="Send message"
            className="rounded-xl bg-purple-600 p-2 text-white transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </form>
    </aside>
  )
}
