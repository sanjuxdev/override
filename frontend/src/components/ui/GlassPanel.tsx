import type { HTMLAttributes, ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface GlassPanelProps extends HTMLAttributes<HTMLDivElement> {
  variant?: 'default' | 'elevated' | 'map-overlay' | 'sidebar'
  children: ReactNode
}

export function GlassPanel({
  variant = 'default',
  className,
  children,
  ...props
}: GlassPanelProps) {
  const variantClass =
    variant === 'elevated'
      ? 'glass-elevated'
      : variant === 'map-overlay'
        ? 'glass-map-overlay'
        : variant === 'sidebar'
          ? 'glass-sidebar'
          : 'glass-panel'

  return (
    <div className={cn(variantClass, 'rounded-2xl', className)} {...props}>
      {children}
    </div>
  )
}
