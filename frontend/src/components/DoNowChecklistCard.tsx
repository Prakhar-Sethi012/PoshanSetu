import { useCallback, useEffect, useState } from "react";
import { getDoNowChecklist } from "../api/phase4Client";
import type { DoNowChecklistItem, DoNowChecklistResponse } from "../api/phase4Types";
import { readJson, writeJson } from "../core/storage";
import { Icon } from "../core/ui/Icon";

export interface DoNowChecklistCardProps {
  idOrPseudonym?: string | null;
  byBeneficiary?: boolean;
  subjectName?: string | null;
  presetChecklist?: DoNowChecklistResponse | null;
}

function formatSummary(raw: string): string {
  return raw
    .replace(/_/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function badgeClasses(item: DoNowChecklistItem): string {
  if (item.layer === "AI_BARRIER") {
    return "border-[#C7D2FE] bg-[#EEF2FF] text-[#4338CA]";
  }
  if (item.priority === "HIGH") {
    return "border-[#F8B4B4] bg-[#FDECEC] text-[#B42318]";
  }
  return "border-[#FCD38D] bg-[#FEF4E6] text-[#B45309]";
}

export function DoNowChecklistCard({
  idOrPseudonym,
  byBeneficiary = false,
  subjectName,
  presetChecklist = null,
}: DoNowChecklistCardProps) {
  const [data, setData] = useState<DoNowChecklistResponse | null>(presetChecklist);
  const [loading, setLoading] = useState<boolean>(!presetChecklist && Boolean(idOrPseudonym));
  const [error, setError] = useState<string | null>(null);
  const [checkedIds, setCheckedIds] = useState<Record<string, boolean>>({});

  const targetKey = presetChecklist
    ? `preset:${presetChecklist.case_id ?? presetChecklist.pseudonym_id}`
    : idOrPseudonym
      ? `${byBeneficiary ? "ben" : "case"}:${idOrPseudonym}`
      : "";

  const loadChecklist = useCallback(async () => {
    if (presetChecklist) {
      setData(presetChecklist);
      setLoading(false);
      setError(null);
      return;
    }
    const target = (idOrPseudonym ?? "").trim();
    if (!target) {
      setData(null);
      setLoading(false);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const response = await getDoNowChecklist(target, byBeneficiary);
      setData(response);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load checklist");
      setData(null);
    } finally {
      setLoading(false);
    }
  }, [byBeneficiary, idOrPseudonym, presetChecklist]);

  useEffect(() => {
    void loadChecklist();
  }, [loadChecklist]);

  useEffect(() => {
    if (!data || !targetKey) return;
    const saved = readJson<Record<string, boolean>>(`ps:donow:${targetKey}`, {});
    const initial: Record<string, boolean> = {};
    for (const item of data.items) {
      initial[item.id] = saved[item.id] ?? Boolean(item.completed);
    }
    setCheckedIds(initial);
  }, [data, targetKey]);

  const toggleItem = (itemId: string) => {
    setCheckedIds((prev) => {
      const next = { ...prev, [itemId]: !prev[itemId] };
      if (targetKey) {
        writeJson(`ps:donow:${targetKey}`, next);
      }
      return next;
    });
  };

  const items = data?.items ?? [];
  const total = items.length;
  const doneCount = items.filter((item) => Boolean(checkedIds[item.id])).length;
  const allDone = total > 0 && doneCount === total;

  return (
    <section
      className="card flex flex-col gap-3 p-4"
      aria-label="Do Now Action Checklist"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2">
          <span className="shrink-0 text-[#0B7F8A]">
            <Icon name="list" size={20} />
          </span>
          <div className="min-w-0">
            <h2 className="text-base font-bold leading-tight text-ink">
              Do Now — Action Checklist
            </h2>
            {subjectName && (
              <p className="truncate text-xs text-muted">{subjectName}</p>
            )}
          </div>
        </div>
        {data && (
          <span
            className={`shrink-0 rounded-full border px-2.5 py-0.5 text-xs font-bold ${
              allDone
                ? "border-[#A7F3D0] bg-[#ECFDF5] text-[#047857]"
                : "border-line bg-surface text-ink"
            }`}
          >
            {doneCount} / {total} Done
          </span>
        )}
      </div>

      {data && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-line bg-surface px-2.5 py-0.5 text-xs font-semibold text-ink">
            {formatSummary(data.condition_summary)}
          </span>
          {data.dropout_risk_pct !== null && data.dropout_risk_pct !== undefined && (
            <span
              className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                data.dropout_risk_pct >= 60
                  ? "border-[#F8B4B4] bg-[#FDECEC] text-[#B42318]"
                  : "border-[#C7D2FE] bg-[#EEF2FF] text-[#4338CA]"
              }`}
            >
              Dropout risk: {Math.round(data.dropout_risk_pct)}%
            </span>
          )}
        </div>
      )}

      {loading && (
        <p className="py-2 text-sm text-muted" role="status">
          Loading prioritized action checklist...
        </p>
      )}

      {!loading && error && (
        <div className="flex items-center justify-between gap-3 rounded-xl border border-[#F8B4B4] bg-[#FDECEC] px-3 py-2 text-sm text-[#B42318]">
          <span>Unable to load Do-Now checklist.</span>
          <button
            type="button"
            className="rounded-lg border border-[#B42318] bg-white px-2.5 py-1 text-xs font-semibold text-[#B42318]"
            onClick={() => void loadChecklist()}
          >
            Retry
          </button>
        </div>
      )}

      {!loading && !error && data && items.length === 0 && (
        <p className="py-1 text-sm text-muted">
          No pending actions right now. Continue routine growth monitoring.
        </p>
      )}

      {!loading && !error && items.length > 0 && (
        <div className="flex flex-col gap-2">
          {items.map((item) => {
            const checked = Boolean(checkedIds[item.id]);
            return (
              <label
                key={item.id}
                className={`flex min-h-[48px] cursor-pointer items-start gap-3 rounded-xl border px-3 py-2.5 transition-colors ${
                  checked
                    ? "border-[#A7F3D0] bg-[#ECFDF5]/60 opacity-75"
                    : "border-line bg-card hover:border-[#0B7F8A]/40"
                }`}
              >
                <input
                  type="checkbox"
                  className="mt-1 h-5 w-5 shrink-0 accent-[#0B7F8A]"
                  checked={checked}
                  onChange={() => toggleItem(item.id)}
                />
                <span className="min-w-0 flex-1">
                  <span className="mb-1 flex flex-wrap items-center gap-1.5">
                    <span
                      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-bold ${badgeClasses(item)}`}
                    >
                      {item.layer === "AI_BARRIER"
                        ? item.badge_label || "AI Priority Tip"
                        : item.badge_label || "Govt Protocol"}
                    </span>
                    <span
                      className={`text-sm font-bold leading-snug ${
                        checked ? "text-muted line-through" : "text-ink"
                      }`}
                    >
                      {item.title}
                    </span>
                  </span>
                  <span
                    className={`block text-xs leading-relaxed ${
                      checked ? "text-muted line-through" : "text-muted"
                    }`}
                  >
                    {item.instruction}
                  </span>
                </span>
              </label>
            );
          })}
        </div>
      )}
    </section>
  );
}
