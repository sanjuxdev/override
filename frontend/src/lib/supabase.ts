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
  const session = await getSession()
  if (session?.access_token) {
    return session.access_token
  }
  const demo = useUiStore.getState().demoSession
  if (demo?.accessToken && demo.accessToken !== 'dev-demo-token') {
    return demo.accessToken
  }
  return null
}

export async function signOut(): Promise<void> {
  useUiStore.getState().setDemoSession(null)
  await supabase.auth.signOut().catch(() => undefined)
}
