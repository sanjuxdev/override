import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { Lock, LogIn } from 'lucide-react'
import { isSupabasePlaceholder, signInWithPassword } from '@/lib/supabase'
import { useUiStore } from '@/store/uiStore'
import { ParcelCrate3D, WarehouseHub3D } from '@/3d'

export function SignInPage() {
  const navigate = useNavigate()
  const setDemoSession = useUiStore((s) => s.setDemoSession)

  const [email, setEmail] = useState('override.ops@gmail.com')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!email.trim() || !password) return
    setLoading(true)
    try {
      setDemoSession(null)
      await signInWithPassword(email.trim(), password)
      toast.success('Signed in')
      navigate('/overview')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Sign-in failed')
    } finally {
      setLoading(false)
    }
  }

  const handleDevBypass = async () => {
    setLoading(true)
    try {
      setDemoSession(null)
      await signInWithPassword('override.ops@gmail.com', '123456')
      toast.success('Signed in as Operations Manager')
      navigate('/overview')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Demo sign-in failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center px-4 py-10">
      <div className="glass-elevated w-full max-w-[420px] rounded-2xl p-6 space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[var(--foreground)] font-mono text-xs font-semibold text-white">
                OV
              </div>
              <span className="text-lg font-semibold tracking-tight text-[var(--foreground)]">
                OVERRIDE
              </span>
            </div>
            <p className="mt-1 text-xs text-[var(--muted-foreground)]">
              Operations Control &amp; Human-Agent Collaboration
            </p>
          </div>
          <span className="rounded bg-[var(--warn-soft)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--warn-ink)]">
            Simulated data
          </span>
        </div>

        {/* 3D Logistics Vignette */}
        <div className="flex items-center justify-center gap-4 rounded-xl border border-[var(--border)] bg-white/60 py-2">
          <WarehouseHub3D className="h-20 w-24" />
          <ParcelCrate3D className="h-16 w-16" />
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block space-y-1.5">
            <span className="text-xs font-medium text-[var(--muted-strong)]">Email</span>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ops@override.local"
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 text-sm text-[var(--foreground)] focus:border-[var(--foreground)] focus:outline-none"
            />
          </label>

          <label className="block space-y-1.5">
            <span className="text-xs font-medium text-[var(--muted-strong)]">Password</span>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 text-sm text-[var(--foreground)] focus:border-[var(--foreground)] focus:outline-none"
            />
          </label>

          <button
            type="submit"
            disabled={loading}
            className="pressable flex h-10 w-full items-center justify-center gap-2 rounded-xl bg-[var(--foreground)] text-sm font-semibold text-white disabled:opacity-50"
          >
            <LogIn className="h-4 w-4" strokeWidth={1.75} />
            <span>{loading ? 'Signing in...' : 'Sign in'}</span>
          </button>
        </form>

        <div className="border-t border-[var(--border)] pt-4 space-y-2">
          <button
            type="button"
            onClick={handleDevBypass}
            className="pressable flex h-10 w-full items-center justify-center gap-2 rounded-xl border border-[var(--border)] bg-white/85 text-xs font-medium text-[var(--foreground)] hover:bg-white"
          >
            <Lock className="h-3.5 w-3.5 text-[var(--human-ink)]" strokeWidth={1.75} />
            <span>
              {isSupabasePlaceholder()
                ? 'Continue as Operations Manager (Dev Demo)'
                : 'Dev Demo Bypass'}
            </span>
          </button>
          <p className="text-center text-[11px] text-[var(--muted-foreground)]">
            Uses Supabase Auth when configured; Dev Demo attaches local operator session.
          </p>
        </div>
      </div>
    </div>
  )
}
