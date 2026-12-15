import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import {
  ApiError,
  fetchCurrentUser,
  loginUser,
  logoutUser,
  signupUser,
} from '../services/api'
import type { LoginPayload, SignupPayload, User } from '../types/auth'

const TOKEN_STORAGE_KEY = 'pptato_access_token'

interface AuthContextValue {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  sessionNotice: string | null
  clearSessionNotice: () => void
  login: (payload: LoginPayload) => Promise<User>
  signup: (payload: SignupPayload) => Promise<User>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => {
    try {
      return localStorage.getItem(TOKEN_STORAGE_KEY)
    } catch {
      return null
    }
  })
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState<boolean>(() => Boolean(token))
  const [sessionNotice, setSessionNotice] = useState<string | null>(null)

  const persistToken = useCallback((nextToken: string | null) => {
    setToken(nextToken)
    try {
      if (nextToken) {
        localStorage.setItem(TOKEN_STORAGE_KEY, nextToken)
      } else {
        localStorage.removeItem(TOKEN_STORAGE_KEY)
      }
    } catch {
      // Ignore storage failures in restricted browser modes.
    }
  }, [])

  useEffect(() => {
    let active = true

    async function hydrateSession() {
      if (!token) {
        if (active) {
          setUser(null)
          setIsLoading(false)
        }
        return
      }

      setIsLoading(true)
      try {
        const currentUser = await fetchCurrentUser(token)
        if (active) {
          setUser(currentUser)
          setSessionNotice(null)
        }
      } catch (err) {
        if (!active) return
        if (err instanceof ApiError && err.status === 401) {
          persistToken(null)
          setUser(null)
          setSessionNotice(err.message || 'Your session expired. Please log in again.')
        } else {
          // Keep UI responsive without leaving stale user state on auth check errors.
          persistToken(null)
          setUser(null)
        }
      } finally {
        if (active) {
          setIsLoading(false)
        }
      }
    }

    void hydrateSession()

    return () => {
      active = false
    }
  }, [token, persistToken])

  const login = useCallback(
    async (payload: LoginPayload): Promise<User> => {
      const result = await loginUser(payload)
      setSessionNotice(null)
      setUser(result.user)
      persistToken(result.access_token)
      return result.user
    },
    [persistToken],
  )

  const signup = useCallback(
    async (payload: SignupPayload): Promise<User> => {
      const result = await signupUser(payload)
      setSessionNotice(null)
      setUser(result.user)
      persistToken(result.access_token)
      return result.user
    },
    [persistToken],
  )

  const logout = useCallback(async (): Promise<void> => {
    const activeToken = token
    persistToken(null)
    setUser(null)
    setSessionNotice(null)

    if (activeToken) {
      try {
        await logoutUser(activeToken)
      } catch {
        // Local session is already cleared; ignore expired/offline logout call errors.
      }
    }
  }, [token, persistToken])

  const clearSessionNotice = useCallback(() => {
    setSessionNotice(null)
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      isAuthenticated: Boolean(user && token),
      isLoading,
      sessionNotice,
      clearSessionNotice,
      login,
      signup,
      logout,
    }),
    [user, token, isLoading, sessionNotice, clearSessionNotice, login, signup, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider.')
  }
  return ctx
}
