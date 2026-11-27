import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { formatDistanceToNowStrict, parseISO } from 'date-fns'
import type { ConstraintOut, ConstraintType, TaskStatus, TransportMode } from '@/types/api'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatINR(amount: number): string {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(amount)
}

export function formatNumber(n: number): string {
  return new Intl.NumberFormat('en-IN').format(n)
}

export function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return '—'
  try {
    const d = parseISO(iso)
    return d.toLocaleTimeString('en-IN', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false,
    })
  } catch {
    return iso
  }
}

export function formatRelativeTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  try {
    return formatDistanceToNowStrict(parseISO(iso), { addSuffix: true })
  } catch {
    return iso
  }
}

export const TRANSPORT_MODE_META: Record<
  TransportMode,
  {
    label: string
    shortLabel: string
    softBg: string
    ink: string
    markerFill: string
  }
> = {
  road: {
    label: 'Road / Truck',
    shortLabel: 'Road',
    softBg: 'var(--transport-road-soft)',
    ink: 'var(--transport-road)',
    markerFill: 'var(--transport-road-marker)',
  },
  rail: {
    label: 'Rail',
    shortLabel: 'Rail',
    softBg: 'var(--transport-rail-soft)',
    ink: 'var(--transport-rail)',
    markerFill: 'var(--transport-rail-marker)',
  },
  air: {
    label: 'Air',
    shortLabel: 'Air',
    softBg: 'var(--transport-air-soft)',
    ink: 'var(--transport-air)',
    markerFill: 'var(--transport-air-marker)',
  },
  sea: {
    label: 'Sea / Maritime',
    shortLabel: 'Sea',
    softBg: 'var(--transport-sea-soft)',
    ink: 'var(--transport-sea)',
    markerFill: 'var(--transport-sea-marker)',
  },
}

export const TASK_STATUS_META: Record<
  TaskStatus,
  {
    label: string
    color: string
    bg: string
  }
> = {
  active: {
    label: 'Agent working',
    color: 'var(--agent)',
    bg: 'var(--agent-soft)',
  },
  awaiting_human: {
    label: 'Your decision needed',
    color: 'var(--warn-ink)',
    bg: 'var(--warn-soft)',
  },
  awaiting_approval: {
    label: 'Approval required',
    color: 'var(--human-ink)',
    bg: 'var(--human-soft)',
  },
  paused: {
    label: 'Paused',
    color: 'var(--muted-strong)',
    bg: 'rgba(17, 19, 24, 0.06)',
  },
  executing: {
    label: 'Applying approved actions',
    color: 'var(--agent)',
    bg: 'var(--agent-soft)',
  },
  completed: {
    label: 'Completed',
    color: 'var(--ok)',
    bg: 'var(--ok-soft)',
  },
  cancelled: {
    label: 'Cancelled',
    color: 'var(--muted-strong)',
    bg: 'rgba(17, 19, 24, 0.06)',
  },
  failed: {
    label: 'Agent run failed · Retry',
    color: 'var(--danger)',
    bg: 'var(--danger-soft)',
  },
}

export const CONSTRAINT_TYPE_LABELS: Record<ConstraintType, string> = {
  reserve_stock: 'Reserve Stock',
  allow_transfer: 'Allow Transfer',
  transport_budget: 'Transport Budget',
  exclude_warehouse: 'Exclude Warehouse',
  customer_priority: 'Customer Priority',
}

export function formatConstraintSummary(
  c: Pick<ConstraintOut, 'type' | 'params'>,
  customerNameMap?: Record<string, string>,
): string {
  const p = c.params
  switch (c.type) {
    case 'reserve_stock': {
      const custId = String(p.customer_id ?? '')
      const cust = customerNameMap?.[custId] || custId
      return `Reserve ${p.quantity ?? 0} units of ${p.product_id ?? ''} for ${cust} at ${p.warehouse_id ?? ''}`
    }
    case 'allow_transfer':
      return `Allow transfer from ${p.from_warehouse_id ?? ''} to ${p.to_warehouse_id ?? ''}`
    case 'transport_budget':
      return `Max transport budget ${formatINR(Number(p.max_cost ?? 0))}`
    case 'exclude_warehouse':
      return `Exclude warehouse ${p.warehouse_id ?? ''}`
    case 'customer_priority': {
      const custId = String(p.customer_id ?? '')
      const cust = customerNameMap?.[custId] || custId
      return `Priority ${p.priority ?? 1} for ${cust}`
    }
    default:
      return JSON.stringify(p)
  }
}
