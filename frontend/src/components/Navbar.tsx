import { Menu, X } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { BrandLogo } from './BrandLogo'

export function Navbar() {
  const { isAuthenticated, user, logout } = useAuth()
  const [isMenuOpen, setIsMenuOpen] = useState(false)

  function closeMenu() {
    setIsMenuOpen(false)
  }

  return (
    <header className="sticky top-0 z-40 border-b border-app-border bg-white/95 backdrop-blur-md">
      <div className="relative mx-auto flex max-w-6xl items-center justify-between px-4 py-3 sm:px-6 lg:px-8">
        <BrandLogo showTagline />

        <nav className="hidden items-center gap-8 text-sm font-medium text-slate-600 md:flex">
          <a href="/#features" className="transition hover:text-purple-700">
            Features
          </a>
          <a href="/#preview" className="transition hover:text-purple-700">
            Preview
          </a>
          <Link to="/status" className="transition hover:text-purple-700">
            System Status
          </Link>
        </nav>

        <div className="hidden items-center gap-2.5 sm:gap-3 md:flex">
          {isAuthenticated ? (
            <>
              <Link
                to="/dashboard"
                className="rounded-lg px-3.5 py-2 text-sm font-medium text-purple-700 transition hover:bg-purple-50"
              >
                {user?.name ? `${user.name.split(' ')[0]}'s Dashboard` : 'Dashboard'}
              </Link>
              <button
                type="button"
                onClick={() => void logout()}
                className="rounded-lg border border-purple-200 bg-white px-4 py-2 text-sm font-semibold text-slate-700 transition hover:border-purple-300 hover:bg-purple-50"
              >
                Log out
              </button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="rounded-lg px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:bg-purple-50 hover:text-purple-700"
              >
                Login
              </Link>
              <Link
                to="/signup"
                className="pptato-primary-button px-4 py-2 text-sm"
              >
                Get Started
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-app-border bg-white text-main-text transition hover:bg-cloud md:hidden"
          aria-label={isMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={isMenuOpen}
          aria-controls="mobile-navigation"
          onClick={() => setIsMenuOpen((open) => !open)}
        >
          {isMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>

        {isMenuOpen && (
          <nav
            id="mobile-navigation"
            className="absolute inset-x-4 top-full z-50 mt-2 grid gap-1 rounded-xl border border-app-border bg-white p-3 shadow-sm md:hidden"
            aria-label="Mobile navigation"
          >
            <a
              href="/#features"
              onClick={closeMenu}
              className="rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-cloud hover:text-purple-700"
            >
              Features
            </a>
            <a
              href="/#preview"
              onClick={closeMenu}
              className="rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-cloud hover:text-purple-700"
            >
              Preview
            </a>
            <Link
              to="/status"
              onClick={closeMenu}
              className="rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-cloud hover:text-purple-700"
            >
              System Status
            </Link>
            <div className="my-1 border-t border-app-border" />
            {isAuthenticated ? (
              <>
                <Link
                  to="/dashboard"
                  onClick={closeMenu}
                  className="rounded-lg px-3 py-2.5 text-sm font-semibold text-purple-700 transition hover:bg-cloud"
                >
                  {user?.name ? `${user.name.split(' ')[0]}'s Dashboard` : 'Dashboard'}
                </Link>
                <button
                  type="button"
                  onClick={() => {
                    closeMenu()
                    void logout()
                  }}
                  className="rounded-lg px-3 py-2.5 text-left text-sm font-semibold text-slate-700 transition hover:bg-cloud"
                >
                  Log out
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  onClick={closeMenu}
                  className="rounded-lg px-3 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-cloud"
                >
                  Login
                </Link>
                <Link
                  to="/signup"
                  onClick={closeMenu}
                  className="pptato-primary-button mx-1 justify-center px-4 py-2.5 text-sm"
                >
                  Get Started
                </Link>
              </>
            )}
          </nav>
        )}
      </div>
    </header>
  )
}
