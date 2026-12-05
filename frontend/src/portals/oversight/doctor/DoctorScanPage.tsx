import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ApiError, apiClient } from "../../../api/client";
import type {
  CaseListResponse,
  CaseReferralQrResponse,
  CaseVerifyArrivalResponse,
  PhcInboxResponse,
} from "../../../api/types";
import { newEventId } from "../../../core/outbox";
import { QrInput } from "../../../core/ui/capture";
import { Notice, Tag, TextField } from "../../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../../frontline/ChildPages";
import { caseIdFromSlip } from "../shared";

export default function DoctorScanPage() {
  const { t } = useTranslation("common");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const dateText = useDateText();
  const submit = useSubmit();

  const hintedCase = params.get("case");
  const [slip, setSlip] = useState("");
  const [shortCode, setShortCode] = useState("");
  const [transitionKey] = useState(newEventId);
  const [verified, setVerified] = useState<CaseVerifyArrivalResponse | null>(null);

  const resolveCaseBySig8 = async (sig8: string): Promise<string | null> => {
    const [casesRes, inboxRes] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200").catch(() => ({
        items: [],
        total: 0,
        limit: 50,
        offset: 0,
      })),
      apiClient.get<PhcInboxResponse>("/api/v1/phc/inbox").catch(() => ({
        express_lane: [],
        same_day_overflow: [],
        routine_referrals: [],
        shadow_alerts_count: 0,
        daily_cap_used: 0,
        daily_cap_limit: 5,
        batch_triage_active: false,
      })),
    ]);

    const candidateIds = new Set<string>();
    if (hintedCase) candidateIds.add(hintedCase);
    for (const c of casesRes.items) candidateIds.add(c.case_id);
    for (const item of [
      ...inboxRes.express_lane,
      ...inboxRes.same_day_overflow,
      ...inboxRes.routine_referrals,
    ]) {
      candidateIds.add(item.case_id);
    }

    const qrs = await Promise.all(
      Array.from(candidateIds).map(async (cid) => {
        const res = await apiClient
          .get<CaseReferralQrResponse>(`/api/v1/cases/${encodeURIComponent(cid)}/referral-qr`)
          .catch(() => null);
        return res;
      }),
    );

    const match = qrs.find((q) => q && q.qr_sig8.toUpperCase() === sig8.toUpperCase());
    return match ? match.case_id : hintedCase;
  };

  const verify = (overrideCode?: string) => {
    const rawSlip = slip.trim();
    const typed = (overrideCode ?? shortCode).trim().toUpperCase();

    const parsedCase = rawSlip ? caseIdFromSlip(rawSlip) : null;
    if (rawSlip && !parsedCase) return submit.setErrorKey("slip");
    if (!rawSlip && !/^[0-9A-F]{8}$/.test(typed)) return submit.setErrorKey("slip_code");

    void submit.run(async () => {
      const targetCaseId = parsedCase ?? (await resolveCaseBySig8(typed));
      if (!targetCaseId) return submit.setErrorKey("not_found");

      try {
        const arrival = await apiClient.post<CaseVerifyArrivalResponse>(
          `/api/v1/cases/${encodeURIComponent(targetCaseId)}/verify-arrival`,
          {
            ...(rawSlip ? { qr_payload: rawSlip } : { sig8: typed }),
            transition_key: transitionKey,
          },
        );
        setVerified(arrival);
        toast(t("doctor.arrived_at_phc"));
        navigate(`/doctor/triage/${encodeURIComponent(arrival.case_id)}`, {
          state: { justVerifiedArrival: arrival },
        });
      } catch (err) {
        // If this slip was already marked arrived earlier, allow Doctor straight into Clinical Triage.
        if (err instanceof ApiError && err.status === 409) {
          toast(t("doctor.arrived_at_phc"));
          navigate(`/doctor/triage/${encodeURIComponent(targetCaseId)}`);
          return;
        }
        throw err;
      }
    });
  };

  return (
    <Screen nav>
      <Header title={t("doctor.scan_page_title")} backTo="/doctor/inbox" action={<LanguageSelect />} />
      <Main>
        {verified ? (
          <>
            <Notice tone="ok" icon="check">
              {t("doctor.arrived_at_phc")}
            </Notice>
            <section className="card flex flex-col gap-2 p-4">
              <p className="font-bold">
                {verified.case_id} · {verified.pseudonym_id}
              </p>
              <p className="text-sm text-muted">
                {dateText(verified.arrival_verified_at)} · {verified.arrival_latency_hours.toFixed(1)}h
              </p>
              <Tag tone="ok">{t("doctor.arrived_at_phc")}</Tag>
            </section>
            <Link
              to={`/doctor/triage/${encodeURIComponent(verified.case_id)}`}
              className="btn-primary"
            >
              {t("doctor.open_triage")}
            </Link>
          </>
        ) : (
          <>
            <Notice tone="grey" icon="qr">
              {t("doctor.scan_sub")}
            </Notice>

            <QrInput kind="R" label={t("referral.title")} value={slip} onChange={setSlip} />

            {!slip && (
              <section className="card flex flex-col gap-3 p-4">
                <TextField
                  label={t("doctor.enter_short_code")}
                  placeholder="A1B2C3D4"
                  autoCapitalize="characters"
                  maxLength={8}
                  value={shortCode}
                  onChange={(e) => setShortCode(e.target.value.toUpperCase())}
                />
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="rounded-full border border-line bg-canvas px-3 py-1 text-xs font-bold text-ink"
                    onClick={() => setShortCode("A1B2C3D4")}
                  >
                    Aarav Madavi: A1B2C3D4
                  </button>
                  <button
                    type="button"
                    className="rounded-full border border-line bg-canvas px-3 py-1 text-xs font-bold text-ink"
                    onClick={() => setShortCode("C9D8E7F6")}
                  >
                    No-Consent Slip: C9D8E7F6
                  </button>
                </div>
              </section>
            )}

            <FieldError id="doctor-scan-err">{submit.error}</FieldError>
            <button
              type="button"
              className="btn-primary"
              disabled={submit.busy}
              onClick={() => verify()}
            >
              {t(submit.busy ? "ui.loading" : "doctor.verify_open_triage")}
            </button>
          </>
        )}
      </Main>
    </Screen>
  );
}
