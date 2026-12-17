interface PotatoMascotProps {
  className?: string
  mood?: 'happy' | 'presenting'
}

export function PotatoMascot({ className = 'h-10 w-10', mood = 'presenting' }: PotatoMascotProps) {
  return (
    <svg
      viewBox="0 0 96 96"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      role="img"
      aria-label="PPTato mascot"
    >
      {/* Subtle lavender halo */}
      <circle cx="48" cy="52" r="38" fill="#EDEBFA" />

      {/* Sprout / magic leaves */}
      <path
        d="M47.5 18.5C50.5 11.5 57 9.2 61.5 11.6C59.2 16.3 55 19.2 49.2 19.6"
        fill="#7C3AED"
      />
      <path
        d="M46.8 19.2C43.8 13.5 38.2 12 34.8 14.2C36.6 18 40.4 20.4 45.6 20.6"
        fill="#A78BFA"
      />

      {/* Potato body */}
      <path
        d="M48 20C65.2 20 77 32.8 77 51.2C77 69.8 64.6 80 48 80C31.4 80 19 69.8 19 51.2C19 32.8 30.8 20 48 20Z"
        fill="#ECC289"
        stroke="#6D28D9"
        strokeWidth="2.75"
      />

      {/* Soft potato highlight & dimples */}
      <path
        d="M32 30.5C35.8 26.8 41.2 25 46.5 25"
        stroke="#F6D8AD"
        strokeWidth="3"
        strokeLinecap="round"
      />
      <circle cx="31" cy="38" r="2.2" fill="#D59E5B" opacity="0.7" />
      <circle cx="64.5" cy="40" r="1.8" fill="#D59E5B" opacity="0.7" />
      <circle cx="34.5" cy="65.5" r="2" fill="#D59E5B" opacity="0.6" />

      {/* Cute face */}
      <circle cx="38.5" cy="47.5" r="3.4" fill="#2E1065" />
      <circle cx="57.5" cy="47.5" r="3.4" fill="#2E1065" />
      <circle cx="39.7" cy="46.2" r="1.2" fill="#FFFFFF" />
      <circle cx="58.7" cy="46.2" r="1.2" fill="#FFFFFF" />

      {/* Lavender blush */}
      <ellipse cx="32.5" cy="53.5" rx="4.2" ry="2.3" fill="#DDD6FE" />
      <ellipse cx="63.5" cy="53.5" rx="4.2" ry="2.3" fill="#DDD6FE" />

      {/* Friendly smile */}
      <path
        d="M42.5 55.2C45.2 58.6 50.8 58.6 53.5 55.2"
        stroke="#2E1065"
        strokeWidth="2.6"
        strokeLinecap="round"
      />

      {/* Tiny purple sparkle */}
      <path
        d="M78 16L79.8 20.2L84 22L79.8 23.8L78 28L76.2 23.8L72 22L76.2 20.2L78 16Z"
        fill="#7C3AED"
      />

      {/* Mini slide deck card held by mascot */}
      {mood === 'presenting' && (
        <g>
          <rect
            x="55"
            y="57"
            width="28"
            height="21"
            rx="4.5"
            fill="#FFFFFF"
            stroke="#7C3AED"
            strokeWidth="2.25"
          />
          <rect x="60" y="62.5" width="12" height="2.6" rx="1.3" fill="#7C3AED" />
          <rect x="60" y="67.5" width="18" height="2" rx="1" fill="#DDD6FE" />
          <rect x="60" y="71.5" width="14" height="2" rx="1" fill="#EDE9FE" />
        </g>
      )}
    </svg>
  )
}
