import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, ChevronRight, Edit2, Plus, Trash2, Undo2 } from 'lucide-react'
import { toast } from 'sonner'
import { api, ApiError } from '@/api/client'
import {
  CONSTRAINT_TYPE_LABELS,
  formatConstraintSummary,
} from '@/lib/utils'
import { EmptyState } from '@/components/ui/States'
import type {
  ConstraintOut,
  ConstraintType,
  OperationsSnapshot,
  TaskDetailOut,
} from '@/types/api'

interface ConstraintEditorProps {
  task: TaskDetailOut
  snapshot?: OperationsSnapshot
  readOnly?: boolean
}

export function ConstraintEditor({
  task,
  snapshot,
  readOnly = false,
}: ConstraintEditorProps) {
  const queryClient = useQueryClient()
  const [showAddForm, setShowAddForm] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [showRemoved, setShowRemoved] = useState(false)

  // Form state
  const [type, setType] = useState<ConstraintType>('reserve_stock')
  const [warehouseId, setWarehouseId] = useState(snapshot?.warehouses[0]?.id ?? 'BLR')
  const [fromWarehouseId, setFromWarehouseId] = useState(
    snapshot?.warehouses[1]?.id ?? 'MYS',
  )
  const [toWarehouseId, setToWarehouseId] = useState(
    snapshot?.warehouses[0]?.id ?? 'BLR',
  )
  const [customerId, setCustomerId] = useState(
    snapshot?.orders[0]?.customer_id ?? 'CUST-APEX',
  )
  const [productId, setProductId] = useState(
    snapshot?.orders[0]?.product_id ?? 'CU-450',
  )
  const [quantity, setQuantity] = useState(100)
  const [maxCost, setMaxCost] = useState(4800)
  const [priority, setPriority] = useState(1)

  const isTerminal =
    task.status === 'completed' ||
    task.status === 'cancelled' ||
    task.status === 'executing'
  const disabled = readOnly || isTerminal || task.mode !== 'collaborative'

  const customerMap = Object.fromEntries(
    (snapshot?.orders ?? []).map((o) => [o.customer_id, o.customer_name]),
  )

  const buildParams = (cType: ConstraintType): Record<string, unknown> => {
    switch (cType) {
      case 'reserve_stock':
        return {
          product_id: productId,
          customer_id: customerId,
          quantity: Number(quantity),
          warehouse_id: warehouseId,
        }
      case 'allow_transfer':
        return {
          from_warehouse_id: fromWarehouseId,
          to_warehouse_id: toWarehouseId,
        }
      case 'transport_budget':
        return { max_cost: Number(maxCost), currency: 'INR' }
      case 'exclude_warehouse':
        return { warehouse_id: warehouseId }
      case 'customer_priority':
        return { customer_id: customerId, priority: Number(priority) }
    }
  }

  const addMutation = useMutation({
    mutationFn: () =>
      api.addConstraint(task.id, {
        expected_revision: task.revision,
        type,
        params: buildParams(type),
        source: 'human_direct',
      }),
    onSuccess: (res) => {
      toast.success(
        res.superseded_run_id
          ? `Constraint added · Run superseded (rev ${res.revision})`
          : `Constraint added (rev ${res.revision})`,
      )
      setShowAddForm(false)
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.error('The task changed. Review and try again.')
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Failed to add constraint')
      }
    },
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, params }: { id: string; params: Record<string, unknown> }) =>
      api.updateConstraint(task.id, id, {
        expected_revision: task.revision,
        params,
      }),
    onSuccess: (res) => {
      toast.success(`Constraint updated (rev ${res.revision})`)
      setEditingId(null)
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.error('The task changed. Review and try again.')
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Failed to update constraint')
      }
    },
  })

  const removeMutation = useMutation({
    mutationFn: (id: string) => api.removeConstraint(task.id, id, task.revision),
    onSuccess: (res) => {
      toast.success(`Constraint removed (rev ${res.revision})`)
      void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'revision_conflict') {
        toast.error('The task changed. Review and try again.')
        void queryClient.invalidateQueries({ queryKey: ['task', task.id] })
      } else {
        toast.error(err instanceof Error ? err.message : 'Failed to remove constraint')
      }
    },
  })

  const activeConstraints = task.constraints.filter((c) => c.status === 'active')
  const removedConstraints = task.constraints.filter((c) => c.status === 'removed')

  const openEdit = (c: ConstraintOut) => {
    setType(c.type)
    if (typeof c.params.warehouse_id === 'string') setWarehouseId(c.params.warehouse_id)
    if (typeof c.params.from_warehouse_id === 'string')
      setFromWarehouseId(c.params.from_warehouse_id)
    if (typeof c.params.to_warehouse_id === 'string')
      setToWarehouseId(c.params.to_warehouse_id)
    if (typeof c.params.customer_id === 'string') setCustomerId(c.params.customer_id)
    if (typeof c.params.product_id === 'string') setProductId(c.params.product_id)
    if (c.params.quantity != null) setQuantity(Number(c.params.quantity))
    if (c.params.max_cost != null) setMaxCost(Number(c.params.max_cost))
    if (c.params.priority != null) setPriority(Number(c.params.priority))
    setEditingId(c.id)
    setShowAddForm(false)
  }

  const warehouses = snapshot?.warehouses ?? [
    { id: 'BLR', name: 'Bengaluru DC' },
    { id: 'MYS', name: 'Mysuru Hub' },
    { id: 'MAA', name: 'Chennai Hub' },
  ]
  const customers = Array.from(
    new Map(
      (snapshot?.orders ?? []).map((o) => [
        o.customer_id,
        { id: o.customer_id, name: o.customer_name },
      ]),
    ).values(),
  )
  const customerOptions =
    customers.length > 0
      ? customers
      : [
          { id: 'CUST-APEX', name: 'Apex Motors' },
          { id: 'CUST-KAVERI', name: 'Kaveri Retail' },
          { id: 'CUST-NANDI', name: 'Nandi Engineering' },
          { id: 'CUST-SOUTHLINE', name: 'Southline Traders' },
        ]

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-semibold uppercase tracking-[0.06em] text-[var(--muted-foreground)]">
          Constraints ({activeConstraints.length})
        </h2>
        {!disabled && (
          <button
            type="button"
            onClick={() => {
              setEditingId(null)
              setShowAddForm((v) => !v)
            }}
            className="pressable inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--foreground)]"
          >
            <Plus className="h-3.5 w-3.5" strokeWidth={1.75} />
            <span>Add constraint</span>
          </button>
        )}
      </div>

      {/* Add / Edit Typed Form */}
      {(showAddForm || editingId) && !disabled && (
        <div className="rounded-xl border border-[var(--human)]/40 bg-white p-3 space-y-2.5 shadow-xs">
          <div className="text-xs font-semibold text-[var(--human-ink)]">
            {editingId ? 'Edit constraint' : 'New constraint'}
          </div>
          {!editingId && (
            <label className="block space-y-1">
              <span className="text-[11px] font-medium text-[var(--muted-strong)]">Type</span>
              <select
                value={type}
                onChange={(e) => setType(e.target.value as ConstraintType)}
                className="h-9 w-full rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs"
              >
                {Object.entries(CONSTRAINT_TYPE_LABELS).map(([k, label]) => (
                  <option key={k} value={k}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
          )}

          {type === 'reserve_stock' && (
            <div className="grid grid-cols-2 gap-2">
              <label className="col-span-2 space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">Customer</span>
                <select
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
                >
                  {customerOptions.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.id})
                    </option>
                  ))}
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">Warehouse</span>
                <select
                  value={warehouseId}
                  onChange={(e) => setWarehouseId(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
                >
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.id}
                    </option>
                  ))}
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">Quantity</span>
                <input
                  type="number"
                  min={1}
                  value={quantity}
                  onChange={(e) => setQuantity(Number(e.target.value))}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 font-mono text-xs"
                />
              </label>
              <label className="col-span-2 space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">Product ID</span>
                <input
                  type="text"
                  value={productId}
                  onChange={(e) => setProductId(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 font-mono text-xs"
                />
              </label>
            </div>
          )}

          {type === 'allow_transfer' && (
            <div className="grid grid-cols-2 gap-2">
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">From</span>
                <select
                  value={fromWarehouseId}
                  onChange={(e) => setFromWarehouseId(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
                >
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.id}
                    </option>
                  ))}
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">To</span>
                <select
                  value={toWarehouseId}
                  onChange={(e) => setToWarehouseId(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
                >
                  {warehouses.map((w) => (
                    <option key={w.id} value={w.id}>
                      {w.id}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          )}

          {type === 'transport_budget' && (
            <label className="block space-y-1">
              <span className="text-[11px] text-[var(--muted-strong)]">Max Cost (INR)</span>
              <input
                type="number"
                min={0}
                value={maxCost}
                onChange={(e) => setMaxCost(Number(e.target.value))}
                className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 font-mono text-xs"
              />
            </label>
          )}

          {type === 'exclude_warehouse' && (
            <label className="block space-y-1">
              <span className="text-[11px] text-[var(--muted-strong)]">Warehouse</span>
              <select
                value={warehouseId}
                onChange={(e) => setWarehouseId(e.target.value)}
                className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
              >
                {warehouses.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.id} — {w.name}
                  </option>
                ))}
              </select>
            </label>
          )}

          {type === 'customer_priority' && (
            <div className="grid grid-cols-2 gap-2">
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">Customer</span>
                <select
                  value={customerId}
                  onChange={(e) => setCustomerId(e.target.value)}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 text-xs"
                >
                  {customerOptions.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-[var(--muted-strong)]">Priority (1-5)</span>
                <input
                  type="number"
                  min={1}
                  max={5}
                  value={priority}
                  onChange={(e) => setPriority(Number(e.target.value))}
                  className="h-8 w-full rounded-lg border border-[var(--border)] bg-white px-2 font-mono text-xs"
                />
              </label>
            </div>
          )}

          <div className="flex items-center justify-end gap-2 pt-1">
            <button
              type="button"
              onClick={() => {
                setShowAddForm(false)
                setEditingId(null)
              }}
              className="pressable h-8 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--muted-strong)]"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={addMutation.isPending || updateMutation.isPending}
              onClick={() => {
                if (editingId) {
                  updateMutation.mutate({ id: editingId, params: buildParams(type) })
                } else {
                  addMutation.mutate()
                }
              }}
              className="pressable h-8 rounded-lg bg-[var(--human-ink)] px-3 text-xs font-medium text-white disabled:opacity-50"
            >
              {editingId ? 'Save change' : 'Apply constraint'}
            </button>
          </div>
        </div>
      )}

      {/* Active Constraint List */}
      {activeConstraints.length === 0 ? (
        <EmptyState
          title="No constraints"
          description="No constraints. The agent plans from stock data alone. Add one when you know something the data does not."
        />
      ) : (
        <div className="space-y-2">
          {activeConstraints.map((c) => (
            <div
              key={c.id}
              className="rounded-xl border border-[var(--border)] border-l-[3px] border-l-[var(--human)] bg-white/85 p-3"
            >
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-semibold uppercase tracking-[0.04em] text-[var(--human-ink)]">
                      {CONSTRAINT_TYPE_LABELS[c.type] ?? c.type}
                    </span>
                    <span className="font-mono text-[11px] text-[var(--muted-foreground)]">
                      rev {c.added_at_revision}
                    </span>
                  </div>
                  <p className="mt-1 text-sm leading-snug text-[var(--foreground)]">
                    {formatConstraintSummary(c, customerMap)}
                  </p>
                </div>
              </div>

              {c.source === 'human_message' && c.source_text && (
                <div className="mt-2 flex items-center justify-between gap-2 rounded-lg bg-[var(--human-soft)]/50 px-2 py-1 text-[11px] text-[var(--muted-strong)]">
                  <span className="truncate italic">
                    From your message: &ldquo;{c.source_text}&rdquo;
                  </span>
                  {!disabled && (
                    <button
                      type="button"
                      onClick={() => removeMutation.mutate(c.id)}
                      className="inline-flex shrink-0 items-center gap-1 font-medium text-[var(--human-ink)] hover:underline"
                    >
                      <Undo2 className="h-3 w-3" strokeWidth={1.75} />
                      <span>Undo</span>
                    </button>
                  )}
                </div>
              )}

              {!disabled && (
                <div className="mt-2 flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => openEdit(c)}
                    className="pressable inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--muted-strong)] hover:text-[var(--foreground)]"
                  >
                    <Edit2 className="h-3 w-3" strokeWidth={1.75} />
                    <span>Edit</span>
                  </button>
                  <button
                    type="button"
                    disabled={removeMutation.isPending}
                    onClick={() => removeMutation.mutate(c.id)}
                    className="pressable inline-flex h-8 items-center gap-1 rounded-lg border border-[var(--border)] bg-white px-2.5 text-xs font-medium text-[var(--danger)]"
                  >
                    <Trash2 className="h-3 w-3" strokeWidth={1.75} />
                    <span>Remove</span>
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Collapsed Removed Section */}
      {removedConstraints.length > 0 && (
        <div className="pt-1">
          <button
            type="button"
            onClick={() => setShowRemoved((v) => !v)}
            className="flex items-center gap-1 text-xs font-medium text-[var(--muted-foreground)] hover:text-[var(--foreground)]"
          >
            {showRemoved ? (
              <ChevronDown className="h-3.5 w-3.5" strokeWidth={1.75} />
            ) : (
              <ChevronRight className="h-3.5 w-3.5" strokeWidth={1.75} />
            )}
            <span>Removed ({removedConstraints.length})</span>
          </button>
          {showRemoved && (
            <div className="mt-2 space-y-1.5">
              {removedConstraints.map((c) => (
                <div
                  key={c.id}
                  className="rounded-lg border border-[var(--border)] bg-white/50 px-3 py-2 text-xs text-[var(--muted-foreground)] line-through"
                >
                  {formatConstraintSummary(c, customerMap)}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
