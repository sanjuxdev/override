import type { ReactNode } from 'react'
import { Drawer } from 'vaul'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'

interface VaulDrawerProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description?: string
  direction?: 'right' | 'bottom' | 'left'
  children: ReactNode
  className?: string
}

export function VaulDrawer({
  open,
  onOpenChange,
  title,
  description,
  direction = 'right',
  children,
  className,
}: VaulDrawerProps) {
  const isHorizontal = direction === 'right' || direction === 'left'

  return (
    <Drawer.Root open={open} onOpenChange={onOpenChange} direction={direction}>
      <Drawer.Portal>
        <Drawer.Overlay className="fixed inset-0 z-50 bg-[#111318]/25 backdrop-blur-[2px]" />
        <Drawer.Content
          className={cn(
            'glass-elevated fixed z-50 flex flex-col outline-none',
            isHorizontal
              ? cn(
                  'top-3 bottom-3 w-full max-w-[460px] rounded-xl',
                  direction === 'right' ? 'right-3' : 'left-3',
                )
              : 'inset-x-0 bottom-0 max-h-[88vh] rounded-t-2xl',
            className,
          )}
        >
          <div className="flex items-start justify-between gap-4 border-b border-[var(--border)] px-5 py-4">
            <div className="min-w-0">
              <Drawer.Title className="text-base font-semibold text-[var(--foreground)]">
                {title}
              </Drawer.Title>
              {description && (
                <Drawer.Description className="mt-0.5 text-xs text-[var(--muted-foreground)]">
                  {description}
                </Drawer.Description>
              )}
            </div>
            <button
              type="button"
              onClick={() => onOpenChange(false)}
              aria-label="Close drawer"
              className="pressable inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--border)] bg-white/80 text-[var(--muted-strong)] hover:text-[var(--foreground)]"
            >
              <X className="h-4 w-4" strokeWidth={1.75} />
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-5">{children}</div>
        </Drawer.Content>
      </Drawer.Portal>
    </Drawer.Root>
  )
}
