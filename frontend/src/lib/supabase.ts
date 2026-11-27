import { createClient, type Session } from '@supabase/supabase-js'
import { useUiStore } from '@/store/uiStore'

const supabaseUrl =
  import.meta.env.VITE_SUPABASE_URL || 'https://ppoytoilfnnzsrjlswuw.supabase.co'
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || 'placeholder'

// Auth-only client: NEVER query Supabase tables directly from the frontend.
export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    persistSession: true,
    autoRefreshToken: true,
    detectSessionInUrl: false,
  },
})

export function isSupabasePlaceholder(): boolean {
  return !supabaseAnonKey || supabaseAnonKey === 'placeholder'
}

export async function signInWithPassword(email: string, password: string) {
  const { data, error } = await supabase.auth.signInWithPassword({
    email,
    password,
  })
  if (error) {
    throw error
  }
  return data
}

export async function getSession(): Promise<Session | null> {
  const { data } = await supabase.auth.getSession()
  return data.session
}

export async function getAccessToken(): Promise<string | null> {
  const demo = useUiStore.getState().demoSession
  if (demo?.accessToken) {
    return demo.accessToken
  }
  
  // Auto-enable dev demo mode if Supabase is placeholder and no session exists
  if (isSupabasePlaceholder()) {
    const session = await getSession()
    if (!session) {
      // Automatically set demo session for development
      useUiStore.getState().setDemoSession({
        accessToken: 'dev-demo-token',
        user: {
          id: 'dev-ops-1',
          email: 'ops@override.local',
          role: 'operations_manager',
          display_name: 'Operations Manager',
        },
      })
      return 'dev-demo-token'
    }
    return session.access_token
  }
  
  const session = await getSession()
  return session?.access_token ?? null
}

export async function signOut(): Promise<void> {
  useUiStore.getState().setDemoSession(null)
  await supabase.auth.signOut().catch(() => undefined)
}
