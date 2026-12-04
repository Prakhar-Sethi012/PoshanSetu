import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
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
import { QrImage, QrInput, SignaturePad, downloadQrPdf, speak } from "../../core/ui/capture";
import { Choices, Notice, Tag, TextField, type Tone } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, MockBadge, Screen, SectionTitle } from "../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { isTranslated } from "../../i18n/languages";
import { useDateText } from "./ChildPages";

const TONE: Record<HandoverStatus, Tone> = {
  PENDING_BENEFICIARY_ACK: "warn",
  VERIFIED_COMPLETED: "ok",
  VERIFIED_BY_ASHA_COSIGN: "ok",
  DISPUTED: "danger",
  EXPIRED_UNCONFIRMED: "grey",
};

const NO_QR_REASONS: NoQrReason[] = ["CARD_FORGOTTEN", "CARD_LOST", "NOT_ISSUED_YET"];

function parseChildQrPayload(raw: string): { pseudonym_id: string; awc_id: string } | null {
  const parts = raw.trim().split(":");
  if (parts.length === 5 && parts[0] === "PS" && parts[1] === "C" && parts[2] && parts[3]) {
    return { pseudonym_id: parts[2], awc_id: parts[3] };
  }
  return null;
}

function ChildQrReissueBox({ pseudonymId, awcId }: { pseudonymId: string; awcId: string }) {
  const { t } = useTranslation("common");
  const toast = useToast();
  const issue = useSubmit();
  const [issuedCard, setIssuedCard] = useState<QrChildCardSignResponse | null>(null);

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

export function GiveRationPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const navigate = useNavigate();
  const dateText = useDateText();
  const submit = useSubmit();
  const [hasQr, setHasQr] = useState<"yes" | "no" | null>(null);
  const [childQr, setChildQr] = useState("");
  const [pseudonymId, setPseudonymId] = useState("");
  const [itemType, setItemType] = useState("THR_ENERGIZED_MIX");
  const [batchId, setBatchId] = useState("");
  const [noQrReason, setNoQrReason] = useState<NoQrReason | "">("");

  const [result, reload] = useLoad(principal.user_id, async () => {
    const [handovers, cases] = await Promise.all([
      apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50"),
      apiClient
        .get<CaseListResponse>("/api/v1/cases?limit=200")
        .catch(() => ({ items: [], total: 0, limit: 200, offset: 0 }) as CaseListResponse),
    ]);
    return { handovers, cases };
  });

  const parsedQr = parseChildQrPayload(childQr);
  const effectivePseudonymId =
    hasQr === "yes" ? (parsedQr?.pseudonym_id ?? pseudonymId.trim()) : pseudonymId.trim();
  const effectiveAwcId =
    (hasQr === "yes" ? parsedQr?.awc_id : null) ?? principal.awc_id ?? "AWC-GDC-001";

  const canStart =
    hasQr === "yes"
      ? childQr.trim().length > 0 && Boolean(effectivePseudonymId)
      : hasQr === "no" && Boolean(effectivePseudonymId) && Boolean(noQrReason);

  const start = () => {
    if (!hasQr) return submit.setErrorKey("choose_qr_choice");
    if (hasQr === "yes") {
      if (!childQr.trim()) return submit.setErrorKey("scan_child");
    } else {
      if (!effectivePseudonymId) return submit.setErrorKey("choose_child_id");
      if (!noQrReason) return submit.setErrorKey("choose_no_qr_reason");
    }
    const cleanPid = effectivePseudonymId || "PS-GDC-104A2B";
    void submit.run(async () => {
      const handover = await apiClient.post<HandoverInitiateResponse>("/api/v1/handovers/initiate", {
        pseudonym_id: cleanPid,
        awc_id: effectiveAwcId,
        item_type: itemType.trim() || "THR_ENERGIZED_MIX",
        child_qr_present: hasQr === "yes",
        child_qr_payload: hasQr === "yes" ? childQr.trim() : null,
        no_qr_reason: hasQr === "no" ? noQrReason : null,
        batch_id: batchId.trim() || null,
        audio_played_flag: false,
        captured_at_device_utc: new Date().toISOString(),
      });
      navigate(`/ration/${encodeURIComponent(handover.handover_id)}`, {
        state: {
          otp: handover.debug_otp,
          ack: handover.debug_ack_token,
          handover,
          childQr: hasQr === "yes" ? childQr.trim() : null,
        },
      });
    });
  };

  return (
    <Screen nav>
      <Header title={t("ration.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <ol className="grid grid-cols-3 gap-2 text-center text-sm font-semibold">
          {["step1", "step2", "step3"].map((key, index) => {
            const reached = index === 0 || (index === 1 && hasQr !== null) || (index === 2 && canStart);
            return (
              <li
                key={key}
                className={`rounded-xl border-2 p-2 ${reached ? "border-brand-dark bg-brand-soft" : "border-line bg-card"}`}
              >
                {index + 1}. {t(`ration.${key}`)}
              </li>
            );
          })}
        </ol>

        <section className="card flex flex-col gap-4 p-4">
          <Choices
            label={t("ration.qr_question")}
            value={hasQr}
            options={[
              { value: "yes", label: t("ration.qr_yes") },
              { value: "no", label: t("ration.qr_no") },
            ]}
            onChange={(choice) => {
              setHasQr(choice);
              submit.setErrorKey("");
            }}
          />

          {hasQr === "yes" && (
            <>
              <QrInput kind="C" label={t("ration.step1")} value={childQr} onChange={setChildQr} />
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
              {result.state === "ok" && result.data.cases.items.length > 0 && (
                <label className="flex flex-col gap-2 font-semibold">
                  <span>{t("ration.child_select")}</span>
                  <select
                    className="field"
                    value={pseudonymId}
                    onChange={(event) => setPseudonymId(event.target.value)}
                  >
                    <option value="">{t("close.choose")}</option>
                    {Array.from(
                      new Map(result.data.cases.items.map((c) => [c.pseudonym_id, c])).values(),
                    ).map((c) => (
                      <option key={c.pseudonym_id} value={c.pseudonym_id}>
                        {c.view === "named" && c.child_name
                          ? `${c.child_name} (${c.pseudonym_id})`
                          : c.pseudonym_id}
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
                <ChildQrReissueBox pseudonymId={effectivePseudonymId} awcId={effectiveAwcId} />
              )}
            </>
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
        </button>

        <SectionTitle right={<MockBadge />}>{t("ration.list")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {({ handovers }) => (
            <>
              {handovers.items.length === 0 && <p className="card p-4">{t("ration.none")}</p>}
              {handovers.items.map((item) => {
                const body = (
                  <>
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-bold">{item.pseudonym_id}</span>
                      <span className="text-sm text-muted">{dateText(item.initiated_at)}</span>
                    </span>
                    {!item.child_qr_present && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
                    <Tag tone={TONE[item.status]}>{t(`ration.${item.status}`)}</Tag>
                  </>
                );
                const box = "card flex min-h-[68px] items-center gap-2 px-4 py-2";
                return item.status === "PENDING_BENEFICIARY_ACK" ? (
                  <Link
                    key={item.handover_id}
                    to={`/ration/${encodeURIComponent(item.handover_id)}`}
                    state={{ handover: item }}
                    className={box}
                  >
                    {body}
                    <Icon name="right" size={20} />
                  </Link>
                ) : (
                  <div key={item.handover_id} className={box}>
                    {body}
                  </div>
                );
              })}
            </>
          )}
        </LoadView>
      </Main>
    </Screen>
  );
}

export function RationConfirmPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { id = "" } = useParams();
  const { state } = useLocation() as {
    state: {
      otp?: string | null;
      ack?: string | null;
      handover?: HandoverEvent | null;
      childQr?: string | null;
    } | null;
  };
  const principal = usePrincipal();
  const { language } = useSettings();
  const toast = useToast();
  const otpStep = useSubmit();
  const offlineStep = useSubmit();
  const [otp, setOtp] = useState("");
  const [heard, setHeard] = useState(false);
  const [signature, setSignature] = useState<string | null>(null);
  const [done, setDone] = useState<"verified" | "waiting" | null>(null);

  const [listResult] = useLoad(state?.handover ? `skip-${id}` : `${principal.user_id}:${id}`, async () => {
    if (state?.handover) return state.handover;
    const list = await apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50");
    return list.items.find((item) => item.handover_id === id) ?? null;
  });

  const activeHandover = state?.handover ?? (listResult.state === "ok" ? listResult.data : null);
  const qrPresent = activeHandover ? activeHandover.child_qr_present : true;
  const canOfflineCanvas = activeHandover
    ? activeHandover.child_qr_present &&
      activeHandover.allowed_verification_paths.includes("OFFLINE_CANVAS")
    : true;

  const confirmOtp = () => {
    if (!/^\d{4}$/.test(otp)) return otpStep.setErrorKey("otp");
    void otpStep.run(async () => {
      await apiClient.post(`/api/v1/handovers/${encodeURIComponent(id)}/confirm-otp`, { otp });
      setDone("verified");
    });
  };

  const play = async () => {
    const ok = await speak(t("ration.voice"), isTranslated(language) ? language : "en");
    if (ok) setHeard(true);
    else toast(t("ration.no_voice"));
  };

  const saveOffline = () => {
    if (!canOfflineCanvas) return;
    if (!heard) return offlineStep.setErrorKey("play_voice");
    if (!signature) return offlineStep.setErrorKey("signature");
    void offlineStep.run(async () => {
      const saved = await saveEvent(
        principal,
        "HANDOVER_OFFLINE_CONFIRM",
        {
          handover_id: id,
          child_qr_present: true,
          child_qr_payload: state?.childQr ?? null,
          signature_payload_b64: signature,
          audio_played_flag: true,
        },
        t("ration.title"),
      );
      if (saved === null) return offlineStep.setErrorKey("storage");
      if (saved === "problem") return offlineStep.setErrorKey("rejected");
      setDone(saved === "waiting" ? "waiting" : "verified");
    });
  };

  return (
    <Screen nav>
      <Header title={t("ration.step3")} backTo="/ration" action={<LanguageSelect />} />
      <Main>
        <section className="card flex items-center gap-2 p-4">
          <span className="min-w-0 flex-1 break-words font-bold">{id}</span>
          {!qrPresent && <Tag tone="warn">{t("ration.no_qr_tag")}</Tag>}
          <Tag tone={done === "verified" ? "ok" : "warn"}>
            {t(done === "verified" ? "ration.VERIFIED_COMPLETED" : "ration.PENDING_BENEFICIARY_ACK")}
          </Tag>
          <MockBadge />
        </section>
        {done ? (
          <>
            <Notice tone={done === "verified" ? "ok" : "warn"} icon={done === "verified" ? "check" : "cloud"}>
              {t(done === "verified" ? "ration.done" : "result.saved_phone")}
            </Notice>
            <Link to="/ration" className="btn-primary">
              {t("ration.list")}
            </Link>
          </>
        ) : (
          <>
            {!qrPresent && activeHandover?.qr_reissue_recommended && (
              <Notice tone="warn" icon="qr">
                {t("ration.reissue_recommended")}
              </Notice>
            )}
            {!qrPresent && activeHandover && (
              <ChildQrReissueBox
                pseudonymId={activeHandover.pseudonym_id}
                awcId={activeHandover.awc_id}
              />
            )}
            <section className="card flex flex-col gap-4 p-4">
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
              {state?.ack && (
                <Link to={`/ack/${encodeURIComponent(state.ack)}`} className="tap font-semibold underline">
                  {t("demo.mother_link")}
                </Link>
              )}
            </section>
            {canOfflineCanvas ? (
              <section className="card flex flex-col gap-4 p-4">
                <h2 className="font-bold">{t("consent.tab_offline")}</h2>
                <button type="button" className="btn-outline" onClick={() => void play()}>
                  <Icon name={heard ? "check" : "speaker"} />
                  {t("ration.play")}
                </button>
                <SignaturePad onChange={setSignature} />
                <p className="text-sm text-muted">{t("ration.not_got")}</p>
                <FieldError id="offline-error">{offlineStep.error}</FieldError>
                <button type="button" className="btn-primary" disabled={offlineStep.busy} onClick={saveOffline}>
                  {t(offlineStep.busy ? "ui.loading" : "ration.got")}
                </button>
              </section>
            ) : (
              <Notice tone="warn" icon="warning">
                {t("ration.offline_disabled_notice")}
              </Notice>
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
    result.state === "ok" ? result.data.items.find((item) => item.handover_id === chosen) ?? null : null;

  const confirm = () => {
    if (!chosen) return submit.setErrorKey("choose_ration");
    if (hasQr === "yes" && !childQr.trim()) return submit.setErrorKey("scan_child");
    if (hasQr === "no" && !noQrReason) return submit.setErrorKey("choose_no_qr_reason");
    void submit.run(async () => {
      await apiClient.post("/api/v1/handovers/asha-cosign", {
        handover_id: chosen,
        child_qr_present: hasQr === "yes",
        child_qr_payload: hasQr === "yes" ? childQr.trim() : null,
        no_qr_reason: hasQr === "no" ? noQrReason : null,
        notes: notes.trim() || null,
      });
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
        <SectionTitle right={<MockBadge />}>{t("ration.PENDING_BENEFICIARY_ACK")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {(data) => {
            const waiting = data.items.filter((item) => item.status === "PENDING_BENEFICIARY_ACK");
            if (waiting.length === 0) return <p className="card p-4">{t("cosign.none")}</p>;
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
                  <Choices
                    label={t("ration.qr_question")}
                    value={hasQr}
                    options={[
                      { value: "yes", label: t("ration.qr_yes") },
                      { value: "no", label: t("ration.qr_no") },
                    ]}
                    onChange={(choice) => {
                      setHasQr(choice);
                      submit.setErrorKey("");
                    }}
                  />
                  {hasQr === "yes" ? (
                    <QrInput kind="C" label={t("ration.step1")} value={childQr} onChange={setChildQr} />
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
