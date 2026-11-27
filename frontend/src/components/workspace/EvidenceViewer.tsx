import { VaulDrawer } from '@/components/ui/VaulDrawer'
import { EmptyState } from '@/components/ui/States'
import type { FindingOut } from '@/types/api'

export function EvidenceViewer({
  open,
  onOpenChange,
  findings,
  evidenceIds,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  findings: FindingOut[]
  evidenceIds: string[]
}) {
  const matched =
    evidenceIds.length > 0
      ? findings.filter((f) => evidenceIds.includes(f.activity_id))
      : findings

  return (
    <VaulDrawer
      open={open}
      onOpenChange={onOpenChange}
      title="Structured Evidence"
      description="Raw tool findings linked to this plan version."
    >
      {matched.length === 0 ? (
        <EmptyState
          title="No evidence records"
          description="No structured tool findings were attached to this option yet."
        />
      ) : (
        <div className="space-y-3">
          {matched.map((f) => (
            <div
              key={f.activity_id}
              className="rounded-xl border border-[var(--border)] bg-white/80 p-3 space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="rounded bg-[var(--agent-soft)] px-2 py-0.5 font-mono text-[11px] font-semibold text-[var(--agent)]">
                  {f.tool}
                </span>
                <span className="font-mono text-[11px] text-[var(--muted-foreground)]">
                  {f.activity_id}
                </span>
              </div>
              <p className="text-xs font-medium text-[var(--foreground)]">{f.summary}</p>
              <pre className="overflow-x-auto rounded-lg bg-black/5 p-2.5 font-mono text-[11px] text-[var(--muted-strong)]">
                {JSON.stringify(f.result, null, 2)}
              </pre>
            </div>
          ))}
        </div>
      )}
    </VaulDrawer>
  )
}
