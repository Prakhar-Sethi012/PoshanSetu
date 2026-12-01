import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../../api/client";
import type { AuditVerifyResult, DistrictSummaryKPI, NdgfpExportResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Notice, Row } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, MockBadge, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useDateText } from "../../frontline/ChildPages";
import { MenuRow, OfficerScreen, Tile } from "../shared";

export function DpoHome() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const dateText = useDateText();
  const [result, reload] = useLoad(user_id, () =>
    apiClient.get<DistrictSummaryKPI>("/api/v1/analytics/district-summary"),
  );
  return (
    <OfficerScreen title={t("app_name")}>
      <LoadView result={result} reload={reload}>
        {(data) => (
          <>
            <SectionTitle right={<MockBadge />}>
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

export function RecordsPage() {
  const { t } = useTranslation("common");
  const { user_id } = usePrincipal();
  const check = useSubmit();
  const save = useSubmit();
  const [audit, setAudit] = useState<AuditVerifyResult | null>(null);
  const [result, reload] = useLoad(user_id, () => apiClient.get<NdgfpExportResponse>(`${EXPORT}?format=json`));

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
          <MockBadge />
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

      <SectionTitle right={<MockBadge />}>{t("records.open")}</SectionTitle>
      <p className="text-muted">{t("records.open_sub")}</p>
      <LoadView result={result} reload={reload}>
        {(data) => (
          <>
            {data.rows.length === 0 && <p className="card p-4">{t("consent.nothing")}</p>}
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
