import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Command } from 'cmdk'
import {
  Activity,
  Boxes,
  CheckSquare,
  LayoutDashboard,
  MapPin,
  Package,
  Search,
  Split,
  Truck,
} from 'lucide-react'
import { api } from '@/api/client'
import { useUiStore } from '@/store/uiStore'
import { TransportModeIcon } from '@/components/ui/TransportModeBadge'

export function CommandPalette() {
  const open = useUiStore((s) => s.commandPaletteOpen)
  const setOpen = useUiStore((s) => s.setCommandPaletteOpen)
  const highlightParcel = useUiStore((s) => s.highlightParcel)
  const navigate = useNavigate()

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen(!open)
      }
    }
    window.addEventListener('keydown', down)
    return () => window.removeEventListener('keydown', down)
  }, [open, setOpen])

  const parcelsQuery = useQuery({
    queryKey: ['parcels', 'all'],
    queryFn: () => api.listParcels(),
    enabled: open,
    staleTime: 15_000,
  })

  if (!open) return null

  const parcels = parcelsQuery.data?.parcels ?? []

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-[#111318]/25 pt-[12vh] px-4 backdrop-blur-[2px]"
      onClick={() => setOpen(false)}
    >
      <div
        className="glass-elevated w-full max-w-xl overflow-hidden rounded-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <Command label="Parcel and navigation lookup" className="w-full">
          <div className="flex items-center gap-2.5 border-b border-[var(--border)] px-4 py-3">
            <Search className="h-4 w-4 text-[var(--muted-foreground)]" strokeWidth={1.75} />
            <Command.Input
              autoFocus
              placeholder="Search parcel ID (e.g. PCL-4001), location, or destination..."
              className="w-full bg-transparent text-sm text-[var(--foreground)] placeholder:text-[var(--muted-foreground)] focus:outline-none"
            />
            <kbd className="rounded border border-[var(--border)] bg-white/80 px-1.5 py-0.5 font-mono text-[11px] text-[var(--muted-foreground)]">
              ESC
            </kbd>
          </div>
          <Command.List className="max-h-[360px] overflow-y-auto p-2">
            <Command.Empty className="px-3 py-6 text-center text-sm text-[var(--muted-foreground)]">
              No parcel or destination matches your query.
            </Command.Empty>

            {parcels.length > 0 && (
              <Command.Group
                heading="Simulated Parcels"
                className="px-2 py-1 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]"
              >
                {parcels.map((p) => (
                  <Command.Item
                    key={p.id}
                    value={`${p.id} ${p.current_location_name} ${p.destination_name ?? ''} ${p.transport_mode}`}
                    onSelect={() => {
                      highlightParcel(p.id, {
                        lng: p.position_lng,
                        lat: p.position_lat,
                        zoom: 7.5,
                      })
                      setOpen(false)
                      navigate('/logistics/map')
                    }}
                    className="mt-1 flex cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-sm text-[var(--foreground)] aria-selected:bg-[var(--agent-soft)]"
                  >
                    <div className="flex min-w-0 items-center gap-2.5">
                      <TransportModeIcon mode={p.transport_mode} className="h-4 w-4 shrink-0" />
                      <span className="font-mono text-xs font-semibold">{p.id}</span>
                      <span className="truncate text-xs text-[var(--muted-foreground)]">
                        {p.current_location_name}
                      </span>
                    </div>
                    <span className="ml-2 shrink-0 font-mono text-[11px] text-[var(--muted-foreground)]">
                      {p.status}
                    </span>
                  </Command.Item>
                ))}
              </Command.Group>
            )}

            <Command.Group
              heading="Destinations"
              className="mt-2 px-2 py-1 text-[11px] font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]"
            >
              {[
                { label: 'Operations Overview', path: '/overview', Icon: LayoutDashboard },
                { label: 'Human-Agent Workspace', path: '/workspace', Icon: Split },
                { label: 'Logistics Control Map', path: '/logistics/map', Icon: MapPin },
                { label: 'Inventory & Warehouses', path: '/inventory', Icon: Boxes },
                { label: 'Shipments & Orders', path: '/shipments', Icon: Truck },
                { label: 'Approvals & Decisions', path: '/approvals', Icon: CheckSquare },
                { label: 'Activity & Audit Trail', path: '/activity', Icon: Activity },
              ].map((item) => (
                <Command.Item
                  key={item.path}
                  value={item.label}
                  onSelect={() => {
                    setOpen(false)
                    navigate(item.path)
                  }}
                  className="mt-1 flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm text-[var(--foreground)] aria-selected:bg-[var(--agent-soft)]"
                >
                  <item.Icon className="h-4 w-4 text-[var(--muted-strong)]" strokeWidth={1.75} />
                  <span>{item.label}</span>
                  <Package className="ml-auto h-3.5 w-3.5 opacity-0" />
                </Command.Item>
              ))}
            </Command.Group>
          </Command.List>
        </Command>
      </div>
    </div>
  )
}
