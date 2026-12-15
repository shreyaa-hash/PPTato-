import { useCallback, useEffect, useState } from 'react'
import { Navbar } from '../components/Navbar'
import { env } from '../config/env'
import { fetchBackendHealth, fetchDatabaseHealth } from '../services/api'
import type { DatabaseHealthResponse, HealthResponse } from '../types/health'

export function SystemStatusPage() {
  const [backendHealth, setBackendHealth] = useState<HealthResponse | null>(null)
  const [dbHealth, setDbHealth] = useState<DatabaseHealthResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [isChecking, setIsChecking] = useState(false)

  const checkConnections = useCallback(async () => {
    setIsChecking(true)
    setError(null)
    try {
      const [apiStatus, databaseStatus] = await Promise.all([
        fetchBackendHealth(),
        fetchDatabaseHealth(),
      ])
      setBackendHealth(apiStatus)
      setDbHealth(databaseStatus)
    } catch (err) {
      setBackendHealth(null)
      setDbHealth(null)
      setError(err instanceof Error ? err.message : 'Unable to reach backend API')
    } finally {
      setIsChecking(false)
    }
  }, [])

  useEffect(() => {
    void checkConnections()
  }, [checkConnections])

  return (
    <div className="min-h-screen bg-[#FAF9FF] text-slate-900">
      <Navbar />
      <main className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        <section className="rounded-2xl border border-purple-100 bg-white p-8 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-purple-100 pb-6">
            <div>
              <span className="inline-flex items-center rounded-full bg-purple-50 px-3 py-1 text-xs font-semibold text-purple-700 ring-1 ring-purple-200">
                Service Health Diagnostics
              </span>
              <h1 className="mt-3 text-2xl font-bold tracking-tight text-slate-900">
                PPTato System Status
              </h1>
              <p className="mt-1 text-sm text-slate-500">
                Live connectivity check for FastAPI and MongoDB Atlas.
              </p>
            </div>

            <button
              type="button"
              onClick={() => void checkConnections()}
              disabled={isChecking}
              className="rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isChecking ? 'Checking...' : 'Re-check Status'}
            </button>
          </div>

          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-800">FastAPI Backend</h2>
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    backendHealth?.status === 'ok' ? 'bg-emerald-500' : 'bg-rose-500'
                  }`}
                />
              </div>
              <p className="mt-2 break-all text-xs text-slate-500">
                Endpoint: {env.apiBaseUrl}/api/health
              </p>
              {backendHealth ? (
                <dl className="mt-3 space-y-1 text-xs text-slate-700">
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Status</dt>
                    <dd className="font-mono font-semibold text-emerald-600">
                      {backendHealth.status}
                    </dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Version</dt>
                    <dd className="font-mono">{backendHealth.version}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Environment</dt>
                    <dd className="font-mono">{backendHealth.environment}</dd>
                  </div>
                </dl>
              ) : (
                <p className="mt-3 text-xs text-slate-500">
                  {error ? 'Backend unreachable' : 'Checking...'}
                </p>
              )}
            </div>

            <div className="rounded-xl border border-purple-100 bg-[#FAF9FF] p-4">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-800">MongoDB Atlas</h2>
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    dbHealth?.connected
                      ? 'bg-emerald-500'
                      : dbHealth?.status === 'not_configured'
                        ? 'bg-amber-500'
                        : 'bg-rose-500'
                  }`}
                />
              </div>
              <p className="mt-2 break-all text-xs text-slate-500">
                Endpoint: {env.apiBaseUrl}/api/health/db
              </p>
              {dbHealth ? (
                <dl className="mt-3 space-y-1 text-xs text-slate-700">
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Status</dt>
                    <dd className="font-mono font-semibold">{dbHealth.status}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Database</dt>
                    <dd className="font-mono">{dbHealth.database}</dd>
                  </div>
                  <div className="flex justify-between">
                    <dt className="text-slate-500">Latency</dt>
                    <dd className="font-mono">
                      {dbHealth.latency_ms !== null ? `${dbHealth.latency_ms} ms` : '—'}
                    </dd>
                  </div>
                  <p className="pt-1 text-slate-500">{dbHealth.message}</p>
                </dl>
              ) : (
                <p className="mt-3 text-xs text-slate-500">
                  {error ? 'Waiting for backend' : 'Checking...'}
                </p>
              )}
            </div>
          </div>

          {error && (
            <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
              {error}
            </div>
          )}
        </section>
      </main>
    </div>
  )
}
