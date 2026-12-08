import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { API_MODE, ApiError, apiClient } from "../../../api/client";
import type {
  CaseDetail,
  CaseVerifyArrivalResponse,
} from "../../../api/types";
import { newEventId } from "../../../core/outbox";
import { QrInput } from "../../../core/ui/capture";
import { Notice, Tag } from "../../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../../frontline/ChildPages";
import { caseIdFromSlip } from "../shared";
import { markArrivalVerified } from "./verified";

export default function DoctorScanPage() {
  const { t } = useTranslation("common");
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const dateText = useDateText();
  const submit = useSubmit();

  const hintedCase = params.get("case");
  // One box for both: a scanned slip, or the 8-character code typed with "Type code".
  const [slip, setSlip] = useState("");
  const [transitionKey] = useState(newEventId);
  const [verified, setVerified] = useState<CaseVerifyArrivalResponse | null>(null);

  const resolveCaseBySig8 = async (sig8: string): Promise<string | null> => {
    try {
      const matched = await apiClient.get<CaseDetail>(
        `/api/v1/cases/by-referral-code/${encodeURIComponent(sig8)}`,
      );
      return matched.case_id;
    } catch {
      return hintedCase;
    }
  };

  const verify = () => {
    const entered = slip.trim();
    const typed = /^[0-9A-Fa-f]{8}$/.test(entered) ? entered.toUpperCase() : "";
    const rawSlip = typed ? "" : entered;

    const parsedCase = rawSlip ? caseIdFromSlip(rawSlip) : null;
    if (!entered) return submit.setErrorKey("slip_code");
    if (rawSlip && !parsedCase) return submit.setErrorKey("slip");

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
        markArrivalVerified(arrival.case_id);
        setVerified(arrival);
        toast(t("doctor.arrived_at_phc"));
        navigate(`/doctor/triage/${encodeURIComponent(arrival.case_id)}`, {
          state: { justVerifiedArrival: arrival },
        });
      } catch (err) {
        // Only treat 409 as "already arrived" when the backend indicates ALREADY_ARRIVED.
        if (err instanceof ApiError && err.status === 409) {
          const detailStr = typeof err.detail === "string" ? err.detail.toLowerCase() : "";
          if (err.code === "ALREADY_ARRIVED" || detailStr.includes("already")) {
            markArrivalVerified(targetCaseId);
            toast(t("doctor.arrived_at_phc"));
            navigate(`/doctor/triage/${encodeURIComponent(targetCaseId)}`);
            return;
          }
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

            {API_MODE === "mock" && !slip && (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="rounded-full border border-line bg-canvas px-3 py-1 text-xs font-bold text-ink"
                  onClick={() => setSlip("A1B2C3D4")}
                >
                  Aarav Madavi: A1B2C3D4
                </button>
                <button
                  type="button"
                  className="rounded-full border border-line bg-canvas px-3 py-1 text-xs font-bold text-ink"
                  onClick={() => setSlip("C9D8E7F6")}
                >
                  No-Consent Slip: C9D8E7F6
                </button>
              </div>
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
