import { CheckCircle2, Loader2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { AuthLayout } from '../components/AuthLayout'
import { PasswordField } from '../components/PasswordField'
import { useAuth } from '../context/AuthContext'
import { ApiError } from '../services/api'

interface SignupErrors {
  name?: string
  email?: string
  password?: string
  confirmPassword?: string
}

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

export function SignupPage() {
  const navigate = useNavigate()
  const { signup, isAuthenticated, isLoading: authLoading } = useAuth()

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<SignupErrors>({})
  const [serverError, setServerError] = useState<string | null>(null)
  const [successMessage, setSuccessMessage] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  if (!authLoading && isAuthenticated && !successMessage) {
    return <Navigate to="/dashboard" replace />
  }

  function validate(): boolean {
    const errors: SignupErrors = {}
    const trimmedName = name.trim()
    const trimmedEmail = email.trim()

    if (trimmedName.length < 2) {
      errors.name = 'Please enter your name (at least 2 characters).'
    }
    if (!EMAIL_REGEX.test(trimmedEmail)) {
      errors.email = 'Please enter a valid email address.'
    }
    if (password.length < 8) {
      errors.password = 'Password must be at least 8 characters.'
    } else if (!/[A-Za-z]/.test(password) || !/\d/.test(password)) {
      errors.password = 'Password must include at least one letter and one number.'
    }
    if (confirmPassword !== password) {
      errors.confirmPassword = 'Passwords do not match.'
    }

    setFieldErrors(errors)
    return Object.keys(errors).length === 0
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setServerError(null)
    setSuccessMessage(null)

    if (!validate()) {
      return
    }

    setIsSubmitting(true)
    try {
      await signup({
        name: name.trim(),
        email: email.trim().toLowerCase(),
        password,
      })
      setSuccessMessage('Account created! Redirecting to your dashboard...')
      window.setTimeout(() => {
        navigate('/dashboard', { replace: true })
      }, 450)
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
    <AuthLayout
      title="Create your PPTato account"
      subtitle="Ideas in. Magic out. Start your workspace in seconds."
    >
      <form onSubmit={(e) => void handleSubmit(e)} noValidate className="space-y-4">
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
          <label htmlFor="name" className="block text-sm font-medium text-slate-700">
            Full name
          </label>
          <input
            id="name"
            name="name"
            type="text"
            autoComplete="name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Alex Rivera"
            disabled={isSubmitting}
            aria-invalid={Boolean(fieldErrors.name)}
            className={`mt-1.5 w-full rounded-xl border bg-white px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 transition focus:outline-none focus:ring-2 ${
              fieldErrors.name
                ? 'border-rose-300 focus:border-rose-400 focus:ring-rose-100'
                : 'border-purple-200 focus:border-purple-500 focus:ring-purple-100'
            } disabled:cursor-not-allowed disabled:bg-slate-50`}
          />
          {fieldErrors.name && (
            <p className="mt-1.5 text-xs font-medium text-rose-600">{fieldErrors.name}</p>
          )}
        </div>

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
          autoComplete="new-password"
          error={fieldErrors.password}
          helperText="At least 8 characters, including a letter and a number."
          disabled={isSubmitting}
        />

        <PasswordField
          id="confirmPassword"
          label="Confirm password"
          value={confirmPassword}
          onChange={setConfirmPassword}
          autoComplete="new-password"
          error={fieldErrors.confirmPassword}
          disabled={isSubmitting}
        />

        <button
          type="submit"
          disabled={isSubmitting}
          className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-purple-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" />}
          <span>{isSubmitting ? 'Creating account...' : 'Get Started'}</span>
        </button>

        <p className="pt-2 text-center text-xs text-slate-500">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-purple-600 hover:text-purple-700">
            Log in
          </Link>
        </p>
      </form>
    </AuthLayout>
  )
}
