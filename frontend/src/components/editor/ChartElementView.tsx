import type { ChartElement } from '../../types/presentation'

interface ChartElementViewProps {
  element: ChartElement
  textColor: string
}

const PIE_PALETTE = ['#7C3AED', '#A78BFA', '#2563EB', '#10B981', '#F59E0B', '#EC4899']

export function ChartElementView({ element, textColor }: ChartElementViewProps) {
  const data = element.data.length > 0 ? element.data : [{ label: 'Item', value: 10 }]
  const maxVal = Math.max(...data.map((d) => Math.abs(d.value)), 1)

  return (
    <div className="flex h-full w-full flex-col rounded-xl border border-slate-200/80 bg-white/95 p-3 shadow-xs">
      <p className="truncate text-xs font-bold" style={{ color: '#0F172A' }}>
        {element.title || 'Chart'}
      </p>

      <div className="mt-2 min-h-0 flex-1">
        {element.chart_type === 'bar' && (
          <svg viewBox="0 0 260 120" className="h-full w-full" preserveAspectRatio="none">
            {data.map((point, idx) => {
              const slotWidth = 240 / data.length
              const barWidth = Math.max(12, slotWidth * 0.56)
              const x = 10 + idx * slotWidth + (slotWidth - barWidth) / 2
              const barHeight = Math.max(4, (Math.max(0, point.value) / maxVal) * 82)
              const y = 94 - barHeight
              return (
                <g key={`${point.label}-${idx}`}>
                  <rect
                    x={x}
                    y={y}
                    width={barWidth}
                    height={barHeight}
                    rx="4"
                    fill={element.color || '#7C3AED'}
                  />
                  <text
                    x={x + barWidth / 2}
                    y={y - 3}
                    textAnchor="middle"
                    fontSize="8"
                    fill="#334155"
                  >
                    {point.value}
                  </text>
                  <text
                    x={x + barWidth / 2}
                    y={110}
                    textAnchor="middle"
                    fontSize="8.5"
                    fill="#475569"
                  >
                    {point.label.slice(0, 8)}
                  </text>
                </g>
              )
            })}
          </svg>
        )}

        {element.chart_type === 'line' && (
          <svg viewBox="0 0 260 120" className="h-full w-full">
            <line x1="16" y1="94" x2="246" y2="94" stroke="#E2E8F0" strokeWidth="1.5" />
            {(() => {
              const pts = data.map((point, idx) => {
                const x =
                  data.length === 1 ? 130 : 24 + (idx * 212) / Math.max(1, data.length - 1)
                const y = 92 - (Math.max(0, point.value) / maxVal) * 74
                return { x, y, point }
              })
              const polyline = pts.map((p) => `${p.x},${p.y}`).join(' ')
              return (
                <>
                  <polyline
                    fill="none"
                    stroke={element.color || '#7C3AED'}
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    points={polyline}
                  />
                  {pts.map((p, idx) => (
                    <g key={`${p.point.label}-${idx}`}>
                      <circle cx={p.x} cy={p.y} r="4" fill={element.color || '#7C3AED'} />
                      <text x={p.x} y={110} textAnchor="middle" fontSize="8.5" fill="#475569">
                        {p.point.label.slice(0, 7)}
                      </text>
                    </g>
                  ))}
                </>
              )
            })()}
          </svg>
        )}

        {element.chart_type === 'pie' && (
          <div className="flex h-full items-center gap-3">
            <svg viewBox="0 0 100 100" className="h-full max-h-28 w-28 shrink-0">
              {(() => {
                const total = data.reduce((acc, d) => acc + Math.max(0, d.value), 0) || 1
                let cumulative = 0
                return data.map((point, idx) => {
                  const val = Math.max(0, point.value)
                  const startAngle = (cumulative / total) * Math.PI * 2 - Math.PI / 2
                  cumulative += val
                  const endAngle = (cumulative / total) * Math.PI * 2 - Math.PI / 2
                  const largeArc = endAngle - startAngle > Math.PI ? 1 : 0
                  const x1 = 50 + 42 * Math.cos(startAngle)
                  const y1 = 50 + 42 * Math.sin(startAngle)
                  const x2 = 50 + 42 * Math.cos(endAngle)
                  const y2 = 50 + 42 * Math.sin(endAngle)
                  const fill = idx === 0 && element.color ? element.color : PIE_PALETTE[idx % PIE_PALETTE.length]
                  if (data.length === 1 || val === total) {
                    return <circle key={idx} cx="50" cy="50" r="42" fill={fill} />
                  }
                  const d = `M 50 50 L ${x1} ${y1} A 42 42 0 ${largeArc} 1 ${x2} ${y2} Z`
                  return <path key={idx} d={d} fill={fill} />
                })
              })()}
            </svg>
            <ul className="min-w-0 flex-1 space-y-1 text-[10px]">
              {data.slice(0, 5).map((point, idx) => {
                const fill =
                  idx === 0 && element.color ? element.color : PIE_PALETTE[idx % PIE_PALETTE.length]
                return (
                  <li key={`${point.label}-${idx}`} className="flex items-center gap-1.5">
                    <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: fill }} />
                    <span className="truncate font-medium" style={{ color: textColor ? '#334155' : '#334155' }}>
                      {point.label} ({point.value})
                    </span>
                  </li>
                )
              })}
            </ul>
          </div>
        )}
      </div>
    </div>
  )
}
