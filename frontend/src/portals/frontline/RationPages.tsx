import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { HandoverInitiateResponse, HandoverListResponse, HandoverStatus } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { saveEvent } from "../../core/outbox";
import { useSettings } from "../../core/settings/SettingsContext";
import { QrInput, SignaturePad, speak } from "../../core/ui/capture";
import { Notice, Tag, TextField, type Tone } from "../../core/ui/forms";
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

export function GiveRationPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const navigate = useNavigate();
  const dateText = useDateText();
  const submit = useSubmit();
  const [child, setChild] = useState("");
  const [packet, setPacket] = useState("");
  const [result, reload] = useLoad(principal.user_id, () =>
    apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50"),
  );

  const start = () => {
    if (!child || !packet) return submit.setErrorKey("scan_both");
    void submit.run(async () => {
      const handover = await apiClient.post<HandoverInitiateResponse>("/api/v1/handovers/initiate", {
        child_qr: child,
        batch_qr: packet,
        audio_played_flag: false,
        captured_at_device_utc: new Date().toISOString(),
      });
      navigate(`/ration/${encodeURIComponent(handover.handover_id)}`, {
        state: { otp: handover.debug_otp, ack: handover.debug_ack_token },
      });
    });
  };

  return (
    <Screen nav>
      <Header title={t("ration.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <ol className="grid grid-cols-3 gap-2 text-center text-sm font-semibold">
          {["step1", "step2", "step3"].map((key, index) => {
            const reached = index === 0 || (index === 1 && child) || (index === 2 && child && packet);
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
        <QrInput kind="C" label={t("ration.step1")} value={child} onChange={setChild} />
        <QrInput kind="B" label={t("ration.step2")} value={packet} onChange={setPacket} />
        <FieldError id="ration-error">{submit.error}</FieldError>
        <button type="button" className="btn-primary" disabled={submit.busy} onClick={start}>
          {t(submit.busy ? "ui.loading" : "ration.start")}
        </button>
        <SectionTitle right={<MockBadge />}>{t("ration.list")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {(data) => (
            <>
              {data.items.length === 0 && <p className="card p-4">{t("ration.none")}</p>}
              {data.items.map((item) => {
                const body = (
                  <>
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-bold">{item.pseudonym_id}</span>
                      <span className="text-sm text-muted">{dateText(item.initiated_at)}</span>
                    </span>
                    <Tag tone={TONE[item.status]}>{t(`ration.${item.status}`)}</Tag>
                  </>
                );
                const box = "card flex min-h-[68px] items-center gap-2 px-4 py-2";
                return item.status === "PENDING_BENEFICIARY_ACK" ? (
                  <Link key={item.handover_id} to={`/ration/${encodeURIComponent(item.handover_id)}`} className={box}>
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
  const { state } = useLocation() as { state: { otp?: string | null; ack?: string | null } | null };
  const principal = usePrincipal();
  const { language } = useSettings();
  const toast = useToast();
  const otpStep = useSubmit();
  const offlineStep = useSubmit();
  const [otp, setOtp] = useState("");
  const [heard, setHeard] = useState(false);
  const [signature, setSignature] = useState<string | null>(null);
  const [done, setDone] = useState<"verified" | "waiting" | null>(null);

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
    if (!heard) return offlineStep.setErrorKey("play_voice");
    if (!signature) return offlineStep.setErrorKey("signature");
    void offlineStep.run(async () => {
      const saved = await saveEvent(
        principal,
        "HANDOVER_OFFLINE_CONFIRM",
        { handover_id: id, signature_payload_b64: signature, audio_played_flag: true },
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
          </>
        )}
      </Main>
    </Screen>
  );
}

/** ASHA confirms a waiting hand-over at the family's home by scanning both codes. */
export function CosignPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();
  const [chosen, setChosen] = useState("");
  const [child, setChild] = useState("");
  const [packet, setPacket] = useState("");
  const [notes, setNotes] = useState("");
  const [result, reload] = useLoad(principal.user_id, () =>
    apiClient.get<HandoverListResponse>("/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50"),
  );

  const confirm = () => {
    if (!chosen) return submit.setErrorKey("choose_ration");
    if (!child || !packet) return submit.setErrorKey("scan_both");
    void submit.run(async () => {
      await apiClient.post("/api/v1/handovers/asha-cosign", {
        handover_id: chosen,
        child_qr: child,
        batch_qr: packet,
        notes: notes.trim() || null,
      });
      toast(t("ration.done"));
      setChosen("");
      setChild("");
      setPacket("");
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
                    <Tag tone="warn">{t("outbox.waiting")}</Tag>
                  </button>
                ))}
                <QrInput kind="C" label={t("ration.step1")} value={child} onChange={setChild} />
                <QrInput kind="B" label={t("ration.step2")} value={packet} onChange={setPacket} />
                <TextField
                  label={t("close.notes")}
                  maxLength={1000}
                  value={notes}
                  onChange={(event) => setNotes(event.target.value)}
                />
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
