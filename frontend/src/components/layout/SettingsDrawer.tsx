import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { LogOut, RotateCcw, Shield, SlidersHorizontal } from 'lucide-react'
import { api } from '@/api/client'
import { signOut } from '@/lib/supabase'
import { useUiStore } from '@/store/uiStore'
import { VaulDrawer } from '@/components/ui/VaulDrawer'

export function SettingsDrawer() {
  const open = useUiStore((s) => s.settingsDrawerOpen)
  const setOpen = useUiStore((s) => s.setSettingsDrawerOpen)
  const reducedMotion = useUiStore((s) => s.reducedMotion)
  const setReducedMotion = useUiStore((s) => s.setReducedMotion)
  const reducedTransparency = useUiStore((s) => s.reducedTransparency)
  const setReducedTransparency = useUiStore((s) => s.setReducedTransparency)
  const demoSession = useUiStore((s) => s.demoSession)

  const [scenario, setScenario] = useState<'S1' | 'S2'>('S1')
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const settingsQuery = useQuery({
    queryKey: ['settings'],
    queryFn: () => api.settings(),
    enabled: open,
    retry: false,
  })

  const meQuery = useQuery({
    queryKey: ['me'],
    queryFn: () => api.me(),
    enabled: open,
    retry: false,
  })

  const resetMutation = useMutation({
    mutationFn: (sc: 'S1' | 'S2') => api.resetDemo(sc),
    onSuccess: (res) => {
      toast.success(`Demo reset to scenario ${res.scenario}`)
      void queryClient.invalidateQueries()
      setOpen(false)
      navigate('/overview')
    },
    onError: (err: Error) => {
      toast.error(err.message || 'Could not reset demo scenario')
    },
  })

  const handleSignOut = async () => {
    await signOut()
    setOpen(false)
    queryClient.clear()
    navigate('/auth/signin')
  }

  const user = meQuery.data ?? demoSession?.user
  const settings = settingsQuery.data

  return (
    <VaulDrawer
      open={open}
      onOpenChange={setOpen}
      title="Settings & Runtime"
      description="Accessibility preferences, simulated data disclosure, and demo controls."
    >
      <div className="space-y-6">
        {/* Runtime Info */}
        <section className="space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
            <SlidersHorizontal className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Runtime Environment</span>
          </div>
          <div className="rounded-xl border border-[var(--border)] bg-white/70 p-3.5 text-sm space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[var(--muted-strong)]">Operational records</span>
              <span className="rounded bg-[var(--warn-soft)] px-2 py-0.5 font-mono text-xs font-medium text-[var(--warn-ink)]">
                Simulated data
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[var(--muted-strong)]">Agent mode</span>
              <span className="font-mono text-xs font-medium text-[var(--foreground)]">
                {settings?.agent_mode ?? 'llm'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-[var(--muted-strong)]">Stale inventory threshold</span>
              <span className="font-mono tabular-nums text-xs font-medium text-[var(--foreground)]">
                {settings?.stale_inventory_hours ?? 24}h
              </span>
            </div>
          </div>
        </section>

        {/* Accessibility */}
        <section className="space-y-2.5">
          <div className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
            Accessibility
          </div>
          <div className="rounded-xl border border-[var(--border)] bg-white/70 divide-y divide-[var(--border)]">
            <label className="flex cursor-pointer items-center justify-between p-3.5">
              <div>
                <div className="text-sm font-medium text-[var(--foreground)]">
                  Reduced Motion
                </div>
                <div className="text-xs text-[var(--muted-foreground)]">
                  Disables springs, pulses, and 3D hover tilt
                </div>
              </div>
              <input
                type="checkbox"
                checked={reducedMotion}
                onChange={(e) => setReducedMotion(e.target.checked)}
                className="h-4 w-4 accent-[var(--foreground)]"
              />
            </label>
            <label className="flex cursor-pointer items-center justify-between p-3.5">
              <div>
                <div className="text-sm font-medium text-[var(--foreground)]">
                  Reduced Transparency
                </div>
                <div className="text-xs text-[var(--muted-foreground)]">
                  Replaces frosted glass with solid surfaces
                </div>
              </div>
              <input
                type="checkbox"
                checked={reducedTransparency}
                onChange={(e) => setReducedTransparency(e.target.checked)}
                className="h-4 w-4 accent-[var(--foreground)]"
              />
            </label>
          </div>
        </section>

        {/* Demo Reset */}
        <section className="space-y-2.5">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
            <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Demo Scenario Reset</span>
          </div>
          <div className="rounded-xl border border-[var(--border)] bg-white/70 p-3.5 space-y-3">
            <p className="text-xs leading-relaxed text-[var(--muted-foreground)]">
              Cancels active runs, clears tasks, and restores seeded inventory, shipments, orders,
              and 4-mode simulated parcels.
            </p>
            <div className="flex items-center gap-2">
              <select
                value={scenario}
                onChange={(e) => setScenario(e.target.value as 'S1' | 'S2')}
                aria-label="Seed scenario"
                className="h-9 rounded-lg border border-[var(--border)] bg-white px-2.5 font-mono text-xs text-[var(--foreground)]"
              >
                <option value="S1">S1 — Primary (SHP-1001 delay)</option>
                <option value="S2">S2 — Multi-lane stress</option>
              </select>
              <button
                type="button"
                disabled={resetMutation.isPending || user?.role === 'viewer'}
                onClick={() => resetMutation.mutate(scenario)}
                className="pressable inline-flex h-9 items-center gap-1.5 rounded-lg bg-[var(--foreground)] px-3 text-xs font-medium text-white disabled:opacity-50"
              >
                <RotateCcw className="h-3.5 w-3.5" strokeWidth={1.75} />
                <span>{resetMutation.isPending ? 'Resetting...' : 'Reset Demo'}</span>
              </button>
            </div>
          </div>
        </section>

        {/* Account */}
        <section className="space-y-2.5 border-t border-[var(--border)] pt-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 text-xs text-[var(--muted-strong)]">
              <Shield className="h-3.5 w-3.5" strokeWidth={1.75} />
              <span>{user?.email ?? 'Operator session'}</span>
              <span className="rounded bg-black/5 px-1.5 py-0.5 font-mono text-[11px]">
                {user?.role ?? 'operations_manager'}
              </span>
            </div>
            <button
              type="button"
              onClick={() => void handleSignOut()}
              className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg border border-[var(--border)] bg-white px-3 text-xs font-medium text-[var(--danger)]"
            >
              <LogOut className="h-3.5 w-3.5" strokeWidth={1.75} />
              <span>Sign out</span>
            </button>
          </div>
        </section>
      </div>
    </VaulDrawer>
  )
}
