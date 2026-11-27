import { Plane, Ship, TrainFront, Truck } from 'lucide-react'
import { TRANSPORT_MODE_META, cn } from '@/lib/utils'
import type { TransportMode } from '@/types/api'

export function TransportModeIcon({
  mode,
  className = 'h-4 w-4',
}: {
  mode: TransportMode
  className?: string
}) {
  switch (mode) {
    case 'road':
      return <Truck className={className} strokeWidth={1.75} />
    case 'rail':
      return <TrainFront className={className} strokeWidth={1.75} />
    case 'air':
      return <Plane className={className} strokeWidth={1.75} />
    case 'sea':
      return <Ship className={className} strokeWidth={1.75} />
  }
}

export function TransportModeBadge({
  mode,
  short = false,
  className,
}: {
  mode: TransportMode
  short?: boolean
  className?: string
}) {
  const meta = TRANSPORT_MODE_META[mode]
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded px-2 py-0.5 text-xs font-medium whitespace-nowrap',
        className,
      )}
      style={{
        backgroundColor: meta.softBg,
        color: meta.ink,
      }}
    >
      <TransportModeIcon mode={mode} className="h-3.5 w-3.5 shrink-0" />
      <span>{short ? meta.shortLabel : meta.label}</span>
    </span>
  )
}
