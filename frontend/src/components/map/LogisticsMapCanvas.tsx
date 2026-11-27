import { useEffect, useRef } from 'react'
import * as maplibregl from 'maplibre-gl'
import { TRANSPORT_MODE_META, cn } from '@/lib/utils'
import { useUiStore } from '@/store/uiStore'
import type { OperationsSnapshot, ParcelOut, TransportMode } from '@/types/api'
import { TransportModeIcon } from '@/components/ui/TransportModeBadge'

interface LogisticsMapCanvasProps {
  snapshot?: OperationsSnapshot
  parcels?: ParcelOut[]
  compact?: boolean
  onSelectParcel?: (parcel: ParcelOut) => void
  className?: string
}

const LIGHT_MAP_STYLE: maplibregl.StyleSpecification = {
  version: 8,
  sources: {
    osm: {
      type: 'raster',
      tiles: ['https://a.basemaps.cartocdn.com/light_all/{z}/{x}/{y}@2x.png'],
      tileSize: 256,
      attribution: '© OpenStreetMap · © CARTO',
    },
  },
  layers: [
    {
      id: 'background',
      type: 'background',
      paint: { 'background-color': '#EEF1F5' },
    },
    {
      id: 'osm-tiles',
      type: 'raster',
      source: 'osm',
      paint: { 'raster-opacity': 0.92 },
    },
  ],
}

const MODE_MARKER_COLORS: Record<TransportMode, string> = {
  road: '#334155',
  rail: '#5B21B6',
  air: '#0369A1',
  sea: '#0F766E',
}

const MODE_GLYPH_SVG: Record<TransportMode, string> = {
  road: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M14 18V6a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v11a1 1 0 0 0 1 1h2"/><path d="M15 18H9"/><path d="M19 18h2a1 1 0 0 0 1-1v-3.65a1 1 0 0 0-.22-.624l-3.48-4.35A1 1 0 0 0 17.52 8H14"/><circle cx="17" cy="18" r="2"/><circle cx="7" cy="18" r="2"/></svg>',
  rail: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M8 3.1V7a4 4 0 0 0 8 0V3.1"/><path d="m9 15-1-1"/><path d="m15 15 1-1"/><path d="M9 19c-2.8 0-5-2.2-5-5v-4a8 8 0 0 1 16 0v4c0 2.8-2.2 5-5 5Z"/><path d="m8 19-2 3"/><path d="m16 19 2 3"/></svg>',
  air: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M17.8 19.2 16 11l3.5-3.5C21 6 21.5 4 21 3c-1-.5-3 0-4.5 1.5L13 8 4.8 6.2c-.5-.1-.9.1-1.1.5l-.3.5c-.2.5-.1 1 .3 1.3L9 12l-2 3H4l-1 1 3 2 2 3 1-1v-3l3-2 3.5 5.3c.3.4.8.5 1.3.3l.5-.2c.4-.3.6-.7.5-1.2z"/></svg>',
  sea: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M2 21c.6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1 .6.5 1.2 1 2.5 1 2.5 0 2.5-2 5-2 1.3 0 1.9.5 2.5 1"/><path d="M19.38 20A11.6 11.6 0 0 0 21 14l-9-4-9 4c0 2.9.94 5.34 2.81 7.76"/><path d="M19 13V7a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2v6"/><path d="M12 10v4"/><path d="M12 2v3"/></svg>',
}

export function LogisticsMapCanvas({
  snapshot,
  parcels = [],
  compact = false,
  onSelectParcel,
  className,
}: LogisticsMapCanvasProps) {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const mapRef = useRef<maplibregl.Map | null>(null)
  const markersRef = useRef<maplibregl.Marker[]>([])
  const onSelectParcelRef = useRef(onSelectParcel)
  onSelectParcelRef.current = onSelectParcel

  const highlightedParcelId = useUiStore((s) => s.highlightedParcelId)
  const mapFlyToTarget = useUiStore((s) => s.mapFlyToTarget)
  const reducedMotion = useUiStore((s) => s.reducedMotion)

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: LIGHT_MAP_STYLE,
      center: [77.5946, 13.8],
      zoom: compact ? 5.2 : 5.7,
      attributionControl: false,
    })

    if (!compact) {
      map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    }

    map.on('load', () => {
      map.addSource('routes', {
        type: 'geojson',
        data: { type: 'FeatureCollection', features: [] },
      })

      map.addLayer({
        id: 'delayed-shipment-routes',
        type: 'line',
        source: 'routes',
        filter: ['==', ['get', 'kind'], 'delayed_shipment'],
        paint: {
          'line-color': '#B26A00',
          'line-width': 2.5,
          'line-dasharray': [2, 2],
        },
      })

      map.addLayer({
        id: 'transfer-lanes',
        type: 'line',
        source: 'routes',
        filter: ['==', ['get', 'kind'], 'lane'],
        paint: {
          'line-color': '#64748B',
          'line-width': 1.5,
          'line-opacity': 0.55,
        },
      })
    })

    mapRef.current = map

    return () => {
      markersRef.current.forEach((m) => m.remove())
      markersRef.current = []
      map.remove()
      mapRef.current = null
    }
  }, [compact])

  // Update GeoJSON routes when snapshot changes
  useEffect(() => {
    const map = mapRef.current
    if (!map || !snapshot) return

    const updateRoutes = () => {
      const source = map.getSource('routes') as maplibregl.GeoJSONSource | undefined
      if (!source) return

      const warehouseById = new Map(snapshot.warehouses.map((w) => [w.id, w]))
      const features: Array<{
        type: 'Feature'
        properties: Record<string, string>
        geometry: { type: 'LineString'; coordinates: [number, number][] }
      }> = []

      for (const lane of snapshot.lanes) {
        const from = warehouseById.get(lane.from_warehouse_id)
        const to = warehouseById.get(lane.to_warehouse_id)
        if (from && to) {
          features.push({
            type: 'Feature',
            properties: { kind: 'lane', id: lane.id },
            geometry: {
              type: 'LineString',
              coordinates: [
                [from.lng, from.lat],
                [to.lng, to.lat],
              ],
            },
          })
        }
      }

      for (const shp of snapshot.shipments) {
        const dest = warehouseById.get(shp.destination_warehouse_id)
        if (dest) {
          features.push({
            type: 'Feature',
            properties: { kind: 'delayed_shipment', id: shp.id },
            geometry: {
              type: 'LineString',
              coordinates: [
                [shp.origin.lng, shp.origin.lat],
                [shp.position.lng, shp.position.lat],
                [dest.lng, dest.lat],
              ],
            },
          })
        }
      }

      source.setData({ type: 'FeatureCollection', features })
    }

    if (map.isStyleLoaded()) {
      updateRoutes()
    } else {
      map.once('load', updateRoutes)
    }
  }, [snapshot])

  // Render markers for warehouses, delayed shipments, and 4-mode parcels
  useEffect(() => {
    const map = mapRef.current
    if (!map) return

    markersRef.current.forEach((m) => m.remove())
    markersRef.current = []

    if (snapshot) {
      for (const wh of snapshot.warehouses) {
        const inv = snapshot.inventory.find((i) => i.warehouse_id === wh.id)
        const avail = inv?.available ?? 0
        const isShortage = avail <= 50

        const el = document.createElement('div')
        el.className = 'flex items-center gap-1.5 rounded-lg px-2 py-1 text-[11px] font-semibold shadow-sm'
        el.style.background = '#FFFFFF'
        el.style.color = '#111318'
        el.style.border = isShortage ? '2px solid #B42424' : '1px solid rgba(17,19,24,0.18)'
        el.innerHTML = `<span style="font-family:var(--font-mono)">${wh.id}</span><span style="color:${isShortage ? '#B42424' : '#0E7A45'};font-family:var(--font-mono)">${avail}</span>`

        const marker = new maplibregl.Marker({ element: el })
          .setLngLat([wh.lng, wh.lat])
          .addTo(map)
        markersRef.current.push(marker)
      }

      for (const shp of snapshot.shipments) {
        if (shp.status === 'delayed') {
          const el = document.createElement('div')
          el.className = 'rounded-full px-2 py-0.5 text-[10px] font-mono font-semibold shadow-sm'
          el.style.background = '#FBEFD9'
          el.style.color = '#8F5300'
          el.style.border = '1px solid #B26A00'
          el.textContent = `${shp.id} · delayed`

          const marker = new maplibregl.Marker({ element: el })
            .setLngLat([shp.position.lng, shp.position.lat])
            .addTo(map)
          markersRef.current.push(marker)
        }
      }
    }

    for (const parcel of parcels) {
      const isHighlighted = highlightedParcelId === parcel.id
      const bg = MODE_MARKER_COLORS[parcel.transport_mode] ?? '#334155'

      const el = document.createElement('button')
      el.type = 'button'
      el.setAttribute('aria-label', `${parcel.id} ${TRANSPORT_MODE_META[parcel.transport_mode].label}`)
      el.className = cn(
        'flex items-center gap-1 rounded-full px-2 py-1 text-[11px] font-mono font-semibold text-white shadow-md cursor-pointer transition-transform',
        isHighlighted && !reducedMotion && 'parcel-marker-highlighted',
      )
      el.style.background = bg
      el.style.border = isHighlighted ? '2px solid #BD3B09' : '1.5px solid rgba(255,255,255,0.9)'
      el.style.transform = isHighlighted ? 'scale(1.25)' : 'scale(1)'
      el.innerHTML = `${MODE_GLYPH_SVG[parcel.transport_mode]}<span>${parcel.id}</span>`
      el.addEventListener('click', (e) => {
        e.stopPropagation()
        onSelectParcelRef.current?.(parcel)
      })

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([parcel.position_lng, parcel.position_lat])
        .addTo(map)
      markersRef.current.push(marker)
    }
  }, [snapshot, parcels, highlightedParcelId, reducedMotion])

  // Interruptible flyTo when highlight target changes
  useEffect(() => {
    const map = mapRef.current
    if (!map || !mapFlyToTarget) return

    map.flyTo({
      center: [mapFlyToTarget.lng, mapFlyToTarget.lat],
      zoom: mapFlyToTarget.zoom ?? 7.4,
      duration: reducedMotion ? 0 : 650,
      essential: false,
    })
  }, [mapFlyToTarget, reducedMotion])

  return (
    <div className={cn('relative h-full w-full overflow-hidden rounded-2xl', className)}>
      <div ref={containerRef} className="h-full w-full" />

      {/* Permanent Honesty Badge & 4-Mode Legend */}
      <div className="glass-map-overlay pointer-events-auto absolute bottom-3 left-3 z-10 flex flex-wrap items-center gap-2 rounded-xl px-3 py-2 text-xs">
        <span className="rounded bg-[var(--warn-soft)] px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--warn-ink)]">
          Simulated positions
        </span>
        <span className="text-[var(--muted-foreground)]">·</span>
        {(['road', 'rail', 'air', 'sea'] as const).map((mode) => (
          <span
            key={mode}
            className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-medium"
            style={{
              backgroundColor: TRANSPORT_MODE_META[mode].softBg,
              color: TRANSPORT_MODE_META[mode].ink,
            }}
          >
            <TransportModeIcon mode={mode} className="h-3 w-3" />
            <span>{TRANSPORT_MODE_META[mode].shortLabel}</span>
          </span>
        ))}
      </div>
    </div>
  )
}
