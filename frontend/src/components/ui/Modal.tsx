import { useEffect, useRef, type ReactNode } from 'react'
import { AnimatePresence, motion } from 'motion/react'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'

interface ModalProps {
  open: boolean
  onClose: () => void
  title: string
  description?: string
  disableBackdropDismiss?: boolean
  maxWidthClass?: string
  children: ReactNode
}

export function Modal({
  open,
  onClose,
  title,
  description,
  disableBackdropDismiss = false,
  maxWidthClass = 'max-w-2xl',
  children,
}: ModalProps) {
  const reducedMotion = useUiStore((s) => s.reducedMotion)
  const previousFocusRef = useRef<HTMLElement | null>(null)

  useEffect(() => {
    if (open) {
      previousFocusRef.current = document.activeElement as HTMLElement | null
    } else if (previousFocusRef.current) {
      previousFocusRef.current.focus?.()
      previousFocusRef.current = null
    }
  }, [open])

  useEffect(() => {
    if (!open || disableBackdropDismiss) return
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [open, disableBackdropDismiss, onClose])

  return (
    <AnimatePresence>
      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-title"
        >
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: reducedMotion ? 0.1 : 0.2 }}
            className="fixed inset-0 bg-[#111318]/30 backdrop-blur-[2px]"
            onClick={() => {
              if (!disableBackdropDismiss) onClose()
            }}
          />
          <motion.div
            initial={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.95, y: 8 }}
            animate={reducedMotion ? { opacity: 1 } : { opacity: 1, scale: 1, y: 0 }}
            exit={reducedMotion ? { opacity: 0 } : { opacity: 0, scale: 0.95, y: 8 }}
            transition={
              reducedMotion
                ? { duration: 0.12 }
                : { type: 'spring', bounce: 0, duration: 0.35 }
            }
            className={cn(
              'glass-elevated relative z-10 w-full rounded-2xl p-6 max-h-[90vh] overflow-y-auto',
              maxWidthClass,
            )}
          >
            <div className="mb-4 flex items-start justify-between gap-4">
              <div>
                <h2
                  id="modal-title"
                  className="text-[20px] font-semibold leading-tight tracking-[-0.015em] text-[var(--foreground)]"
                >
                  {title}
                </h2>
                {description && (
                  <p className="mt-1 text-sm text-[var(--muted-foreground)]">{description}</p>
                )}
              </div>
              {!disableBackdropDismiss && (
                <button
                  type="button"
                  onClick={onClose}
                  aria-label="Close dialog"
                  className="pressable inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[var(--border)] bg-white/80 text-[var(--muted-strong)] hover:text-[var(--foreground)]"
                >
                  <X className="h-4 w-4" strokeWidth={1.75} />
                </button>
              )}
            </div>
            {children}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  )
}
