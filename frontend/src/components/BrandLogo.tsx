import { Link } from 'react-router-dom'
import { PotatoMascot } from './PotatoMascot'

interface BrandLogoProps {
  size?: 'sm' | 'md'
  showTagline?: boolean
}

export function BrandLogo({ size = 'md', showTagline = false }: BrandLogoProps) {
  const mascotSize = size === 'sm' ? 'h-8 w-8' : 'h-10 w-10'
  const textSize = size === 'sm' ? 'text-lg' : 'text-xl'

  return (
    <Link to="/" className="inline-flex items-center gap-2.5 group focus:outline-none">
      <PotatoMascot className={`${mascotSize} transition-transform group-hover:scale-105`} />
      <div className="flex flex-col">
        <span className={`${textSize} font-bold tracking-tight text-slate-900`}>
          PP<span className="text-purple-600">Tato</span>
        </span>
        {showTagline && (
          <span className="text-[11px] font-medium text-purple-600/80">
            Ideas in. Magic out.
          </span>
        )}
      </div>
    </Link>
  )
}
