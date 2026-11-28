import type {
  CaseListResponse,
  HandoverKpiResponse,
  MeasurementListResponse,
} from "../../../api/types";

export interface WorkSummary {
  urgent: number;
  followUps: number;
  sam: number;
  measured: number;
  verified: number;
  pending: number;
}

/** Counts shown on the dashboard. `month` is "YYYY-MM". Closed cases are never counted. */
export function summarizeWork(
  cases: CaseListResponse,
  kpi: HandoverKpiResponse,
  measurements: MeasurementListResponse,
  month: string,
): WorkSummary {
  const open = cases.items.filter((item) => !item.status.startsWith("CLOSED_"));
  const measuredChildren = new Set(
    measurements.items
      .filter((item) => item.measurement_date.startsWith(month))
      .map((item) => item.pseudonym_id),
  );
  return {
    urgent: open.filter((item) => item.is_express_lane).length,
    followUps: open.filter((item) =>
      ["PENDING_REMEASURE", "IN_FOLLOWUP", "POST_DISCHARGE_FOLLOWUP"].includes(item.status),
    ).length,
    sam: open.filter((item) => item.tier1_primary_flag.startsWith("SAM_")).length,
    measured: measuredChildren.size,
    verified: kpi.verified_deliveries,
    // Waiting hand-overs stay separate: only confirmed deliveries count as delivered.
    pending: kpi.pending_ack,
  };
}
