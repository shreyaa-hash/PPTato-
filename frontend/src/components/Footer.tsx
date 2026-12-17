import { Link } from 'react-router-dom'
import { BrandLogo } from './BrandLogo'

export function Footer() {
  return (
    <footer className="border-t border-app-border bg-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-center md:justify-between lg:px-8">
        <div>
          <BrandLogo size="sm" showTagline />
          <p className="mt-2 text-xs text-slate-500">
            Prompts, documents and ideas — shaped into slides worth sharing.
          </p>
        </div>

        <nav className="flex flex-wrap items-center gap-6 text-sm text-slate-600">
          <a href="#features" className="transition hover:text-purple-700">
            Features
          </a>
          <a href="#preview" className="transition hover:text-purple-700">
            Preview
          </a>
          <a href="#deliverables" className="transition hover:text-purple-700">
            Deliverables
          </a>
          <Link to="/login" className="transition hover:text-purple-700">
            Login
          </Link>
          <Link to="/signup" className="transition hover:text-purple-700">
            Get Started
          </Link>
          <Link to="/status" className="transition hover:text-purple-700">
            System Status
          </Link>
        </nav>

        <p className="text-xs text-slate-400">
          &copy; {new Date().getFullYear()} PPTato. All rights reserved.
        </p>
      </div>
    </footer>
  )
}
