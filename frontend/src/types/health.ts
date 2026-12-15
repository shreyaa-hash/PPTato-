export interface HealthResponse {
  status: 'ok'
  service: string
  version: string
  environment: string
  timestamp: string
}

export interface DatabaseHealthResponse {
  status: 'connected' | 'not_configured' | 'disconnected'
  configured: boolean
  connected: boolean
  database: string
  latency_ms: number | null
  message: string
  timestamp: string
}
