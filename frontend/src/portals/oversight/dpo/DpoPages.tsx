import { useEffect, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { ApiError, apiClient } from "../../../api/client";
import {
  createSecurityIncident,
  getAccountabilityKpis,
  getSystemValidationReport,
  listSecurityIncidents,
  updateSecurityIncident,
} from "../../../api/phase4Client";
import type {
  SecurityIncidentCreateInput,
  SecurityIncidentItem,
  SecurityIncidentUpdateInput,
  SecurityIncidentsResponse,
  SystemValidationReportResponse,
} from "../../../api/phase4Types";
import type { AuditVerifyResult, DistrictSummaryKPI, NdgfpExportResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Notice, Row } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, SectionTitle, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useDateText } from "../../frontline/ChildPages";
import { MenuRow, OfficerScreen, Tile } from "../shared";

export function DpoHome() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const [result, reload] = useLoad(user_id, async () => {
    const [summary, accountability] = await Promise.all([
      apiClient.get<DistrictSummaryKPI>("/api/v1/analytics/district-summary"),
      getAccountabilityKpis(30),
    ]);
    return { summary, accountability };
  });
  return (
    <OfficerScreen title={t("app_name")}>
      <LoadView result={result} reload={reload}>
        {({ summary: data, accountability }) => (
          <>
            <section className="card flex flex-col gap-3 p-4">
              <h2 className="font-bold">Accountability KPIs · {accountability.window_days}d</h2>
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">Alert Ack Rate</p>
                  <p className="text-xl font-bold">{accountability.ack_rate_pct}%</p>
                  <p className="text-xs text-muted">
                    {accountability.acknowledged_count} / {accountability.total_cases}
                  </p>
                </div>
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">Time to Action</p>
                  <p className="text-xl font-bold">{accountability.median_time_to_action_hours}h</p>
                  <p className="text-xs text-muted">
                    avg {accountability.avg_time_to_action_hours}h
                  </p>
                </div>
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">Referral Arrival</p>
                  <p className="text-xl font-bold">{accountability.referral_arrival_rate_pct}%</p>
                  <p className="text-xs text-muted">
                    {accountability.arrivals_verified} / {accountability.referred_total}
                  </p>
                </div>
                <div className="rounded-xl border border-line bg-surface p-3">
                  <p className="text-xs font-semibold text-muted">SLA Compliance</p>
                  <p className="text-xl font-bold">{accountability.sla_escalation_compliance_pct}%</p>
                  <p className="text-xs text-muted">
                    {accountability.overdue_unacted_count} overdue
                  </p>
                </div>
              </div>
            </section>
            <SectionTitle>
              {data.district_id} · {dateText(data.computed_at)}
            </SectionTitle>
            <div className="grid grid-cols-2 gap-2">
              <Tile value={data.total_children} label={t("district.children")} />
              <Tile value={data.express_lane_count} label={t("work.tab_urgent")} tone="danger" />
              <Tile value={data.sam_count} label={t("flag.SAM_UNCOMPLICATED")} tone="danger" />
              <Tile value={data.mam_count} label={t("flag.MAM")} tone="warn" />
            </div>
            <section className="card px-4 py-1">
              <Row label={t("district.wasting")} value={`${data.wasting_pct}%`} />
              <Row label={t("district.severe")} value={`${data.severe_wasting_pct}%`} />
              <Row label={t("district.small")} value={data.lbw_watchlist_count} />
              <Row label={t("flag.PW_SEVERE_ANAEMIA")} value={data.pw_severe_anaemia_count} />
              <Row
                label={t("district.measured")}
                value={`${data.valid_measurements} / ${data.total_measurements}`}
              />
              <Row label={t("quality.title")} value={Math.round(data.mean_awc_quality_score)} />
              <Row label={t("quality.scale")} value={data.scale_drift_alerts} />
            </section>
          </>
        )}
      </LoadView>
      <MenuRow to="/quality" icon="scale" label={t("quality.title")} />
      <MenuRow to="/stock" icon="list" label={t("stock.title")} />
      <MenuRow to="/records" icon="shield" label={t("records.title")} />
    </OfficerScreen>
  );
}

const EXPORT = "/api/v1/governance/ndgfp-export";

export function LegacyRecordsPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const check = useSubmit();
  const save = useSubmit();
  const [audit, setAudit] = useState<AuditVerifyResult | null>(null);
  const [validation, setValidation] = useState<SystemValidationReportResponse | null>(null);
  const [result, reload] = useLoad(user_id, () => apiClient.get<NdgfpExportResponse>(`${EXPORT}?format=json`));

  useEffect(() => {
    void getSystemValidationReport().then(setValidation).catch(() => setValidation(null));
  }, []);

  const verify = () =>
    check.run(async () => {
      setAudit(await apiClient.get<AuditVerifyResult>("/api/v1/audit/verify"));
    });

  const download = () =>
    save.run(async () => {
      const csv = await apiClient.downloadCsv(`${EXPORT}?format=csv`);
      const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
      const link = document.createElement("a");
      link.href = url;
      link.download = "poshansetu_open_data.csv";
      link.click();
      // Some phones start the download after the click returns.
      window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
    });

  return (
    <OfficerScreen title={t("records.title")} backTo="/home">
      <section className="card flex flex-col gap-3 p-4">
        <div className="flex items-center justify-between">
          <h2 className="font-bold">{t("records.safe")}</h2>
        </div>
        <p className="text-muted">{t("records.safe_sub")}</p>
        {audit && (
          <>
            <Notice tone={audit.verified ? "ok" : "danger"} icon={audit.verified ? "check" : "warning"}>
              {t(audit.verified ? "records.ok" : "records.changed")}
            </Notice>
            <Row label={t("records.checked")} value={audit.records_checked} />
            {audit.tampered_at_seq !== null && <Row label={t("records.at")} value={audit.tampered_at_seq} />}
          </>
        )}
        <FieldError id="audit-error">{check.error}</FieldError>
        <button type="button" className="btn-primary" disabled={check.busy} onClick={() => void verify()}>
          <Icon name="shield" />
          {t(check.busy ? "ui.loading" : "ui.check")}
        </button>
      </section>

      {validation && (
        <section className="card flex flex-col gap-3 p-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="font-bold">System Validation (Ground-Truth Benchmark)</h2>
            {validation.generated_at && (
              <span className="text-xs text-muted">{dateText(validation.generated_at)}</span>
            )}
          </div>
          {!validation.available ? (
            <p className="text-sm text-muted">
              {validation.detail ?? "Benchmark report not generated yet."}
            </p>
          ) : (
            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-xl border border-line bg-surface p-2">
                <p className="text-xs text-muted">Sensitivity</p>
                <p className="font-bold">{validation.clinical_early_warning?.risk_sensitivity_pct ?? 0}%</p>
              </div>
              <div className="rounded-xl border border-line bg-surface p-2">
                <p className="text-xs text-muted">False Positive Rate</p>
                <p className="font-bold">{validation.clinical_early_warning?.false_positive_rate_pct ?? 0}%</p>
              </div>
              <div className="rounded-xl border border-line bg-surface p-2">
                <p className="text-xs text-muted">Splink Precision</p>
                <p className="font-bold">{validation.deduplication?.duplicate_precision_pct ?? 0}%</p>
              </div>
              <div className="rounded-xl border border-line bg-surface p-2">
                <p className="text-xs text-muted">Avg Lead Time</p>
                <p className="font-bold">{validation.clinical_early_warning?.avg_early_warning_lead_time_days ?? 0} d</p>
              </div>
              <div className="rounded-xl border border-line bg-surface p-2">
                <p className="text-xs text-muted">Valid Ingestion</p>
                <p className="font-bold">{validation.ingestion?.valid_ingestion_rate_pct ?? 0}%</p>
              </div>
              <div className="rounded-xl border border-line bg-surface p-2">
                <p className="text-xs text-muted">P95 Alert Latency</p>
                <p className="font-bold">{validation.clinical_early_warning?.p95_alert_latency_ms ?? 0} ms</p>
              </div>
            </div>
          )}
        </section>
      )}

      <SectionTitle icon="shield">{t("records.open")}</SectionTitle>
      <p className="text-muted">{t("records.open_sub")}</p>
      <LoadView result={result} reload={reload}>
        {(data) => (
          <>
            {data.rows.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
            {data.rows.slice(0, 50).map((row) => (
              <article key={`${row.sector_id}:${row.village_lgd_code}`} className="card p-4">
                <p className="font-bold">
                  {row.block_id} · {row.village_lgd_code}
                </p>
                {/* Small counts come as "<5" and are shown as they are. */}
                <Row label={t("district.people")} value={row.total_beneficiaries} />
                <Row label={t("person.cases")} value={row.active_cases} />
                <Row label={t("flag.SAM_UNCOMPLICATED")} value={row.sam_cases} />
                <Row label={t("flag.MAM")} value={row.mam_cases} />
                <Row label={t("district.well")} value={row.recovered_cases} />
              </article>
            ))}
            <FieldError id="csv-error">{save.error}</FieldError>
            <button type="button" className="btn-outline" disabled={save.busy} onClick={() => void download()}>
              <Icon name="download" />
              {t("records.download")}
            </button>
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}

const EXPORTS_FROZEN_MESSAGE = "District exports are frozen due to an open security/tamper incident";
const INCIDENT_TYPES: SecurityIncidentItem["incident_type"][] = [
  "AUDIT_HASH_TAMPER",
  "UNAUTHORIZED_ACCESS",
  "DATA_INTEGRITY",
];
const INCIDENT_STATUSES: SecurityIncidentItem["status"][] = [
  "OPEN",
  "INVESTIGATING",
  "RESOLVED",
];

export function RecordsPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const check = useSubmit();
  const save = useSubmit();
  const [audit, setAudit] = useState<AuditVerifyResult | null>(null);
  const [highlightedIncident, setHighlightedIncident] = useState<string | null>(null);
  const [incidentType, setIncidentType] = useState<SecurityIncidentCreateInput["incident_type"]>("DATA_INTEGRITY");
  const [incidentNotes, setIncidentNotes] = useState("");
  const [incidentSeverity, setIncidentSeverity] = useState("HIGH");
  const [incidentError, setIncidentError] = useState("");
  const [exportError, setExportError] = useState("");
  const [creating, setCreating] = useState(false);
  const [incidentEdits, setIncidentEdits] = useState<Record<string, {
    status: SecurityIncidentItem["status"];
    exports_frozen: boolean;
    resolution_notes: string;
  }>>({});

  const [result, reload] = useLoad(user_id, async () => {
    const incidents = await listSecurityIncidents();
    let exportData: NdgfpExportResponse | null = null;
    if (!incidents.exports_frozen) {
      try {
        exportData = await apiClient.get<NdgfpExportResponse>(`${EXPORT}?format=json`);
        setExportError("");
      } catch (error) {
        if (error instanceof ApiError && error.status === 423) {
          setExportError(EXPORTS_FROZEN_MESSAGE);
        } else {
          throw error;
        }
      }
    }
    return { incidents, exportData };
  });

  const verify = () =>
    check.run(async () => {
      const verification = await apiClient.get<AuditVerifyResult & { incident_id?: string | null }>(
        "/api/v1/audit/verify",
      );
      setAudit(verification);
      if (!verification.verified || verification.incident_id) {
        const refreshed = await listSecurityIncidents();
        setHighlightedIncident(
          verification.incident_id ?? refreshed.incidents[0]?.incident_id ?? null,
        );
        await reload();
      }
    });

  const download = (frozen: boolean) =>
    save.run(async () => {
      setExportError("");
      if (frozen) {
        setExportError(EXPORTS_FROZEN_MESSAGE);
        throw new ApiError(423, { code: "EXPORTS_FROZEN" }, EXPORT, {
          code: "EXPORTS_FROZEN",
          message: EXPORTS_FROZEN_MESSAGE,
        });
      }
      try {
        const csv = await apiClient.downloadCsv(`${EXPORT}?format=csv`);
        const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
        const link = document.createElement("a");
        link.href = url;
        link.download = "poshansetu_open_data.csv";
        link.click();
        window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
      } catch (error) {
        if (error instanceof ApiError && error.status === 423) {
          setExportError(EXPORTS_FROZEN_MESSAGE);
          await reload();
          return;
        }
        throw error;
      }
    });

  const addIncident = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCreating(true);
    setIncidentError("");
    try {
      const created = await createSecurityIncident({
        incident_type: incidentType,
        severity: incidentSeverity.trim() || "HIGH",
        exports_frozen: false,
        notes: incidentNotes.trim() || undefined,
      });
      setIncidentNotes("");
      setHighlightedIncident(created.incident_id);
      await reload();
    } catch (error) {
      setIncidentError(error instanceof Error ? error.message : "Could not log the incident.");
    } finally {
      setCreating(false);
    }
  };

  const saveIncident = async (
    incident: SecurityIncidentItem,
    changes: SecurityIncidentUpdateInput,
  ) => {
    setIncidentError("");
    try {
      await updateSecurityIncident(incident.incident_id, changes);
      await reload();
    } catch (error) {
      setIncidentError(error instanceof Error ? error.message : "Could not update the incident.");
    }
  };

  return (
    <OfficerScreen title={t("records.title")} backTo="/home">
      <LoadView result={result} reload={reload}>
        {({ incidents, exportData }: { incidents: SecurityIncidentsResponse; exportData: NdgfpExportResponse | null }) => (
          <>
            {incidents.exports_frozen && (
              <Notice tone="danger" icon="warning">{EXPORTS_FROZEN_MESSAGE}</Notice>
            )}
            {exportError && <Notice tone="danger" icon="warning">{exportError}</Notice>}
            <section className="card flex flex-col gap-3 p-4">
              <div className="flex items-center justify-between">
                <h2 className="font-bold">{t("records.safe")}</h2>
                <span className="text-sm text-muted">{t("records.safe_sub")}</span>
              </div>
              {audit && (
                <>
                  <Notice tone={audit.verified ? "ok" : "danger"} icon={audit.verified ? "check" : "warning"}>
                    {t(audit.verified ? "records.ok" : "records.changed")}
                  </Notice>
                  <Row label={t("records.checked")} value={audit.records_checked} />
                  {audit.tampered_at_seq !== null && <Row label={t("records.at")} value={audit.tampered_at_seq} />}
                  {highlightedIncident && <p className="rounded-lg bg-red-50 p-2 text-sm font-bold text-red-800">Incident highlighted: {highlightedIncident}</p>}
                </>
              )}
              <FieldError id="audit-error">{check.error}</FieldError>
              <button type="button" className="btn-primary" disabled={check.busy} onClick={() => void verify()}>
                <Icon name="shield" /> {t(check.busy ? "ui.loading" : "ui.check")}
              </button>
            </section>

            <section className="card my-4 flex flex-col gap-3 p-4">
              <h2 className="font-bold">Log a security incident</h2>
              <form className="flex flex-col gap-3" onSubmit={(event) => void addIncident(event)}>
                <label className="text-sm font-semibold">Incident type
                  <select className="mt-1 w-full rounded-lg border border-line bg-card p-3" value={incidentType}
                    onChange={(event) => setIncidentType(event.currentTarget.value as SecurityIncidentCreateInput["incident_type"])}>
                    {INCIDENT_TYPES.map((type) => <option key={type} value={type}>{type}</option>)}
                  </select>
                </label>
                <label className="text-sm font-semibold">Severity
                  <input className="mt-1 w-full rounded-lg border border-line bg-card p-3" value={incidentSeverity}
                    onChange={(event) => setIncidentSeverity(event.currentTarget.value)} />
                </label>
                <label className="text-sm font-semibold">Notes
                  <textarea className="mt-1 w-full rounded-lg border border-line bg-card p-3" rows={3} value={incidentNotes}
                    onChange={(event) => setIncidentNotes(event.currentTarget.value)} />
                </label>
                {incidentError && <p role="alert" className="text-sm text-red-700">{incidentError}</p>}
                <button className="btn-primary" disabled={creating}>{creating ? "Saving…" : "Log incident"}</button>
              </form>
            </section>

            <section className="my-4 space-y-3">
              <h2 className="font-bold">Security & tamper incidents ({incidents.incidents.length})</h2>
              {incidents.incidents.map((incident) => {
                const draft = incidentEdits[incident.incident_id] ?? {
                  status: incident.status,
                  exports_frozen: incident.exports_frozen,
                  resolution_notes: incident.resolution_notes ?? "",
                };
                const highlighted = highlightedIncident === incident.incident_id;
                return (
                  <article key={incident.incident_id} className={`card space-y-3 p-4 ${highlighted ? "border-2 border-red-600" : ""}`}>
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <h3 className="font-bold">{incident.incident_type} · {incident.severity}</h3>
                        <p className="text-sm text-muted">{incident.incident_id} · {new Date(incident.created_at).toLocaleString()}</p>
                      </div>
                      <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-bold">{incident.status}</span>
                    </div>
                    <p className="text-sm">{incident.notes ?? "No incident notes."}</p>
                    <label className="block text-sm font-semibold">Status
                      <select className="mt-1 w-full rounded-lg border border-line bg-card p-3" value={draft.status}
                        onChange={(event) => setIncidentEdits({
                          ...incidentEdits,
                          [incident.incident_id]: { ...draft, status: event.currentTarget.value as SecurityIncidentItem["status"] },
                        })}>
                        {INCIDENT_STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
                      </select>
                    </label>
                    <label className="flex items-center gap-2 text-sm font-semibold">
                      <input type="checkbox" checked={draft.exports_frozen}
                        onChange={(event) => setIncidentEdits({
                          ...incidentEdits,
                          [incident.incident_id]: { ...draft, exports_frozen: event.currentTarget.checked },
                        })} />
                      Freeze district exports
                    </label>
                    <label className="block text-sm font-semibold">Resolution notes
                      <textarea className="mt-1 w-full rounded-lg border border-line bg-card p-3" rows={2} value={draft.resolution_notes}
                        onChange={(event) => setIncidentEdits({
                          ...incidentEdits,
                          [incident.incident_id]: { ...draft, resolution_notes: event.currentTarget.value },
                        })} />
                    </label>
                    <button type="button" className="btn-outline" onClick={() => void saveIncident(incident, {
                      status: draft.status,
                      exports_frozen: draft.exports_frozen,
                      resolution_notes: draft.resolution_notes || null,
                    })}>Save incident update</button>
                  </article>
                );
              })}
              {incidents.incidents.length === 0 && <Empty>No security incidents have been logged.</Empty>}
            </section>

            <SectionTitle icon="shield">{t("records.open")}</SectionTitle>
            <p className="text-muted">{t("records.open_sub")}</p>
            {exportData ? (
              <>
                {exportData.rows.length === 0 && <Empty>{t("consent.nothing")}</Empty>}
                {exportData.rows.slice(0, 50).map((row) => (
                  <article key={`${row.sector_id}:${row.village_lgd_code}`} className="card p-4">
                    <p className="font-bold">{row.block_id} · {row.village_lgd_code}</p>
                    <Row label={t("district.people")} value={row.total_beneficiaries} />
                    <Row label={t("person.cases")} value={row.active_cases} />
                    <Row label={t("flag.SAM_UNCOMPLICATED")} value={row.sam_cases} />
                    <Row label={t("flag.MAM")} value={row.mam_cases} />
                    <Row label={t("district.well")} value={row.recovered_cases} />
                  </article>
                ))}
              </>
            ) : (
              <p className="card p-4 text-sm text-muted">District export rows are unavailable while exports are frozen.</p>
            )}
            <FieldError id="csv-error">{save.error}</FieldError>
            <button type="button" className="btn-outline" disabled={save.busy || incidents.exports_frozen}
              onClick={() => void download(incidents.exports_frozen)}>
              <Icon name="download" /> {t("records.download")}
            </button>
          </>
        )}
      </LoadView>
    </OfficerScreen>
  );
}
