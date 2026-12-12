import { useState } from "react";
import type { MeasurementHistoryItem } from "../api/types";

export interface GrowthTrajectoryCardProps {
  items: MeasurementHistoryItem[];
  ageMonths: number | null;
}

type MetricView = "weight" | "muac";

interface VelocityStatus {
  label: string;
  toneClass: string;
}

function formatShortDate(raw: string): string {
  if (!raw) return "";
  const d = raw.length === 10 ? new Date(`${raw}T00:00:00`) : new Date(raw);
  if (Number.isNaN(d.getTime())) return raw.slice(0, 10);
  return d.toLocaleDateString("en-IN", { day: "numeric", month: "short" });
}

function whzColor(whz: number | null | undefined): string {
  if (whz === null || whz === undefined || !Number.isFinite(whz)) return "#0B7F8A";
  if (whz < -3) return "#B42318";
  if (whz < -2) return "#D97706";
  return "#047857";
}

function muacColor(muac: number): string {
  if (muac < 11.5) return "#B42318";
  if (muac < 12.5) return "#D97706";
  return "#047857";
}

function computeVelocity(weights: number[]): VelocityStatus {
  if (weights.length < 2) {
    return {
      label: "Baseline recorded — need 2 visits for trend",
      toneClass: "border-line bg-surface text-muted",
    };
  }

  const latest = weights[weights.length - 1];
  const prev = weights[weights.length - 2];
  const deltaLatest = Number((latest - prev).toFixed(2));

  if (weights.length >= 3) {
    const prev2 = weights[weights.length - 3];
    const deltaPrev = Number((prev - prev2).toFixed(2));
    if (deltaLatest <= 0 && deltaPrev <= 0) {
      return {
        label: "Growth faltering — 2 consecutive flat/falling weights",
        toneClass: "border-[#F8B4B4] bg-[#FDECEC] text-[#B42318]",
      };
    }
  }

  if (deltaLatest > 0) {
    return {
      label: `+${deltaLatest.toFixed(2)} kg since last visit`,
      toneClass: "border-[#A7F3D0] bg-[#ECFDF5] text-[#047857]",
    };
  }

  if (deltaLatest < 0) {
    return {
      label: `${deltaLatest.toFixed(2)} kg since last visit`,
      toneClass: "border-[#FCD38D] bg-[#FEF4E6] text-[#B45309]",
    };
  }

  return {
    label: "+0.00 kg since last visit (flat)",
    toneClass: "border-[#FCD38D] bg-[#FEF4E6] text-[#B45309]",
  };
}

function xForIndex(index: number, count: number, left: number, right: number): number {
  if (count <= 1) return (left + right) / 2;
  return left + (index / (count - 1)) * (right - left);
}

function yForValue(val: number, minVal: number, maxVal: number, top: number, bottom: number): number {
  const span = maxVal - minVal;
  if (!Number.isFinite(span) || span <= 0) return (top + bottom) / 2;
  const ratio = (val - minVal) / span;
  return bottom - ratio * (bottom - top);
}

export function GrowthTrajectoryCard({ items, ageMonths }: GrowthTrajectoryCardProps) {
  const muacAllowed = ageMonths !== null && ageMonths >= 6;
  const [view, setView] = useState<MetricView>("weight");
  const activeView: MetricView = muacAllowed ? view : "weight";

  const validItems = items.filter((item) => item.quality_status === "VALID");
  const excludedCount = items.length - validItems.length;

  const sorted = [...validItems].sort((a, b) => {
    const cmp = a.measurement_date.localeCompare(b.measurement_date);
    if (cmp !== 0) return cmp;
    return (a.ingested_at ?? "").localeCompare(b.ingested_at ?? "");
  });

  const weightPoints = sorted.filter(
    (m): m is MeasurementHistoryItem & { weight_kg: number } =>
      m.weight_kg !== null && Number.isFinite(m.weight_kg),
  );
  const muacPoints = sorted.filter(
    (m): m is MeasurementHistoryItem & { muac_cm: number } =>
      m.muac_cm !== null && Number.isFinite(m.muac_cm),
  );
  const whzPoints = sorted.filter(
    (m): m is MeasurementHistoryItem & { whz: number } =>
      m.whz !== null && Number.isFinite(m.whz),
  );

  const velocity = computeVelocity(weightPoints.map((p) => p.weight_kg));

  // Main chart geometry (viewBox 320x170)
  const W = 320;
  const H = 170;
  const left = 42;
  const right = 296;
  const top = 22;
  const bottom = 138;

  const renderMainChart = () => {
    if (activeView === "weight") {
      if (weightPoints.length === 0) {
        return (
          <p className="rounded-xl border border-line bg-surface px-3 py-4 text-center text-xs text-muted">
            No weight measurements recorded yet for growth plotting.
          </p>
        );
      }

      const vals = weightPoints.map((p) => p.weight_kg);
      const rawMin = Math.min(...vals);
      const rawMax = Math.max(...vals);
      const pad = Math.max(0.5, (rawMax - rawMin) * 0.25);
      const yMin = Math.max(0, Number((rawMin - pad).toFixed(2)));
      const yMax = Number((rawMax + pad).toFixed(2));

      const coords = weightPoints.map((p, idx) => ({
        x: xForIndex(idx, weightPoints.length, left, right),
        y: yForValue(p.weight_kg, yMin, yMax, top, bottom),
        val: p.weight_kg,
        date: p.measurement_date,
        whz: p.whz,
        color: whzColor(p.whz),
      }));

      const poly = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
      const latest = coords[coords.length - 1];
      const first = coords[0];
      const midY = (top + bottom) / 2;

      return (
        <div className="flex flex-col gap-1.5">
          <svg
            viewBox={`0 0 ${W} ${H}`}
            className="h-[170px] w-full overflow-visible"
            role="img"
            aria-label="Weight trajectory chart colored by WHZ status"
          >
            {/* Neutral gridlines ONLY — no fixed WHO severity bands behind raw weight */}
            {[top, midY, bottom].map((gy) => (
              <line
                key={gy}
                x1={left}
                x2={right}
                y1={gy}
                y2={gy}
                stroke="#E5E7EB"
                strokeWidth={1}
              />
            ))}
            <text x={left - 6} y={top + 4} textAnchor="end" fontSize="10" fill="#5B6472">
              {yMax.toFixed(1)}kg
            </text>
            <text x={left - 6} y={bottom + 4} textAnchor="end" fontSize="10" fill="#5B6472">
              {yMin.toFixed(1)}kg
            </text>

            {coords.length > 1 && (
              <polyline
                fill="none"
                stroke="#475569"
                strokeWidth={2.2}
                strokeLinejoin="round"
                strokeLinecap="round"
                points={poly}
              />
            )}

            {coords.map((pt, idx) => {
              const isLatest = idx === coords.length - 1;
              return (
                <g key={`${pt.date}-${idx}`}>
                  <circle
                    cx={pt.x}
                    cy={pt.y}
                    r={isLatest ? 5.5 : 4.2}
                    fill={pt.color}
                    stroke="#FFFFFF"
                    strokeWidth={1.6}
                  >
                    <title>
                      {`${formatShortDate(pt.date)}: ${pt.val.toFixed(2)} kg${
                        pt.whz !== null ? ` (WHZ ${pt.whz.toFixed(1)})` : ""
                      }`}
                    </title>
                  </circle>
                  {isLatest && (
                    <text
                      x={Math.min(pt.x, right - 18)}
                      y={Math.max(12, pt.y - 10)}
                      textAnchor="middle"
                      fontSize="10"
                      fontWeight="700"
                      fill="#1F2937"
                    >
                      {pt.val.toFixed(2)} kg
                    </text>
                  )}
                </g>
              );
            })}

            <text x={first.x} y={H - 8} textAnchor={coords.length === 1 ? "middle" : "start"} fontSize="10" fill="#5B6472">
              {formatShortDate(first.date)}
            </text>
            {coords.length > 1 && (
              <text x={latest.x} y={H - 8} textAnchor="end" fontSize="10" fontWeight="600" fill="#1F2937">
                {formatShortDate(latest.date)}
              </text>
            )}
          </svg>

          <div className="flex flex-wrap items-center gap-3 text-[11px] text-muted">
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-[#047857]" /> Normal (WHZ ≥ -2)
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-[#D97706]" /> MAM (-3 to -2)
            </span>
            <span className="inline-flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-[#B42318]" /> SAM (&lt; -3)
            </span>
          </div>
        </div>
      );
    }

    // MUAC (cm) view (ageMonths >= 6 only)
    if (muacPoints.length === 0) {
      return (
        <p className="rounded-xl border border-line bg-surface px-3 py-4 text-center text-xs text-muted">
          No MUAC measurements recorded yet.
        </p>
      );
    }

    const vals = muacPoints.map((p) => p.muac_cm);
    const yMin = Number(Math.min(10.5, ...vals).toFixed(1));
    const yMax = Number(Math.max(14.0, ...vals).toFixed(1));

    const ySam = yForValue(11.5, yMin, yMax, top, bottom);
    const yMam = yForValue(12.5, yMin, yMax, top, bottom);

    const coords = muacPoints.map((p, idx) => ({
      x: xForIndex(idx, muacPoints.length, left, right),
      y: yForValue(p.muac_cm, yMin, yMax, top, bottom),
      val: p.muac_cm,
      date: p.measurement_date,
      color: muacColor(p.muac_cm),
    }));
    const poly = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
    const latest = coords[coords.length - 1];
    const first = coords[0];

    return (
      <div className="flex flex-col gap-1.5">
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="h-[170px] w-full overflow-visible"
          role="img"
          aria-label="MUAC trajectory chart with SAM and MAM cutoffs"
        >
          {/* Dotted MUAC clinical cutoffs (12.5 cm MAM, 11.5 cm SAM) */}
          <line
            x1={left}
            x2={right}
            y1={yMam}
            y2={yMam}
            stroke="#D97706"
            strokeWidth={1.2}
            strokeDasharray="4 3"
          />
          <text x={right} y={yMam - 3} textAnchor="end" fontSize="9.5" fontWeight="600" fill="#B45309">
            12.5 cm (MAM)
          </text>

          <line
            x1={left}
            x2={right}
            y1={ySam}
            y2={ySam}
            stroke="#B42318"
            strokeWidth={1.2}
            strokeDasharray="4 3"
          />
          <text x={right} y={ySam - 3} textAnchor="end" fontSize="9.5" fontWeight="600" fill="#B42318">
            11.5 cm (SAM)
          </text>

          <text x={left - 6} y={top + 4} textAnchor="end" fontSize="10" fill="#5B6472">
            {yMax.toFixed(1)}cm
          </text>
          <text x={left - 6} y={bottom + 4} textAnchor="end" fontSize="10" fill="#5B6472">
            {yMin.toFixed(1)}cm
          </text>

          {coords.length > 1 && (
            <polyline
              fill="none"
              stroke="#475569"
              strokeWidth={2.2}
              strokeLinejoin="round"
              strokeLinecap="round"
              points={poly}
            />
          )}

          {coords.map((pt, idx) => {
            const isLatest = idx === coords.length - 1;
            return (
              <g key={`${pt.date}-${idx}`}>
                <circle
                  cx={pt.x}
                  cy={pt.y}
                  r={isLatest ? 5.5 : 4.2}
                  fill={pt.color}
                  stroke="#FFFFFF"
                  strokeWidth={1.6}
                >
                  <title>{`${formatShortDate(pt.date)}: ${pt.val.toFixed(1)} cm`}</title>
                </circle>
                {isLatest && (
                  <text
                    x={Math.min(pt.x, right - 18)}
                    y={Math.max(12, pt.y - 10)}
                    textAnchor="middle"
                    fontSize="10"
                    fontWeight="700"
                    fill="#1F2937"
                  >
                    {pt.val.toFixed(1)} cm
                  </text>
                )}
              </g>
            );
          })}

          <text x={first.x} y={H - 8} textAnchor={coords.length === 1 ? "middle" : "start"} fontSize="10" fill="#5B6472">
            {formatShortDate(first.date)}
          </text>
          {coords.length > 1 && (
            <text x={latest.x} y={H - 8} textAnchor="end" fontSize="10" fontWeight="600" fill="#1F2937">
              {formatShortDate(latest.date)}
            </text>
          )}
        </svg>
      </div>
    );
  };

  const renderWhzMiniStrip = () => {
    if (whzPoints.length === 0) return null;

    const vals = whzPoints.map((p) => p.whz);
    const zMin = Number(Math.min(-3.6, ...vals).toFixed(1));
    const zMax = Number(Math.max(0.5, ...vals).toFixed(1));
    const zTop = 10;
    const zBottom = 64;
    const zLeft = 42;
    const zRight = 278;

    const yMam = yForValue(-2.0, zMin, zMax, zTop, zBottom);
    const ySam = yForValue(-3.0, zMin, zMax, zTop, zBottom);

    const coords = whzPoints.map((p, idx) => ({
      x: xForIndex(idx, whzPoints.length, zLeft, zRight),
      y: yForValue(p.whz, zMin, zMax, zTop, zBottom),
      val: p.whz,
      date: p.measurement_date,
      color: whzColor(p.whz),
    }));
    const poly = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
    const stripText = whzPoints
      .slice(-5)
      .map((p) => p.whz.toFixed(1))
      .join(" → ");

    return (
      <div className="rounded-xl border border-line bg-surface/70 px-3 py-2">
        <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
          <span className="text-[11px] font-bold text-ink">WHZ / WLZ Z-Score Trend</span>
          <span className="font-mono text-[11px] font-semibold text-ink">{stripText}</span>
        </div>
        <svg
          viewBox="0 0 320 74"
          className="h-[74px] w-full overflow-visible"
          role="img"
          aria-label="WHZ z-score sparkline with -2 SD and -3 SD cutoffs"
        >
          <line
            x1={zLeft}
            x2={zRight}
            y1={yMam}
            y2={yMam}
            stroke="#D97706"
            strokeWidth={1}
            strokeDasharray="3 3"
          />
          <text x={zRight + 4} y={yMam + 3} fontSize="9" fontWeight="600" fill="#B45309">
            -2 SD
          </text>

          <line
            x1={zLeft}
            x2={zRight}
            y1={ySam}
            y2={ySam}
            stroke="#B42318"
            strokeWidth={1}
            strokeDasharray="3 3"
          />
          <text x={zRight + 4} y={ySam + 3} fontSize="9" fontWeight="600" fill="#B42318">
            -3 SD
          </text>

          <text x={zLeft - 6} y={zTop + 4} textAnchor="end" fontSize="9" fill="#5B6472">
            {zMax.toFixed(1)}
          </text>
          <text x={zLeft - 6} y={zBottom + 2} textAnchor="end" fontSize="9" fill="#5B6472">
            {zMin.toFixed(1)}
          </text>

          {coords.length > 1 && (
            <polyline
              fill="none"
              stroke="#0B7F8A"
              strokeWidth={1.8}
              strokeLinejoin="round"
              strokeLinecap="round"
              points={poly}
            />
          )}

          {coords.map((pt, idx) => (
            <circle
              key={`${pt.date}-z-${idx}`}
              cx={pt.x}
              cy={pt.y}
              r={idx === coords.length - 1 ? 4.2 : 3.2}
              fill={pt.color}
              stroke="#FFFFFF"
              strokeWidth={1.2}
            >
              <title>{`${formatShortDate(pt.date)}: WHZ ${pt.val.toFixed(2)}`}</title>
            </circle>
          ))}
        </svg>
      </div>
    );
  };

  return (
    <div className="mb-4 flex flex-col gap-2.5 border-b border-line pb-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span
          className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-bold ${velocity.toneClass}`}
        >
          {velocity.label}
        </span>

        {!muacAllowed ? (
          <span className="rounded-full border border-line bg-surface px-2.5 py-0.5 text-[11px] font-semibold text-muted">
            MUAC starts at 6 months
          </span>
        ) : (
          <div
            className="inline-flex rounded-lg border border-line bg-surface p-0.5"
            role="group"
            aria-label="Growth metric toggle"
          >
            <button
              type="button"
              aria-pressed={activeView === "weight"}
              onClick={() => setView("weight")}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-colors ${
                activeView === "weight" ? "bg-[#0B7F8A] text-white" : "text-muted hover:text-ink"
              }`}
            >
              Weight (kg)
            </button>
            <button
              type="button"
              aria-pressed={activeView === "muac"}
              onClick={() => setView("muac")}
              className={`rounded-md px-2.5 py-1 text-xs font-semibold transition-colors ${
                activeView === "muac" ? "bg-[#0B7F8A] text-white" : "text-muted hover:text-ink"
              }`}
            >
              MUAC (cm)
            </button>
          </div>
        )}
      </div>

      {renderMainChart()}
      {renderWhzMiniStrip()}
      {excludedCount > 0 && (
        <p className="text-[11px] font-semibold text-amber-700">
          {excludedCount} flagged measurement{excludedCount > 1 ? "s" : ""} excluded from growth trend.
        </p>
      )}
    </div>
  );
}
