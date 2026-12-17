import { Activity, FolderKanban, Home, LogOut, Menu, Plus, Settings, X } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { BrandLogo } from '../BrandLogo'
import { PotatoMascot } from '../PotatoMascot'

interface DashboardLayoutProps {
  title: string
  children: ReactNode
  onCreateProject?: () => void
  isCreating?: boolean
}

export function DashboardLayout({
  title,
  children,
  onCreateProject,
  isCreating = false,
}: DashboardLayoutProps) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [isLoggingOut, setIsLoggingOut] = useState(false)

  async function handleLogout() {
    setIsLoggingOut(true)
    await logout()
    navigate('/login', { replace: true })
  }

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
      isActive
        ? 'bg-lavender text-indigo'
        : 'text-secondary-text hover:bg-cloud hover:text-ink'
    }`

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between p-3.5">
      <div>
        <div className="flex items-center justify-between px-1 pb-6">
          <BrandLogo showTagline />
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation menu"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-purple-50 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {onCreateProject && (
          <button
            type="button"
            onClick={() => {
              setSidebarOpen(false)
              onCreateProject()
            }}
            disabled={isCreating}
            className="pptato-primary-button mb-5 w-full px-4 py-2.5 text-sm disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Plus className="h-4 w-4" />
            <span>{isCreating ? 'Creating...' : 'Create Presentation'}</span>
          </button>
        )}

        <nav className="space-y-1" aria-label="Dashboard navigation">
          <NavLink to="/dashboard" end className={navLinkClass} onClick={() => setSidebarOpen(false)}>
            <FolderKanban className="h-4 w-4" />
            <span>Dashboard</span>
          </NavLink>
          <NavLink to="/status" className={navLinkClass} onClick={() => setSidebarOpen(false)}>
            <Activity className="h-4 w-4" />
            <span>System Status</span>
          </NavLink>
          <NavLink to="/settings" className={navLinkClass} onClick={() => setSidebarOpen(false)}>
            <Settings className="h-4 w-4" />
            <span>Usage & Workflows</span>
          </NavLink>
          <Link
            to="/"
            onClick={() => setSidebarOpen(false)}
            className="flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium text-slate-600 transition hover:bg-purple-50 hover:text-purple-700"
          >
            <Home className="h-4 w-4" />
            <span>Home</span>
          </Link>
        </nav>
      </div>

      <div className="rounded-xl border border-app-border bg-subtle p-4">
        <div className="flex items-center gap-2.5">
          <PotatoMascot className="h-10 w-10 shrink-0" mood="happy" />
          <div>
            <p className="text-xs font-semibold text-slate-800">PPTato Workspace</p>
            <p className="text-[11px] text-indigo">Ideas in. Magic out.</p>
          </div>
        </div>
        <p className="mt-2.5 text-[11px] leading-relaxed text-slate-500">
          Organize presentations, sources and deliverables in one workspace.
        </p>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-app-bg text-main-text">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-app-border bg-white lg:block">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile Sidebar Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/35 backdrop-blur-xs"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="relative z-10 h-full w-72 border-r border-app-border bg-white shadow-sm">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 border-b border-app-border bg-white/94 backdrop-blur-md">
          <div className="flex items-center justify-between gap-4 px-4 py-3.5 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen(true)}
                aria-label="Open navigation menu"
                className="rounded-lg border border-purple-100 bg-white p-2 text-slate-600 hover:bg-purple-50 lg:hidden"
              >
                <Menu className="h-5 w-5" />
              </button>
              <h1 className="text-lg font-bold tracking-tight text-slate-900 sm:text-xl">{title}</h1>
            </div>

            <div className="flex items-center gap-3">
              <div className="hidden text-right sm:block">
                <p className="text-sm font-semibold text-slate-800">{user?.name}</p>
                <p className="text-xs text-slate-500">{user?.email}</p>
              </div>
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-purple-100 text-xs font-bold text-purple-700">
                {user?.name?.charAt(0).toUpperCase() || 'P'}
              </div>
              <button
                type="button"
                onClick={() => void handleLogout()}
                disabled={isLoggingOut}
                className="inline-flex items-center gap-1.5 rounded-xl border border-purple-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 transition hover:border-purple-300 hover:bg-purple-50 disabled:opacity-60 sm:text-sm"
              >
                <LogOut className="h-4 w-4 text-purple-600" />
                <span className="hidden sm:inline">{isLoggingOut ? 'Signing out...' : 'Log out'}</span>
              </button>
            </div>
          </div>
        </header>

        <main className="pptato-page-enter mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  )
}
