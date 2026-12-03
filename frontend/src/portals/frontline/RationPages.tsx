import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { HandoverInitiateResponse, HandoverListResponse, HandoverStatus } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { saveEvent } from "../../core/outbox";
import { useSettings } from "../../core/settings/SettingsContext";
import { readJson, removeKey, scopedKey, writeJson } from "../../core/storage";
import { QrImage, QrInput, SignaturePad, speak } from "../../core/ui/capture";
import { HoldButton } from "../../core/ui/proof";
import { Notice, Tag, TextField, type Tone } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen, SectionTitle, Empty } from "../../core/ui/layout";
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

/** A code of the wrong kind (a packet scanned as a child card, for example) is stopped before the server. */
function wrongKind(code: string, kind: "C"): boolean {
  return /^PS:[A-Z]:/.test(code) && !code.startsWith(`PS:${kind}:`);
}

function Steps({ step }: { step: 1 | 2 }) {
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

/** Give ration in a fixed order: 1 scan the child card, 2 confirm. Only the child's QR is scanned. */
export function GiveRationPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const navigate = useNavigate();
  const dateText = useDateText();
  const submit = useSubmit();
  const [child, setChild] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [result, reload] = useLoad(principal.user_id, () =>
    apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50"),
  );

  const start = () => {
    if (!child) return setProblem("scan_child");
    if (wrongKind(child, "C")) return setProblem("not_child_card");
    setProblem(null);
    void submit.run(async () => {
      const handover = await apiClient.post<HandoverInitiateResponse>("/api/v1/handovers/initiate", {
        child_qr: child,
        batch_qr: null,
        audio_played_flag: false,
        captured_at_device_utc: new Date().toISOString(),
      });
      if (handover.debug_ack_token) {
        writeJson(`ps:ack:${handover.handover_id}`, handover.debug_ack_token);
      }
      navigate(`/ration/${encodeURIComponent(handover.handover_id)}`);
    });
  };

  return (
    <Screen nav>
      <Header title={t("ration.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <Steps step={1} />
        <QrInput kind="C" label={`1. ${t("ration.step1")}`} value={child} onChange={setChild} />
        <FieldError id="ration-error">{(problem && t(problem, { ns: "errors" })) || submit.error}</FieldError>
        <button type="button" className="btn-primary" disabled={!child || submit.busy} onClick={start}>
          {t(submit.busy ? "ui.loading" : "ration.start")}
          {!submit.busy && <Icon name="right" />}
        </button>
        <SectionTitle icon="box">{t("ration.list")}</SectionTitle>
        <LoadView result={result} reload={reload}>
          {(data) => (
            <>
              {data.items.length === 0 && <Empty>{t("ration.none")}</Empty>}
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

/** Step 3: the beneficiary confirms on her own phone, the worker marks "Ration given" on hers. No OTP. */
export function RationConfirmPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { id = "" } = useParams();
  const principal = usePrincipal();
  const { language } = useSettings();
  const toast = useToast();
  const offlineStep = useSubmit();
  const token = readJson<string | null>(`ps:ack:${id}`, null);
  const givenKey = scopedKey(principal, `ration-given:${id}`);
  const [given, setGiven] = useState(() => readJson<string | null>(givenKey, null));
  const [status, setStatus] = useState<HandoverStatus>("PENDING_BENEFICIARY_ACK");
  const [noPhone, setNoPhone] = useState(false);
  const [heard, setHeard] = useState(false);
  const [signature, setSignature] = useState<string | null>(null);
  const [offline, setOffline] = useState<"verified" | "waiting" | null>(null);
  const link = token ? `${window.location.origin}/ack/${encodeURIComponent(token)}` : "";
  const answered = status !== "PENDING_BENEFICIARY_ACK";

  // The beneficiary answers on another phone, so the status is checked again every few seconds.
  useEffect(() => {
    if (answered) return;
    let live = true;
    const check = async () => {
      try {
        const list = await apiClient.get<HandoverListResponse>("/api/v1/handovers?limit=50");
        const item = list.items.find((row) => row.handover_id === id);
        if (live && item) setStatus(item.status);
      } catch {
        // Try again on the next tick; no internet is shown by the online pill.
      }
    };
    void check();
    const timer = window.setInterval(() => void check(), 4000);
    return () => {
      live = false;
      window.clearInterval(timer);
    };
  }, [id, answered]);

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
      setOffline(saved === "waiting" ? "waiting" : "verified");
    });
  };

  const beneficiaryOk = status === "VERIFIED_COMPLETED" || status === "VERIFIED_BY_ASHA_COSIGN" || offline !== null;
  const complete = beneficiaryOk && given !== null;

  return (
    <Screen nav>
      <Header title={t("ration.title")} backTo="/ration" action={<LanguageSelect />} />
      <Main>
        <Steps step={2} />
        <section className="card flex items-center gap-2 p-4">
          <span className="min-w-0 flex-1 break-words font-bold">{id}</span>
          <Tag tone={TONE[status]}>{t(`ration.${status}`)}</Tag>
        </section>

        {complete ? (
          <>
            <Notice tone="ok" icon="check">
              <p className="text-lg font-bold">{t("ration.both_done")}</p>
            </Notice>
            <Link to="/ration" className="btn-primary">
              {t("ration.next_child")}
            </Link>
          </>
        ) : (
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
                  {t(offline === "waiting" ? "result.saved_phone" : "ration.family_yes")}
                </Notice>
              ) : (
                <>
                  <p>{t(token ? "ration.family_scan" : "ration.family_sms")}</p>
                  {token && (
                    <>
                      <QrImage text={link} alt={t("ration.family_scan")} />
                      <a href={link} target="_blank" rel="noreferrer" className="btn-outline">
                        <Icon name="phone" size={20} />
                        {t("ration.open_family")}
                      </a>
                    </>
                  )}
                  <p className="flex items-center gap-2 text-sm text-muted" role="status">
                    <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-warn" />
                    {t("ration.waiting_family")}
                  </p>
                </>
              )}
            </section>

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
              <section className="card flex flex-col gap-3 p-4">
                <button
                  type="button"
                  className="flex min-h-[48px] items-center justify-between font-semibold"
                  aria-expanded={noPhone}
                  onClick={() => setNoPhone(!noPhone)}
                >
                  {t("ration.no_phone")}
                  <Icon name={noPhone ? "close" : "down"} size={20} />
                </button>
                {noPhone && (
                  <>
                    <p className="text-sm text-muted">{t("ration.no_phone_sub")}</p>
                    <button type="button" className="btn-outline" onClick={() => void play()}>
                      <Icon name={heard ? "check" : "speaker"} />
                      {t("ration.play")}
                    </button>
                    <SignaturePad onChange={setSignature} />
                    <FieldError id="offline-error">{offlineStep.error}</FieldError>
                    <button type="button" className="btn-primary" disabled={offlineStep.busy} onClick={saveOffline}>
                      {t(offlineStep.busy ? "ui.loading" : "ration.got")}
                    </button>
                  </>
                )}
              </section>
            )}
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
  const [notes, setNotes] = useState("");
  const [result, reload] = useLoad(principal.user_id, () =>
    apiClient.get<HandoverListResponse>("/api/v1/handovers?status=PENDING_BENEFICIARY_ACK&limit=50"),
  );

  const confirm = () => {
    if (!chosen) return submit.setErrorKey("choose_ration");
    if (!child) return submit.setErrorKey("scan_child");
    void submit.run(async () => {
      await apiClient.post("/api/v1/handovers/asha-cosign", {
        handover_id: chosen,
        child_qr: child,
        batch_qr: null,
        notes: notes.trim() || null,
      });
      toast(t("ration.done"));
      setChosen("");
      setChild("");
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
                    <Tag tone="warn">{t("outbox.waiting")}</Tag>
                  </button>
                ))}
                <QrInput kind="C" label={t("ration.step1")} value={child} onChange={setChild} />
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
