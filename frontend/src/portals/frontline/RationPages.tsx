import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { apiClient, ApiError } from "../../api/client";
import type {
  CaseListResponse,
  HandoverEvent,
  HandoverInitiateResponse,
  HandoverListResponse,
  HandoverStatus,
  NoQrReason,
  QrChildCardSignResponse,
} from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { saveEvent } from "../../core/outbox";
import { useSettings } from "../../core/settings/SettingsContext";
import { readJson, removeKey, scopedKey, writeJson } from "../../core/storage";
import { QrImage, QrInput, SignaturePad, downloadQrPdf, speak } from "../../core/ui/capture";
import { Notice, Tag, TextField, type Tone } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../core/ui/layout";
import { HoldButton } from "../../core/ui/proof";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { namesOf } from "./people";
import { useToast } from "../../core/ui/Toast";
import { isTranslated } from "../../i18n/languages";
import { useDateText } from "./ChildPages";
import { ageInMonths, toDateKey } from "./aww/dates";

export const TONE: Record<HandoverStatus, Tone> = {
  PENDING_BENEFICIARY_ACK: "warn",
  PENDING_SYNC: "grey",
  VERIFIED_COMPLETED: "ok",
  FALLBACK_COMPLETED: "ok",
  FLAGGED_FOR_REVIEW: "danger",
  REJECTED: "danger",
  VERIFIED_BY_ASHA_COSIGN: "ok",
  DISPUTED: "danger",
  EXPIRED_UNCONFIRMED: "grey",
};

/** Receipt done (by the family, or independently by ASHA), whatever the review state. */
const RECEIVED: HandoverStatus[] = ["VERIFIED_COMPLETED", "FALLBACK_COMPLETED", "FLAGGED_FOR_REVIEW", "VERIFIED_BY_ASHA_COSIGN"];

/** "Does the child have their QR card?" answered by holding Yes or No, so a stray tap cannot choose. */
function QrChoice({ value, onChange }: { value: "yes" | "no" | null; onChange: (value: "yes" | "no") => void }) {
  const { t } = useTranslation("common");
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-2 font-semibold">{t("ration.qr_question")}</legend>
      <div className="grid grid-cols-2 gap-3">
        <HoldButton label={t("ration.qr_yes")} icon="qr" chosen={value === "yes"} onDone={() => onChange("yes")} />
        <HoldButton label={t("ration.qr_no")} icon="close" tone="danger" chosen={value === "no"} onDone={() => onChange("no")} />
      </div>
    </fieldset>
  );
}

/** Family's receipt assurance badge (kept clean without redundant "Stock deducted" tag). */
export function RecordBadges({ item }: { item: HandoverEvent }) {
  const { t } = useTranslation("common");
  const ack = item.beneficiary_ack_record;
  if (!ack) return null;
  return (
    <span className="flex flex-wrap gap-1">
      {ack.acknowledged ? (
        <Tag tone={ack.assurance_level === "LOW_OFFLINE_CANVAS" ? "warn" : "ok"}>
          {t(`ration.ack_${ack.acknowledgement_method}`)}
        </Tag>
      ) : (
        <Tag tone="warn">{t("ration.ack_PENDING")}</Tag>
      )}
    </span>
  );
}

const NO_QR_REASONS: NoQrReason[] = ["CARD_FORGOTTEN", "CARD_LOST", "NOT_ISSUED_YET"];

/** A code of the wrong kind (a packet scanned as a child card, for example) is stopped before the server. */
export function wrongKind(code: string, kind: "C"): boolean {
  return /^PS:[A-Z]:/.test(code) && !code.startsWith(`PS:${kind}:`);
}

function parseChildQrPayload(raw: string): { pseudonym_id: string; awc_id: string } | null {
  const parts = raw.trim().split(":");
  if (parts.length === 5 && parts[0] === "PS" && parts[1] === "C" && parts[2] && parts[3]) {
    return { pseudonym_id: parts[2], awc_id: parts[3] };
  }
  if (
    parts.length === 6 &&
    parts[0] === "PS" &&
    parts[1] === "C" &&
    parts[2] &&
    parts[3] &&
    /^v[1-9]\d*$/.test(parts[4]) &&
    parts[5].length === 8
  ) {
    return { pseudonym_id: parts[2], awc_id: parts[3] };
  }
  return null;
}

function Steps({ step }: { step: 1 | 2 | 3 }) {
  const { t } = useTranslation("common");
  return (
    <ol className="grid grid-cols-2 gap-2 text-center text-sm font-semibold">
      {(["step1", "step3"] as const).map((key, index) => {
        const number = index + 1;
        const done = number < step;
        const now = number === step;
        return (
          <li
            key={key}
            aria-current={now ? "step" : undefined}
            className={`flex min-h-[52px] items-center justify-center gap-1 rounded-xl border-2 p-2 transition-colors duration-300 ${
              now ? "border-brand-dark bg-brand-soft" : done ? "border-ok bg-ok-soft" : "border-line bg-card text-muted"
            }`}
          >
            {done ? <Icon name="check" size={18} /> : `${number}.`} {t(`ration.${key}`)}
          </li>
        );
      })}
    </ol>
  );
}

export function ChildQrReissueBox({ pseudonymId, awcId }: { pseudonymId: string; awcId: string }) {
  const { t } = useTranslation("common");
  const toast = useToast();
  const issue = useSubmit();
  const [issuedCard, setIssuedCard] = useState<QrChildCardSignResponse | null>(null);

  useEffect(() => {
    setIssuedCard(null);
  }, [pseudonymId, awcId]);

  const reissue = () => {
    void issue.run(async () => {
      const card = await apiClient.post<QrChildCardSignResponse>("/api/v1/qr/sign-child-card", {
        pseudonym_id: pseudonymId,
        awc_id: awcId,
      });
      setIssuedCard(card);
    });
  };

  return (
    <div className="flex flex-col gap-3 rounded-xl border border-line bg-card p-3">
      <button type="button" className="btn-outline" disabled={issue.busy} onClick={reissue}>
        <Icon name="qr" size={20} />
        {t(issue.busy ? "ui.loading" : "ration.reissue_qr")}
      </button>
      <FieldError id="reissue-qr-error">{issue.error}</FieldError>
      {issuedCard && (
        <div className="flex flex-col items-center gap-2 pt-2 text-center">
          <QrImage text={issuedCard.qr_payload} alt={t("card.title")} />
          <span className="text-sm font-bold">{issuedCard.pseudonym_id}</span>
          <button
            type="button"
            className="btn-outline"
            onClick={() =>
              void downloadQrPdf(
                `${issuedCard.pseudonym_id}.pdf`,
                "PoshanSetu Child Card",
                [issuedCard.pseudonym_id, issuedCard.awc_id],
                issuedCard.qr_payload,
              ).catch(() => toast(t("card.failed")))
            }
          >
            <Icon name="download" size={20} />
            {t("card.download")}
          </button>
        </div>
      )}
    </div>
  );
}

function NoQrReasonSelect({
  value,
  onChange,
}: {
  value: NoQrReason | "";
  onChange: (value: NoQrReason | "") => void;
}) {
  const { t } = useTranslation("common");
  const labels: Record<NoQrReason, string> = {
    CARD_FORGOTTEN: t("ration.CARD_FORGOTTEN"),
    CARD_LOST: t("ration.CARD_LOST"),
    NOT_ISSUED_YET: t("ration.NOT_ISSUED_YET"),
  };
  return (
    <label className="flex flex-col gap-2 font-semibold">
      <span>{t("ration.no_qr_reason")}</span>
      <select
        className="field"
        value={value}
        onChange={(event) => onChange(event.target.value as NoQrReason | "")}
      >
        <option value="">{t("close.choose")}</option>
        {NO_QR_REASONS.map((reason) => (
          <option key={reason} value={reason}>
            {labels[reason]}
          </option>
        ))}
      </select>
    </label>
  );
}

/** Give ration: 1 choose Yes/No Child QR (scan unique PS:C QR or fallback reason), 2 confirm. */
export function GiveRationPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const navigate = useNavigate();
  const dateText = useDateText();
  const submit = useSubmit();
  const [hasQr, setHasQr] = useState<"yes" | "no" | null>(null);
  const [childQr, setChildQr] = useState("");
  const [params] = useSearchParams();
  // Opened from a child's page: the ration is for that child, not whoever's card is scanned first.
  const fixedChild = params.get("child") ?? "";
  const [pseudonymId, setPseudonymId] = useState(fixedChild);
  const [itemType, setItemType] = useState("THR_ENERGIZED_MIX");
  const [batchId, setBatchId] = useState("");
  const [noQrReason, setNoQrReason] = useState<NoQrReason | "">("");

  useEffect(() => {
    if (fixedChild) setPseudonymId(fixedChild);
  }, [fixedChild]);

  const [result, reload] = useLoad(principal.user_id, async () => {
    const [handovers, cases, measurements, beneficiaries] = await Promise.all([
      apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50"),
      apiClient
        .get<CaseListResponse>("/api/v1/cases?limit=200")
        .catch(() => ({ items: [], total: 0, limit: 200, offset: 0 }) as CaseListResponse),
      apiClient
        .get<{ items: Array<{ pseudonym_id: string; awc_id: string }> }>("/api/v1/measurements?limit=200")
        .catch(() => ({ items: [] })),
      apiClient
        .get<{
          items: Array<{
            pseudonym_id: string;
            awc_id: string;
            child_name?: string | null;
            dob?: string | null;
            beneficiary_type?: string | null;
          }>;
        }>("/api/v1/beneficiaries?limit=200")
        .catch(() => ({ items: [] })),
    ]);
    return { handovers, cases, measurements, beneficiaries };
  });

  const parsedQr = parseChildQrPayload(childQr);
  const effectivePseudonymId =
    hasQr === "yes" ? (parsedQr?.pseudonym_id ?? pseudonymId.trim()) : pseudonymId.trim();
  const matchedChildAwc =
    result.state === "ok"
      ? (result.data.beneficiaries.items.find((b) => b.pseudonym_id === effectivePseudonymId)?.awc_id ??
          result.data.cases.items.find((c) => c.pseudonym_id === effectivePseudonymId)?.awc_id ??
          result.data.measurements.items.find((m) => m.pseudonym_id === effectivePseudonymId)?.awc_id)
      : undefined;
  const effectiveAwcId =
    (hasQr === "yes" ? parsedQr?.awc_id : null) ?? matchedChildAwc ?? principal.awc_id ?? "AWC-GDC-001";

  const selectedBen =
    result.state === "ok"
      ? result.data.beneficiaries.items.find((b) => b.pseudonym_id === effectivePseudonymId)
      : undefined;
  const eligibilityError = (() => {
    if (!effectivePseudonymId || !selectedBen?.dob) return null;
    const bType = selectedBen.beneficiary_type ?? "CHILD";
    if (bType !== "CHILD") return null;
    const months = ageInMonths(selectedBen.dob, toDateKey(new Date()));
    if (months < 6) {
      return "Infants under 6 months are exclusively breastfed — give Take-Home Ration to the Lactating Mother instead.";
    }
    if (months >= 36) {
      const hasSamMam =
        result.state === "ok" &&
        result.data.cases.items.some(
          (c) =>
            c.pseudonym_id === effectivePseudonymId &&
            !c.status.startsWith("CLOSED_") &&
            /^(SAM|MAM)/.test(c.tier1_primary_flag),
        );
      if (!hasSamMam) {
        return "Normal children aged 3–6 years receive daily hot cooked meals and snacks via Daily Track, not Take-Home Ration.";
      }
    }
    return null;
  })();

  const canStart =
    !eligibilityError &&
    (hasQr === "yes"
      ? childQr.trim().length > 0 && !wrongKind(childQr.trim(), "C") && Boolean(effectivePseudonymId)
      : hasQr === "no" && Boolean(effectivePseudonymId) && Boolean(noQrReason));

  const start = () => {
    if (!hasQr) return submit.setErrorKey("choose_qr_choice");
    if (hasQr === "yes") {
      if (!childQr.trim()) return submit.setErrorKey("scan_child");
      if (wrongKind(childQr.trim(), "C")) return submit.setErrorKey("not_child_card");
      if (fixedChild && parsedQr && parsedQr.pseudonym_id !== fixedChild) return submit.setErrorKey("other_child_card");
    } else if (!noQrReason) {
      return submit.setErrorKey("choose_no_qr_reason");
    }
    // Never guess the child: without a known child the ration is not started.
    if (!effectivePseudonymId) return submit.setErrorKey("choose_child_id");
    const cleanPid = effectivePseudonymId;
    void submit.run(async () => {
      const handover = await apiClient.post<HandoverInitiateResponse>("/api/v1/handovers/initiate", {
        pseudonym_id: cleanPid,
        awc_id: effectiveAwcId,
        item_type: itemType.trim() || "THR_ENERGIZED_MIX",
        child_qr_present: hasQr === "yes",
        child_qr_payload: hasQr === "yes" ? childQr.trim() : null,
        no_qr_reason: hasQr === "no" ? noQrReason : null,
        batch_id: batchId.trim() || null,
        device_id: apiClient.getDeviceId(),
        audio_played_flag: false,
        captured_at_device_utc: new Date().toISOString(),
      });
      if (handover.debug_ack_token) {
        writeJson(`ps:ack:${handover.handover_id}`, handover.debug_ack_token);
      }
      navigate(`/ration/${encodeURIComponent(handover.handover_id)}`, {
        state: {
          otp: handover.debug_otp,
          ack: handover.debug_ack_token,
          handover,
          pseudonymId: cleanPid,
          childQr: hasQr === "yes" ? childQr.trim() : null,
          batchId: batchId.trim() || null,
        },
      });
    });
  };

  return (
    <Screen nav>
      <Header title={t("ration.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <Steps step={1} />

        <section className="card flex flex-col gap-4 p-4">
          <QrChoice
            value={hasQr}
            onChange={(choice) => {
              setHasQr(choice);
              if (choice === "no") setChildQr("");
              else setNoQrReason("");
              submit.setErrorKey("");
            }}
          />

          {hasQr === "yes" && (
            <>
              <QrInput
                kind="C"
                label={`1. ${t("ration.step1")}`}
                value={childQr}
                allowPhoto={principal.role !== "ASHA"}
                onChange={setChildQr}
                sample={fixedChild ? `PS:C:${fixedChild}:${principal.awc_id ?? "AWC-GDC-001"}:CAFEBABE` : undefined}
              />
              {parsedQr && (
                <p className="text-sm font-semibold text-ok">
                  {t("ration.child_id")}: {parsedQr.pseudonym_id} ({parsedQr.awc_id})
                </p>
              )}
              {!parsedQr && childQr.trim().length > 0 && (
                <TextField
                  label={t("ration.child_id")}
                  value={pseudonymId}
                  onChange={(event) => setPseudonymId(event.target.value)}
                />
              )}
            </>
          )}

          {hasQr === "no" && (
            <>
              <Notice tone="warn" icon="warning">
                {t("ration.no_qr_notice")}
              </Notice>
              {result.state === "ok" &&
                (result.data.beneficiaries.items.length > 0 ||
                  result.data.cases.items.length > 0 ||
                  result.data.measurements.items.length > 0) && (
                <label className="flex flex-col gap-2 font-semibold">
                  <span>{t("ration.child_select")}</span>
                  <select
                    className="field"
                    value={pseudonymId}
                    onChange={(event) => setPseudonymId(event.target.value)}
                  >
                    <option value="">{t("close.choose")}</option>
                    {Array.from(
                      new Map<string, string>([
                        ...result.data.measurements.items.map((m) => [m.pseudonym_id, m.pseudonym_id] as const),
                        ...result.data.cases.items.map((c) => [
                          c.pseudonym_id,
                          c.view === "named" && c.child_name
                            ? `${c.child_name} (${c.pseudonym_id})`
                            : c.pseudonym_id,
                        ] as const),
                        ...result.data.beneficiaries.items.map((b) => [
                          b.pseudonym_id,
                          b.child_name ? `${b.child_name} (${b.pseudonym_id})` : b.pseudonym_id,
                        ] as const),
                      ]).entries(),
                    ).map(([pid, label]) => (
                      <option key={pid} value={pid}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
              )}
              <TextField
                label={t("ration.child_id")}
                placeholder="PS-GDC-104A2B"
                value={pseudonymId}
                onChange={(event) => setPseudonymId(event.target.value)}
              />
              <NoQrReasonSelect value={noQrReason} onChange={setNoQrReason} />
              {effectivePseudonymId && (
                <ChildQrReissueBox
                  key={effectivePseudonymId}
                  pseudonymId={effectivePseudonymId}
                  awcId={effectiveAwcId}
                />
              )}
            </>
          )}
          {eligibilityError && (
            <Notice tone="warn" icon="warning">
              {eligibilityError}
            </Notice>
          )}

          {hasQr !== null && (
            <>
              <TextField
                label={t("ack.item")}
                value={itemType}
                onChange={(event) => setItemType(event.target.value)}
              />
              <TextField
                label={t("ration.batch_id")}
                placeholder="THR-2611-01"
                value={batchId}
                onChange={(event) => setBatchId(event.target.value)}
              />
            </>
          )}
        </section>

        <FieldError id="ration-error">{submit.error}</FieldError>
        <button
          type="button"
          className="btn-primary"
          disabled={submit.busy || (hasQr !== null && !canStart)}
          onClick={start}
        >
          {t(submit.busy ? "ui.loading" : "ration.start")}
          {!submit.busy && <Icon name="right" />}
        </button>

        <SectionTitle icon="box">{t("ration.list")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {({ handovers, cases }) => {
            // The child's name from their case, when there is one; the ID is always shown.
            const names = new Map(cases.items.map((one) => [one.pseudonym_id, namesOf(one).name]));
            return (
            <>
              {handovers.items.length === 0 && <Empty>{t("ration.none")}</Empty>}
              {handovers.items.map((item) => {
                const name = names.get(item.pseudonym_id);
                const body = (
                  <>
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-bold">{name && name !== item.pseudonym_id ? name : item.pseudonym_id}</span>
                      <span className="text-sm text-muted">
                        {name && name !== item.pseudonym_id ? `${item.pseudonym_id} · ` : ""}
                        {dateText(item.initiated_at)}
                      </span>
                    </span>
                    {!item.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                    <Tag tone={TONE[item.status]}>{t(`ration.${item.status}`)}</Tag>
                  </>
                );
                const badges = item.beneficiary_ack_record && (
                  <span className="basis-full">
                    <RecordBadges item={item} />
                  </span>
                );
                const box = "card flex min-h-[68px] flex-wrap items-center gap-2 px-4 py-2";
                return item.status === "PENDING_BENEFICIARY_ACK" ? (
                  <Link
                    key={item.handover_id}
                    to={`/ration/${encodeURIComponent(item.handover_id)}`}
                    state={{ handover: item }}
                    className={box}
                  >
                    {body}
                    <Icon name="right" size={20} />
                    {badges}
                  </Link>
                ) : (
                  <div key={item.handover_id} className={box}>
                    {body}
                    {badges}
                  </div>
                );
              })}
            </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}

/** Step 2: sequential phone gate -> Phone confirmation (SMS/OTP) OR Offline Canvas / ASHA Co-Sign. */
export function RationConfirmPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { id = "" } = useParams();
  const { state } = useLocation() as {
    state: {
      otp?: string | null;
      ack?: string | null;
      handover?: HandoverEvent | null;
      pseudonymId?: string | null;
      childQr?: string | null;
      batchId?: string | null;
    } | null;
  };
  const principal = usePrincipal();
  const { language } = useSettings();
  const toast = useToast();
  const otpStep = useSubmit();
  const offlineStep = useSubmit();
  const token = state?.ack ?? readJson<string | null>(`ps:ack:${id}`, null);
  const givenKey = scopedKey(principal, `ration-given:${id}`);
  const [given, setGiven] = useState(() => readJson<string | null>(givenKey, null));
  const [status, setStatus] = useState<HandoverStatus>(
    state?.handover?.status ?? "PENDING_BENEFICIARY_ACK",
  );
  const [fetchedHandover, setFetchedHandover] = useState<HandoverEvent | null>(
    state?.handover ?? null,
  );
  const [hasPhone, setHasPhone] = useState<"yes" | "no" | null>(null);
  const [otp, setOtp] = useState("");
  const [otpVerified, setOtpVerified] = useState(false);
  const [heard, setHeard] = useState(false);
  const [signature, setSignature] = useState<string | null>(null);
  const [offline, setOffline] = useState<"verified" | "waiting" | null>(null);
  const link = token ? `${window.location.origin}/ack/${encodeURIComponent(token)}` : "";
  const answered = status !== "PENDING_BENEFICIARY_ACK" || otpVerified;

  // Poll status while pending so beneficiary phone ack reflects automatically.
  useEffect(() => {
    if (answered) return;
    let live = true;
    const check = async () => {
      try {
        const list = await apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50");
        const item = list.items.find((row) => row.handover_id === id);
        if (live && item) {
          setFetchedHandover(item);
          setStatus(item.status);
        }
      } catch {
        // Retry on next tick; offline indicator handles disconnected mode.
      }
    };
    void check();
    const timer = window.setInterval(() => void check(), 4000);
    return () => {
      live = false;
      window.clearInterval(timer);
    };
  }, [id, answered]);

  const activeHandover = fetchedHandover ?? state?.handover ?? null;
  const boundPseudonymId = activeHandover?.pseudonym_id || state?.pseudonymId || "";
  const qrPresent = activeHandover ? activeHandover.child_qr_present : true;

  const disputed = status === "DISPUTED";

  // Once the family says "not received", the worker's own mark is cancelled and cannot be made again.
  useEffect(() => {
    if (!disputed || given === null) return;
    removeKey(givenKey);
    setGiven(null);
  }, [disputed, given, givenKey]);

  const markGiven = () => {
    if (disputed) return;
    const at = new Date().toISOString();
    if (!writeJson(givenKey, at)) return toast(t("storage", { ns: "errors" }));
    setGiven(at);
    toast(t("ration.marked"));
  };

  const confirmOtp = () => {
    if (!/^\d{4}$/.test(otp)) return otpStep.setErrorKey("otp");
    void otpStep.run(async () => {
      const done = await apiClient.post<HandoverEvent>(`/api/v1/handovers/${encodeURIComponent(id)}/confirm-otp`, { otp });
      setOtpVerified(true);
      setFetchedHandover({
        ...done,
        pseudonym_id: done.pseudonym_id || boundPseudonymId,
      });
      setStatus(done.status ?? (qrPresent ? "VERIFIED_COMPLETED" : "FALLBACK_COMPLETED"));
      toast("Ration handover confirmed");
    });
  };

  const play = async () => {
    const ok = await speak(t("ration.voice"), isTranslated(language) ? language : "en");
    if (ok) setHeard(true);
    else toast(t("ration.no_voice"));
  };

  const saveOffline = () => {
    if (!heard) return offlineStep.setErrorKey("play_voice");
    if (!signature) return offlineStep.setErrorKey("signature");
    const childQrPayload =
      state?.childQr ??
      (activeHandover as (typeof activeHandover & { child_qr_payload?: string | null }) | null)
        ?.child_qr_payload ??
      null;
    if (!qrPresent || !childQrPayload) {
      return offlineStep.setErrorKey("scan_child");
    }
    const batchIdentifier = state?.batchId ?? activeHandover?.batch_id ?? null;
    void offlineStep.run(async () => {
      const saved = await saveEvent(
        principal,
        "HANDOVER_OFFLINE_CONFIRM",
        {
          handover_id: id,
          pseudonym_id: activeHandover?.pseudonym_id ?? null,
          child_qr_present: true,
          child_qr_payload: childQrPayload,
          batch_id: batchIdentifier,
          signature_payload_b64: signature,
          device_id: apiClient.getDeviceId(),
          audio_played_flag: true,
        },
        t("ration.title"),
      );
      if (saved === null) return offlineStep.setErrorKey("storage");
      if (saved === "problem") return offlineStep.setErrorKey("rejected");
      setOffline(saved === "waiting" ? "waiting" : "verified");
    });
  };

  const beneficiaryOk = RECEIVED.includes(status) || otpVerified || offline !== null;
  const withoutPhone = hasPhone === "no" || offline !== null;
  const complete = offline !== null ? given !== null : beneficiaryOk;

  return (
    <Screen nav>
      <Header title={t("ration.title")} backTo="/ration" action={<LanguageSelect />} />
      <Main>
        <Steps step={complete ? 3 : 2} />
        <section className="card flex flex-wrap items-center gap-2 p-4">
          <span className="min-w-0 flex-1 break-words font-bold">
            {boundPseudonymId ? `${boundPseudonymId} · ${id}` : id}
          </span>
          {!qrPresent && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
          <Tag tone={TONE[status]}>{t(`ration.${status}`)}</Tag>
          {activeHandover && (
            <span className="basis-full">
              <RecordBadges item={activeHandover} />
            </span>
          )}
        </section>
        {(status === "FLAGGED_FOR_REVIEW" || activeHandover?.flagged_for_review) && (
          <Notice tone="danger" icon="warning">
            {t("ration.flagged_notice")}
          </Notice>
        )}
        {status === "REJECTED" && (
          <Notice tone="danger" icon="warning">
            {t("ration.rejected_notice")}
          </Notice>
        )}

        {complete ? (
          <>
            <Notice tone="ok" icon="check">
              <p className="text-lg font-bold">{t("ration.both_done")}</p>
              {boundPseudonymId && (
                <p className="mt-1 text-sm font-normal">
                  Child: {boundPseudonymId} · Handover: {id}
                </p>
              )}
            </Notice>
            <Link to="/ration" className="btn-primary">
              {t("ration.next_child")}
            </Link>
          </>
        ) : (
          <>
            <section className="card flex flex-col gap-3 p-4">
              <p className="font-bold">Does the mother/guardian have a phone?</p>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  aria-pressed={hasPhone === "yes"}
                  className={`min-h-[48px] rounded-xl border-2 px-3 text-sm font-bold ${
                    hasPhone === "yes" ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                  }`}
                  onClick={() => setHasPhone("yes")}
                >
                  Yes — Has Phone
                </button>
                <button
                  type="button"
                  aria-pressed={hasPhone === "no"}
                  className={`min-h-[48px] rounded-xl border-2 px-3 text-sm font-bold ${
                    hasPhone === "no" ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                  }`}
                  onClick={() => setHasPhone("no")}
                >
                  No — No Phone
                </button>
              </div>
            </section>

            {hasPhone === "yes" && (
              <>
                <section className="card flex flex-col gap-3 p-4">
                  <h2 className="flex items-center gap-2 font-bold">
                    <span className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-soft">A</span>
                    {t("ration.family_side")}
                  </h2>
                  {status === "DISPUTED" ? (
                    <Notice tone="danger" icon="warning">
                      {t("ration.family_said_no")}
                    </Notice>
                  ) : beneficiaryOk ? (
                    <Notice tone="ok" icon="check">
                      {t("ration.family_yes")}
                    </Notice>
                  ) : (
                    <>
                      <p>{t(token ? "ration.family_scan" : "ration.family_sms")}</p>
                      {token && (
                        <a href={link} target="_blank" rel="noreferrer" className="btn-outline">
                          <Icon name="phone" size={20} />
                          {t("ration.open_family")}
                        </a>
                      )}
                      <p className="flex items-center gap-2 text-sm text-muted" role="status">
                        <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-warn" />
                        {t("ration.waiting_family")}
                      </p>
                    </>
                  )}
                </section>

                {!beneficiaryOk && !disputed && (
                  <section className="card flex flex-col gap-3 p-4">
                    <h2 className="font-bold">{t("consent.tab_phone")}</h2>
                    <TextField
                      label={t("ration.otp")}
                      inputMode="numeric"
                      maxLength={4}
                      value={otp}
                      onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))}
                    />
                    {state?.otp && (
                      <p className="rounded-xl bg-warn-soft p-3 font-semibold text-warn">
                        {t("reset.demo_otp", { otp: state.otp })}
                      </p>
                    )}
                    <FieldError id="otp-error">{otpStep.error}</FieldError>
                    <button type="button" className="btn-primary" disabled={otpStep.busy} onClick={confirmOtp}>
                      {t("ui.check")}
                    </button>
                  </section>
                )}
              </>
            )}

            {withoutPhone && (
              <>
                <section className="card flex flex-col gap-3 p-4">
                  <h2 className="flex items-center gap-2 font-bold">
                    <span className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-soft">B</span>
                    {t("ration.worker_side")}
                  </h2>
                  {disputed ? (
                    <Notice tone="danger" icon="lock">
                      {t("ration.cannot_mark")}
                    </Notice>
                  ) : given ? (
                    <Notice tone="ok" icon="check">
                      {t("ration.marked")}
                    </Notice>
                  ) : (
                    <HoldButton label={t("ration.given")} icon="box" onDone={markGiven} />
                  )}
                </section>

                {!beneficiaryOk && !disputed && (
                  qrPresent ? (
                    <section className="card flex flex-col gap-3 p-4">
                      <div className="flex items-center justify-between gap-2">
                        <h2 className="font-bold">Offline Verification (Signature / ASHA Co-Sign)</h2>
                        <Tag tone="warn">{t("ration.low_assurance")}</Tag>
                      </div>
                      <p className="text-sm text-muted">{t("ration.no_phone_sub")}</p>
                      <button type="button" className="btn-outline" onClick={() => void play()}>
                        <Icon name={heard ? "check" : "speaker"} />
                        {t("ration.play")}
                      </button>
                      <SignaturePad onChange={setSignature} />
                      <FieldError id="offline-error">{offlineStep.error}</FieldError>
                      <button
                        type="button"
                        className="btn-primary"
                        disabled={offlineStep.busy}
                        onClick={saveOffline}
                      >
                        {t(offlineStep.busy ? "ui.loading" : "ration.got")}
                      </button>
                    </section>
                  ) : (
                    <section className="card flex flex-col gap-3 p-4">
                      <div className="flex items-center justify-between gap-2">
                        <h2 className="font-bold">ASHA Co-Sign Verification Required</h2>
                        <Tag tone="warn">No QR · No Phone</Tag>
                      </div>
                      <Notice tone="warn" icon="help">
                        Without a Child QR card or guardian phone, ask the village ASHA to confirm this delivery on her phone under Ration Check (No QR option).
                      </Notice>
                      <Link to="/ration" className="btn-outline">
                        Back to Ration Handovers
                      </Link>
                    </section>
                  )
                )}
              </>
            )}
          </>
        )}
      </Main>
    </Screen>
  );
}

/** ASHA confirms a waiting hand-over at the family's home using Child QR or Yes/No fallback. */
export function CosignPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();
  const [chosen, setChosen] = useState("");
  const [hasQr, setHasQr] = useState<"yes" | "no">("yes");
  const [childQr, setChildQr] = useState("");
  const [noQrReason, setNoQrReason] = useState<NoQrReason | "">("");
  const [notes, setNotes] = useState("");
  const [result, reload] = useLoad(principal.user_id, () =>
    apiClient.get<HandoverListResponse>("/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50"),
  );

  const selectedHandover =
    result.state === "ok"
      ? (result.data.items.find((item) => item.handover_id === chosen) ?? null)
      : null;

  const confirm = () => {
    if (!chosen) return submit.setErrorKey("choose_ration");
    if (hasQr === "yes") {
      if (!childQr.trim()) return submit.setErrorKey("scan_child");
      if (wrongKind(childQr.trim(), "C")) return submit.setErrorKey("not_child_card");
    } else if (!noQrReason) {
      return submit.setErrorKey("choose_no_qr_reason");
    }
    void submit.run(async () => {
      try {
        await apiClient.post("/api/v1/handovers/asha-cosign", {
          handover_id: chosen,
          child_qr_present: hasQr === "yes",
          child_qr_payload: hasQr === "yes" ? childQr.trim() : null,
          no_qr_reason: hasQr === "no" ? noQrReason : null,
          device_id: apiClient.getDeviceId(),
          notes: notes.trim() || null,
        });
      } catch (error) {
        // Co-sign is independent: only ASHA's own login (403) on ASHA's own phone (409).
        if (error instanceof ApiError && error.status === 403) return submit.setErrorKey("asha_only");
        if (error instanceof ApiError && error.status === 409) return submit.setErrorKey("same_device");
        throw error;
      }
      toast(t("ration.done"));
      setChosen("");
      setChildQr("");
      setNoQrReason("");
      setNotes("");
      reload();
    });
  };

  return (
    <Screen nav>
      <Header title={t("cosign.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <SectionTitle icon="box">{t("ration.PENDING_BENEFICIARY_ACK")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {(data) => {
            const waiting = data.items.filter((item) => item.status === "PENDING_BENEFICIARY_ACK");
            if (waiting.length === 0) return <Empty>{t("cosign.none")}</Empty>;
            return (
              <>
                {waiting.map((item) => (
                  <button
                    key={item.handover_id}
                    type="button"
                    aria-pressed={chosen === item.handover_id}
                    className={`flex min-h-[64px] items-center gap-2 rounded-2xl border-2 bg-card px-4 text-left ${
                      chosen === item.handover_id ? "border-brand-dark" : "border-line"
                    }`}
                    onClick={() => setChosen(item.handover_id)}
                  >
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-bold">{item.pseudonym_id}</span>
                      <span className="text-sm text-muted">{dateText(item.initiated_at)}</span>
                    </span>
                    {!item.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                    <Tag tone="warn">{t("outbox.waiting")}</Tag>
                  </button>
                ))}
                <section className="card flex flex-col gap-4 p-4">
                  <QrChoice
                    value={hasQr}
                    onChange={(choice) => {
                      setHasQr(choice);
                      submit.setErrorKey("");
                    }}
                  />
                  {hasQr === "yes" ? (
                    <QrInput
                      kind="C"
                      label={t("ration.step1")}
                      value={childQr}
                      allowPhoto={principal.role !== "ASHA"}
                      onChange={setChildQr}
                    />
                  ) : (
                    <>
                      <NoQrReasonSelect value={noQrReason} onChange={setNoQrReason} />
                      {selectedHandover && (
                        <ChildQrReissueBox
                          pseudonymId={selectedHandover.pseudonym_id}
                          awcId={selectedHandover.awc_id}
                        />
                      )}
                    </>
                  )}
                  <TextField
                    label={t("close.notes")}
                    maxLength={1000}
                    value={notes}
                    onChange={(event) => setNotes(event.target.value)}
                  />
                </section>
                <FieldError id="cosign-error">{submit.error}</FieldError>
                <button type="button" className="btn-primary" disabled={submit.busy} onClick={confirm}>
                  {t(submit.busy ? "ui.loading" : "cosign.confirm")}
                </button>
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
