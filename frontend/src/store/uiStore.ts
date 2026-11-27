import { create } from 'zustand'
import type { UserProfile } from '@/types/api'

interface MapFlyToTarget {
  lng: number
  lat: number
  zoom?: number
  ts: number
}

interface UiState {
  sidebarCollapsed: boolean
  mobileSidebarOpen: boolean
  settingsDrawerOpen: boolean
  commandPaletteOpen: boolean
  reducedMotion: boolean
  reducedTransparency: boolean
  highlightedParcelId: string | null
  selectedParcelId: string | null
  mapFlyToTarget: MapFlyToTarget | null
  demoSession: {
    accessToken: string
    user: UserProfile
  } | null

  setSidebarCollapsed: (v: boolean) => void
  toggleSidebarCollapsed: () => void
  setMobileSidebarOpen: (v: boolean) => void
  setSettingsDrawerOpen: (v: boolean) => void
  setCommandPaletteOpen: (v: boolean) => void
  setReducedMotion: (v: boolean) => void
  setReducedTransparency: (v: boolean) => void
  highlightParcel: (id: string | null, flyTo?: { lng: number; lat: number; zoom?: number }) => void
  setSelectedParcelId: (id: string | null) => void
  setDemoSession: (session: { accessToken: string; user: UserProfile } | null) => void
}

export const useUiStore = create<UiState>((set) => ({
  sidebarCollapsed: false,
  mobileSidebarOpen: false,
  settingsDrawerOpen: false,
  commandPaletteOpen: false,
  reducedMotion:
    typeof window !== 'undefined' &&
    window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
  reducedTransparency:
    typeof window !== 'undefined' &&
    window.matchMedia?.('(prefers-reduced-transparency: reduce)').matches,
  highlightedParcelId: null,
  selectedParcelId: null,
  mapFlyToTarget: null,
  demoSession: null,

  setSidebarCollapsed: (sidebarCollapsed) => set({ sidebarCollapsed }),
  toggleSidebarCollapsed: () =>
    set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
  setMobileSidebarOpen: (mobileSidebarOpen) => set({ mobileSidebarOpen }),
  setSettingsDrawerOpen: (settingsDrawerOpen) => set({ settingsDrawerOpen }),
  setCommandPaletteOpen: (commandPaletteOpen) => set({ commandPaletteOpen }),
  setReducedMotion: (reducedMotion) => {
    if (typeof document !== 'undefined') {
      document.documentElement.dataset.reducedMotion = reducedMotion ? 'true' : 'false'
    }
    set({ reducedMotion })
  },
  setReducedTransparency: (reducedTransparency) => {
    if (typeof document !== 'undefined') {
      document.documentElement.dataset.reducedTransparency = reducedTransparency ? 'true' : 'false'
    }
    set({ reducedTransparency })
  },
  highlightParcel: (id, flyTo) =>
    set({
      highlightedParcelId: id,
      selectedParcelId: id,
      mapFlyToTarget: flyTo ? { ...flyTo, ts: Date.now() } : null,
    }),
  setSelectedParcelId: (selectedParcelId) => set({ selectedParcelId }),
  setDemoSession: (demoSession) => set({ demoSession }),
}))
