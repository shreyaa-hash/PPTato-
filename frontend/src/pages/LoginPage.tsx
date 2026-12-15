import { CheckCircle2, Info, Loader2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { PasswordField } from '../components/PasswordField'
import { useAuth } from '../context/AuthContext'
import { ApiError } from '../services/api'

interface LoginErrors {
  email?: string
  password?: string
}

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const {
    login,
    isAuthenticated,
    isLoading: authLoading,
    sessionNotice,
    clearSessionNotice,
  } = useAuth()

  const redirectTo =
    (location.state as { from?: { pathname?: string } } | null)?.from?.pathname || '/dashboard'

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<LoginErrors>({})
  const [serverError, setServerError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  if (!authLoading && isAuthenticated && !successMessage) {
    return <Navigate to={redirectTo} replace />
  }

  function validate(): boolean {
    const errors: LoginErrors = {}
    if (!EMAIL_REGEX.test(email.trim())) {
      errors.email = 'Please enter a valid email address.'
    }
    if (!password) {
      errors.password = 'Please enter your password.'
    }
    setFieldErrors(errors)
    return Object.keys(errors).length === 0
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setServerError(null)
    setSuccessMessage(null)
    clearSessionNotice()

    if (!validate()) {
      return
    }

    setIsSubmitting(true)
    try {
      await login({
        email: email.trim().toLowerCase(),
        password,
      })
      setSuccessMessage('Welcome back! Opening your workspace...')
      window.setTimeout(() => {
        navigate(redirectTo, { replace: true })
      }, 350)
    } catch (err) {
      if (err instanceof ApiError) {
        setServerError(err.message)
      } else {
        setServerError('Unable to reach the server. Please check your connection and try again.')
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout title="Welcome back" subtitle="Sign in to access your PPTato workspace.">
      <form onSubmit={(e) => void handleSubmit(e)} noValidate className="space-y-4">
        {sessionNotice && !serverError && (
          <div
            role="status"
            className="flex items-center gap-2 rounded-xl border border-purple-200 bg-purple-50 px-3.5 py-2.5 text-xs font-medium text-purple-800"
          >
            <Info className="h-4 w-4 shrink-0" />
            <span>{sessionNotice}</span>
          </div>
        )}

        {serverError && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs font-medium text-rose-700"
          >
            {serverError}
          </div>
        )}

        {successMessage && (
          <div
            role="status"
            className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs font-medium text-emerald-700"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{successMessage}</span>
          </div>
        )}

        <div>
          <label htmlFor="email" className="block text-sm font-medium text-slate-700">
            Email address
          </label>
          <input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="alex@example.com"
            disabled={isSubmitting}
            aria-invalid={Boolean(fieldErrors.email)}
            className={`mt-1.5 w-full rounded-xl border bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 transition focus:outline-none focus:ring-2 ${
              fieldErrors.email
                ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
                : 'border-purple-200 focus:border-purple-500 focus:ring-purple-100'
            } disabled:cursor-not-allowed disabled:bg-slate-50`}
          />
          {fieldErrors.email && (
            <p className="mt-1.5 text-xs font-medium text-rose-600">{fieldErrors.email}</p>
          )}
        </div>

        <PasswordField
          id="password"
          label="Password"
          value={password}
          onChange={setPassword}
          autoComplete="current-password"
          error={fieldErrors.password}
          disabled={isSubmitting}
        />

        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-purple-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
          <span>{isSubmitting ? 'Signing in...' : 'Log in'}</span>
        </button>

        <p className="pt-2 text-center text-xs text-slate-500">
          New to PPTato?{' '}
          <Link to="/signup" className="font-semibold text-purple-600 hover:text-purple-700">
            Create an account
          </Link>
        </p>
      </form>
    </AuthLayout>
  )
}
