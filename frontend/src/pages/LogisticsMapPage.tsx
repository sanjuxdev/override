import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Search, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/api/client'
import { useUiStore } from '@/store/uiStore'
import { formatRelativeTime } from '@/lib/utils'
import { Aircraft3D, ParcelCrate3D, Train3D, Truck3D, Vessel3D } from '@/3d'
import { LogisticsMapCanvas } from '@/components/map/LogisticsMapCanvas'
import { TransportModeBadge } from '@/components/ui/TransportModeBadge'
import { VaulDrawer } from '@/components/ui/VaulDrawer'
import { ErrorState, Skeleton } from '@/components/ui/States'
import type { CreateParcelInput, ParcelOut, ParcelStatus, TransportMode } from '@/types/api'

const CORRIDOR_PRESETS = [
  { label: 'Chitradurga (NH-48)', name: 'NH-48 near Chitradurga', lat: 14.2251, lng: 76.398 },
  { label: 'Nagpur Rail Terminal', name: 'Nagpur Rail Freight Terminal', lat: 21.1458, lng: 79.0882 },
  { label: 'Kempegowda Air Cargo (BLR)', name: 'BLR Air Cargo Terminal', lat: 13.1986, lng: 77.7066 },
  { label: 'Chennai Port Maritime (MAA)', name: 'Chennai Port Container Terminal', lat: 13.0827, lng: 80.2907 },
]

export function LogisticsMapPage() {
  const queryClient = useQueryClient()
  const highlightedParcelId = useUiStore((s) => s.highlightedParcelId)
  const highlightParcel = useUiStore((s) => s.highlightParcel)
  const setCommandPaletteOpen = useUiStore((s) => s.setCommandPaletteOpen)

  const [lookupInput, setLookupInput] = useState('')
  const [lookupError, setLookupError] = useState<string | null>(null)
  const [modeFilter, setModeFilter] = useState<string>('all')
  const [addDrawerOpen, setAddDrawerOpen] = useState(false)
  const [addParcelError, setAddParcelError] = useState<string | null>(null)

  // Add parcel form
  const [newId, setNewId] = useState('PCL-4099')
  const [newMode, setNewMode] = useState<TransportMode>('rail')
  const [newStatus, setNewStatus] = useState<ParcelStatus>('in_transit')
  const [newLocationName, setNewLocationName] = useState('Nagpur Rail Freight Terminal')
  const [newLat, setNewLat] = useState(21.1458)
  const [newLng, setNewLng] = useState(79.0882)
  const [newDesc, setNewDesc] = useState('Auxiliary Valve Kit')
  const [newEta, setNewEta] = useState('Day 2')

  const snapshotQuery = useQuery({
    queryKey: ['snapshot'],
    queryFn: () => api.getSnapshot(),
  })

  const parcelsQuery = useQuery({
    queryKey: ['parcels'],
    queryFn: () => api.listParcels(),
    retry: false,
  })

  const createParcelMutation = useMutation({
    mutationFn: (input: CreateParcelInput) => api.createParcel(input),
    onSuccess: ({ parcel, fallback }) => {
      queryClient.setQueryData<{ simulated: boolean; parcels: ParcelOut[] }>(
        ['parcels'],
        (old) => ({
          simulated: true,
          parcels: [...(old?.parcels ?? []), parcel],
        }),
      )
      highlightParcel(parcel.id, {
        lng: parcel.position_lng,
        lat: parcel.position_lat,
        zoom: 7.5,
      })
      setAddParcelError(null)
      setAddDrawerOpen(false)
      toast.success(
        fallback
          ? `Parcel ${parcel.id} added to local simulated map (backend route 404 fallback)`
          : `Parcel ${parcel.id} created & highlighted`,
      )
    },
    onError: (err) => {
      const msg = err instanceof Error ? err.message : 'Failed to create parcel'
      setAddParcelError(msg)
      toast.error(msg)
    },
  })

  const parcels = parcelsQuery.data?.parcels ?? []
  const filteredParcels =
    modeFilter === 'all'
      ? parcels
      : parcels.filter((p) => p.transport_mode === modeFilter)

  const selectedParcel = parcels.find((p) => p.id === highlightedParcelId) ?? null

  const handleLookupSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const q = lookupInput.trim().toUpperCase()
    if (!q) {
      setLookupError(null)
      highlightParcel(null)
      return
    }
    const found = parcels.find((p) => p.id.toUpperCase() === q)
    if (!found) {
      setLookupError(
        `No parcel matches ID '${q}'. Check the ID or clear the search filter.`,
      )
      return
    }
    setLookupError(null)
    highlightParcel(found.id, {
      lng: found.position_lng,
      lat: found.position_lat,
      zoom: 7.5,
    })
  }

  return (
    <div className="relative flex h-full flex-col overflow-hidden p-3 md:p-4 gap-3">
      {/* Top Floating Control Bar */}
      <div className="glass-map-overlay z-10 flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-2.5">
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-base font-semibold tracking-tight text-[var(--foreground)]">
            Logistics Control Map
          </h1>
          <span className="rounded bg-[var(--warn-soft)] px-2 py-0.5 font-mono text-[11px] font-medium text-[var(--warn-ink)]">
            Simulated data
          </span>
        </div>

        {/* Inline Parcel ID Lookup + Mode Filters + Add Parcel */}
        <div className="flex flex-wrap items-center gap-2">
          <form onSubmit={handleLookupSubmit} className="flex items-center gap-1.5">
            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-[var(--muted-foreground)]"
                strokeWidth={1.75}
              />
              <input
                type="text"
                value={lookupInput}
                onChange={(e) => {
                  setLookupInput(e.target.value)
                  if (lookupError) setLookupError(null)
                }}
                placeholder="Parcel ID (e.g. PCL-4001)"
                className="h-8 w-44 rounded-lg border border-[var(--border)] bg-white pl-8 pr-2 font-mono text-xs"
              />
            </div>
            <button
              type="submit"
              className="pressable h-8 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--foreground)]"
            >
              Locate
            </button>
            <button
              type="button"
              onClick={() => setCommandPaletteOpen(true)}
              className="pressable hidden sm:inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2 font-mono text-[11px] text-[var(--muted-strong)]"
            >
              <span>⌘K</span>
            </button>
          </form>

          <select
            value={modeFilter}
            onChange={(e) => setModeFilter(e.target.value)}
            aria-label="Filter by transport mode"
            className="h-8 rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
          >
            <option value="all">All modes ({parcels.length})</option>
            <option value="road">Road / Truck</option>
            <option value="rail">Rail</option>
            <option value="air">Air</option>
            <option value="sea">Sea / Maritime</option>
          </select>

          <button
            type="button"
            onClick={() => {
              setAddParcelError(null)
              setAddDrawerOpen(true)
            }}
            className="pressable inline-flex h-8 items-center gap-1.5 rounded-lg bg-[var(--foreground)] px-3 text-xs font-semibold text-white"
          >
            <Plus className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Add Parcel</span>
          </button>
        </div>
      </div>

      {lookupError && (
        <div className="glass-map-overlay flex items-center justify-between rounded-xl border border-[var(--warn)]/40 bg-[var(--warn-soft)] px-3.5 py-2 text-xs text-[var(--warn-ink)]">
          <span>{lookupError}</span>
          <button
            type="button"
            onClick={() => {
              setLookupError(null)
              setLookupInput('')
            }}
            aria-label="Clear error"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Main Map Area */}
      <div className="relative min-h-0 flex-1">
        {snapshotQuery.isLoading ? (
          <Skeleton className="h-full w-full rounded-2xl" />
        ) : snapshotQuery.isError ? (
          <ErrorState
            message="Could not load operational snapshot. Retry."
            onRetry={() => void snapshotQuery.refetch()}
          />
        ) : (
          <LogisticsMapCanvas
            snapshot={snapshotQuery.data}
            parcels={filteredParcels}
            onSelectParcel={(p) =>
              highlightParcel(p.id, {
                lng: p.position_lng,
                lat: p.position_lat,
                zoom: 7.5,
              })
            }
          />
        )}

        {/* Selected Parcel Detail Card */}
        {selectedParcel && (
          <div className="glass-map-overlay absolute right-3 top-3 z-10 w-80 rounded-2xl p-4 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-sm font-semibold text-[var(--foreground)]">
                    {selectedParcel.id}
                  </span>
                  <TransportModeBadge mode={selectedParcel.transport_mode} short />
                </div>
                <div className="mt-0.5 text-xs text-[var(--muted-strong)]">
                  {selectedParcel.description ?? 'Simulated parcel'}
                </div>
              </div>
              <button
                type="button"
                onClick={() => highlightParcel(null)}
                aria-label="Close parcel detail"
                className="rounded-md p-1 text-[var(--muted-foreground)] hover:text-[var(--foreground)]"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="flex items-center justify-center gap-2 rounded-xl border border-[var(--border)] bg-white/70 py-1.5">
              <ParcelCrate3D className="h-16 w-16" />
              {selectedParcel.transport_mode === 'road' && <Truck3D className="h-16 w-20" />}
              {selectedParcel.transport_mode === 'rail' && <Train3D className="h-16 w-20" />}
              {selectedParcel.transport_mode === 'air' && <Aircraft3D className="h-16 w-20" />}
              {selectedParcel.transport_mode === 'sea' && <Vessel3D className="h-16 w-20" />}
            </div>

            <div className="space-y-1.5 text-xs">
              <div className="flex justify-between">
                <span className="text-[var(--muted-foreground)]">Current location</span>
                <span className="font-medium text-right">
                  {selectedParcel.current_location_name}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--muted-foreground)]">Coordinates</span>
                <span className="font-mono tabular-nums">
                  {selectedParcel.position_lat.toFixed(4)},{' '}
                  {selectedParcel.position_lng.toFixed(4)}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--muted-foreground)]">Route</span>
                <span className="font-medium">
                  {selectedParcel.origin_name ?? '—'} -&gt;{' '}
                  {selectedParcel.destination_name ?? '—'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[var(--muted-foreground)]">Status · ETA</span>
                <span className="font-mono">
                  {selectedParcel.status} · {selectedParcel.eta ?? '—'}
                </span>
              </div>
              <div className="pt-1 text-[11px] text-[var(--warn-ink)]">
                Simulated position · updated {formatRelativeTime(selectedParcel.updated_at)}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Add Parcel Drawer */}
      <VaulDrawer
        open={addDrawerOpen}
        onOpenChange={setAddDrawerOpen}
        title="Add Simulated Parcel"
        description="Place a tracked parcel on the control map across any of the 4 transport modes."
      >
        <form
          onSubmit={(e) => {
            e.preventDefault()
            setAddParcelError(null)
            createParcelMutation.mutate({
              id: newId.trim(),
              transport_mode: newMode,
              status: newStatus,
              current_location_name: newLocationName.trim(),
              position_lat: Number(newLat),
              position_lng: Number(newLng),
              description: newDesc.trim() || undefined,
              eta: newEta.trim() || undefined,
            })
          }}
          className="space-y-3.5"
        >
          {addParcelError && (
            <div
              role="alert"
              className="rounded-xl border border-[var(--danger)]/35 bg-[var(--danger-soft)] px-3 py-2 text-xs font-medium text-[var(--danger)]"
            >
              {addParcelError}
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <label className="space-y-1">
              <span className="text-xs font-medium text-[var(--muted-strong)]">Parcel ID</span>
              <input
                type="text"
                required
                value={newId}
                onChange={(e) => setNewId(e.target.value)}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 font-mono text-xs"
              />
            </label>
            <label className="space-y-1">
              <span className="text-xs font-medium text-[var(--muted-strong)]">Mode</span>
              <select
                value={newMode}
                onChange={(e) => setNewMode(e.target.value as TransportMode)}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
              >
                <option value="road">Road / Truck</option>
                <option value="rail">Rail</option>
                <option value="air">Air</option>
                <option value="sea">Sea / Maritime</option>
              </select>
            </label>
          </div>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-[var(--muted-strong)]">
              Corridor Preset
            </span>
            <select
              onChange={(e) => {
                const preset = CORRIDOR_PRESETS[Number(e.target.value)]
                if (preset) {
                  setNewLocationName(preset.name)
                  setNewLat(preset.lat)
                  setNewLng(preset.lng)
                }
              }}
              className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
            >
              <option value="">Choose preset or enter coordinates below</option>
              {CORRIDOR_PRESETS.map((p, idx) => (
                <option key={p.label} value={idx}>
                  {p.label}
                </option>
              ))}
            </select>
          </label>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-[var(--muted-strong)]">
              Current Location Name
            </span>
            <input
              type="text"
              required
              value={newLocationName}
              onChange={(e) => setNewLocationName(e.target.value)}
              className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
            />
          </label>

          <div className="grid grid-cols-2 gap-3">
            <label className="space-y-1">
              <span className="text-xs font-medium text-[var(--muted-strong)]">Latitude</span>
              <input
                type="number"
                step="0.0001"
                required
                value={newLat}
                onChange={(e) => setNewLat(Number(e.target.value))}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 font-mono text-xs"
              />
            </label>
            <label className="space-y-1">
              <span className="text-xs font-medium text-[var(--muted-strong)]">Longitude</span>
              <input
                type="number"
                step="0.0001"
                required
                value={newLng}
                onChange={(e) => setNewLng(Number(e.target.value))}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 font-mono text-xs"
              />
            </label>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <label className="space-y-1">
              <span className="text-xs font-medium text-[var(--muted-strong)]">Status</span>
              <select
                value={newStatus}
                onChange={(e) => setNewStatus(e.target.value as ParcelStatus)}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
              >
                <option value="in_transit">in_transit</option>
                <option value="delayed">delayed</option>
                <option value="at_hub">at_hub</option>
                <option value="delivered">delivered</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-xs font-medium text-[var(--muted-strong)]">ETA</span>
              <input
                type="text"
                value={newEta}
                onChange={(e) => setNewEta(e.target.value)}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 font-mono text-xs"
              />
            </label>
          </div>

          <label className="block space-y-1">
            <span className="text-xs font-medium text-[var(--muted-strong)]">Description</span>
            <input
              type="text"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
            />
          </label>

          <button
            type="submit"
            disabled={createParcelMutation.isPending}
            className="pressable h-10 w-full rounded-xl bg-[var(--foreground)] text-xs font-semibold text-white disabled:opacity-50"
          >
            {createParcelMutation.isPending ? 'Creating...' : 'Create & locate on map'}
          </button>
        </form>
      </VaulDrawer>
    </div>
  )
}
