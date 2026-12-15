const rawBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
const parsedGenTimeout = Number(import.meta.env.VITE_AI_GENERATION_TIMEOUT_MS)

export const env = {
  apiBaseUrl: rawBaseUrl.replace(/\/+$/, ''),
  aiGenerationTimeoutMs:
    Number.isFinite(parsedGenTimeout) && parsedGenTimeout >= 10000 ? parsedGenTimeout : 210000,
} as const
