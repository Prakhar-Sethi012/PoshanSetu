import { useState } from "react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../../api/client";
import type { ConsentGrantsPayload, ConsentHistoryResponse, InitiateOtpResponse } from "../../api/types";
import { usePrincipal } from "../../core/auth/AuthContext";
import { saveEvent } from "../../core/outbox";
import { useSettings } from "../../core/settings/SettingsContext";
import { SignaturePad } from "../../core/ui/capture";
import { AskBox, CheckRow, Notice, Tag, TextField } from "../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../core/ui/layout";
import { HoldButton } from "../../core/ui/proof";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { isTranslated } from "../../i18n/languages";
import { isPhone, normalizeLoginId } from "../entry/loginRules";
import { useChildId, useDateText } from "./ChildPages";

const PURPOSES = ["phc_referral_sharing", "abdm_record_sync", "sms_notifications"] as const;
type Purpose = (typeof PURPOSES)[number];
const NOTICE_VERSION = "DPDP-2025-v1";

export default function ConsentPage() {
  const { t } = useTranslation("common");
  const { pid, path } = useChildId();
  const [result, reload] = useLoad(pid, () =>
    apiClient.get<ConsentHistoryResponse>(`/api/v1/consent/${path}`),
  );
  return (
    <Screen nav>
      <Header title={t("consent.title")} backTo={`/child/${path}`} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(data) => (
            <>
              {/* While consent is given only its state shows; the questions come back once it is taken back. */}
              {data.active_consent ? (
                <Active grant={data.active_consent} reload={reload} />
              ) : (
                <Capture pid={pid} reload={reload} />
              )}
              <History items={data.history} />
            </>
          )}
        </LoadView>
      </Main>
    </Screen>
  );
}

function Active({ grant, reload }: { grant: ConsentGrantsPayload; reload: () => void }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const submit = useSubmit();
  const toast = useToast();
  const [asking, setAsking] = useState(false);
  const [present, setPresent] = useState<"yes" | "no" | null>(null);

  const revoke = () =>
    submit.run(async () => {
      await apiClient.post(`/api/v1/consent/${encodeURIComponent(grant.consent_id)}/revoke`);
      setAsking(false);
      toast(t("consent.withdrawn"));
      reload();
    });

  return (
    <section className="card flex flex-col gap-3 p-4">
      <div className="flex items-center gap-2">
        <Tag tone="ok">{t("consent.given")}</Tag>
      </div>
      <ul className="flex flex-col divide-y divide-line">
        {PURPOSES.map((item) => (
          <li key={item} className="flex min-h-[44px] items-center justify-between gap-2">
            <span className="font-semibold">{t(`consent.${item}`)}</span>
            <Tag tone={grant[item] ? "ok" : "grey"}>{t(grant[item] ? "consent.given" : "consent.not_given")}</Tag>
          </li>
        ))}
      </ul>
      <p className="text-sm text-muted">
        {t("consent.until", { date: dateText(grant.retention_expires_at) })}
      </p>
      <FieldError id="revoke-error">{submit.error}</FieldError>
      <div className="rounded-xl border border-line bg-base/40 p-3">
        <p className="text-sm font-bold text-ink">Step 1 · Is the mother or guardian physically present?</p>
        <div className="mt-2 grid grid-cols-2 gap-2">
          <button
            type="button"
            className={`min-h-[44px] rounded-xl border-2 px-2 text-sm font-semibold ${
              present === "yes" ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card text-ink"
            }`}
            onClick={() => setPresent("yes")}
          >
            Yes — Present
          </button>
          <button
            type="button"
            className={`min-h-[44px] rounded-xl border-2 px-2 text-sm font-semibold ${
              present === "no" ? "border-warn bg-warn-soft text-warn" : "border-line bg-card text-ink"
            }`}
            onClick={() => {
              setPresent("no");
              setAsking(false);
            }}
          >
            No — Not Present
          </button>
        </div>
      </div>
      {present === "no" && (
        <Notice tone="warn" icon="help">
          Guardian must be physically present at the centre to withdraw consent with the AWW, or may withdraw from the Family portal.
        </Notice>
      )}
      {present === "yes" && (
        asking ? (
          <AskBox
            text={t("consent.withdraw_ask")}
            yes={t("consent.withdraw")}
            busy={submit.busy}
            onYes={() => void revoke()}
            onNo={() => setAsking(false)}
          />
        ) : (
          <button
            type="button"
            className="min-h-[52px] rounded-xl border-2 border-red-700 font-bold text-danger"
            onClick={() => setAsking(true)}
          >
            {t("consent.withdraw")}
          </button>
        )
      )}
    </section>
  );
}

function Capture({ pid, reload }: { pid: string; reload: () => void }) {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const principal = usePrincipal();
  const toast = useToast();
  const otpStep = useSubmit();
  const offlineStep = useSubmit();
  const [choice, setChoice] = useState<Record<Purpose, boolean>>({
    phc_referral_sharing: false,
    abdm_record_sync: false,
    sms_notifications: false,
  });
  const [present, setPresent] = useState<"yes" | "no" | null>(null);
  const [tab, setTab] = useState<"phone" | "offline">("phone");
  const [phone, setPhone] = useState("");
  const [sent, setSent] = useState<InitiateOtpResponse | null>(null);
  const [otp, setOtp] = useState("");
  const [said, setSaid] = useState(false);
  const [witness, setWitness] = useState("");
  const [signature, setSignature] = useState<string | null>(null);

  const grants = {
    pseudonym_id: pid,
    ...choice,
    locale: isTranslated(language) ? language : "en",
    notice_version: NOTICE_VERSION,
  };

  const change = (item: Purpose, value: boolean) => {
    setChoice({ ...choice, [item]: value });
    // The OTP was sent for the earlier choices, so it must not approve the new ones.
    setSent(null);
    setOtp("");
  };

  const sendOtp = () => {
    if (phone.trim() && !isPhone(phone)) return otpStep.setErrorKey("phone");
    void otpStep.run(async () => {
      setOtp("");
      setSent(
        await apiClient.post<InitiateOtpResponse>("/api/v1/consent/initiate-otp", {
          ...grants,
          guardian_phone: phone.trim() ? `+91${normalizeLoginId(phone)}` : null,
        }),
      );
    });
  };

  const verify = () => {
    if (!/^\d{6}$/.test(otp)) return otpStep.setErrorKey("otp");
    void otpStep.run(async () => {
      await apiClient.post("/api/v1/consent/verify", { pseudonym_id: pid, otp });
      toast(t("consent.saved"));
      reload();
    });
  };

  const saveOffline = () => {
    if (!said) return offlineStep.setErrorKey("said_yes");
    if (!signature) return offlineStep.setErrorKey("signature");
    void offlineStep.run(async () => {
      const saved = await saveEvent(
        principal,
        "CONSENT_OFFLINE_WITNESS",
        {
          ...grants,
          verbal_affirmation: true,
          signature_payload_b64: signature,
          witness_name: witness.trim() || null,
        },
        t("consent.title"),
      );
      if (saved === null) return offlineStep.setErrorKey("storage");
      if (saved === "problem") return offlineStep.setErrorKey("rejected");
      toast(t(saved === "waiting" ? "result.saved_phone" : "consent.saved"));
      if (saved !== "waiting") reload();
    });
  };

  return (
    <>
      <Notice tone="grey" icon="shield">
        <p>{t("consent.notice")}</p>
        <p className="mt-1 font-normal">{t("consent.core")}</p>
      </Notice>
      <section className="card flex flex-col gap-3 p-4">
        <h2 className="font-bold">Step 1 · Is the mother or guardian physically present?</h2>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            className={`min-h-[48px] rounded-xl border-2 px-3 text-sm font-semibold ${
              present === "yes" ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card text-ink"
            }`}
            onClick={() => setPresent("yes")}
          >
            Yes — Present
          </button>
          <button
            type="button"
            className={`min-h-[48px] rounded-xl border-2 px-3 text-sm font-semibold ${
              present === "no" ? "border-warn bg-warn-soft text-warn" : "border-line bg-card text-ink"
            }`}
            onClick={() => setPresent("no")}
          >
            No — Not Present
          </button>
        </div>
        {present === "no" && (
          <Notice tone="warn" icon="help">
            Consent can only be recorded when the mother or guardian is present (via OTP or witnessed signature), or the mother can grant it from her Family portal.
          </Notice>
        )}
      </section>
      {present === "yes" && (
        <>
      <section className="card flex flex-col gap-2 p-4">
        <h2 className="font-bold">{t("consent.ask")}</h2>
        {PURPOSES.map((item) => (
          <button
            key={item}
            type="button"
            role="switch"
            aria-checked={choice[item]}
            className="flex min-h-[56px] items-center justify-between gap-3 text-left font-semibold"
            onClick={() => change(item, !choice[item])}
          >
            {t(`consent.${item}`)}
            <span
              className={`flex h-8 w-14 shrink-0 items-center rounded-full border-2 border-muted p-1 ${
                choice[item] ? "justify-end bg-brand-dark" : "justify-start bg-line"
              }`}
            >
              <span className="h-5 w-5 rounded-full bg-white" />
            </span>
          </button>
        ))}
      </section>
      <div className="grid grid-cols-2 gap-2" role="tablist">
        {(["phone", "offline"] as const).map((item) => (
          <button
            key={item}
            type="button"
            role="tab"
            aria-selected={tab === item}
            className={`min-h-[52px] rounded-xl border-2 px-2 font-semibold ${
              tab === item ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
            }`}
            onClick={() => setTab(item)}
          >
            {t(`consent.tab_${item}`)}
          </button>
        ))}
      </div>
      {tab === "phone" ? (
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("consent.phone")}
            inputMode="tel"
            value={phone}
            onChange={(event) => setPhone(event.target.value)}
          />
          <button type="button" className="btn-primary" disabled={otpStep.busy} onClick={sendOtp}>
            {t(sent ? "reset.resend" : "reset.send_otp")}
          </button>
          {sent && (
            <>
              <TextField
                label={t("reset.enter_otp")}
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                value={otp}
                onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))}
              />
              {sent.debug_otp && (
                <p className="rounded-xl bg-warn-soft p-3 font-semibold text-warn">
                  {t("reset.demo_otp", { otp: sent.debug_otp })}
                </p>
              )}
              <HoldButton label={t("consent.hold_give")} icon="check" disabled={otpStep.busy} onDone={verify} />
            </>
          )}
          <FieldError id="otp-error">{otpStep.error}</FieldError>
        </section>
      ) : (
        <section className="card flex flex-col gap-4 p-4">
          <CheckRow label={t("consent.said_yes")} checked={said} onChange={setSaid} />
          <TextField
            label={t("consent.witness")}
            maxLength={120}
            value={witness}
            onChange={(event) => setWitness(event.target.value)}
          />
          <SignaturePad onChange={setSignature} />
          <FieldError id="offline-error">{offlineStep.error}</FieldError>
          <HoldButton label={t("consent.hold_give")} icon="check" disabled={offlineStep.busy} onDone={saveOffline} />
        </section>
      )}
        </>
      )}
    </>
  );
}

function History({ items }: { items: ConsentGrantsPayload[] }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  return (
    <section className="card p-4">
      <h2 className="mb-2 font-bold">{t("consent.history")}</h2>
      {items.length === 0 && <p>{t("consent.nothing")}</p>}
      {items.map((item) => (
        <div key={item.consent_id} className="flex flex-col gap-0.5 border-t border-line py-2 first:border-0">
          <span className="flex items-center justify-between gap-2">
            <span className="font-semibold">
              {dateText(item.granted_at)} · {new Date(item.granted_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
            </span>
            <Tag tone={item.status === "ACTIVE" ? "ok" : "grey"}>{t(`consent.${item.status}`)}</Tag>
          </span>
          <span className="text-sm text-muted">
            {t(item.channel === "OFFLINE_WITNESS" ? "consent.via_offline" : "consent.via_otp")} ·{" "}
            {PURPOSES.filter((purpose) => item[purpose]).map((purpose) => t(`consent.${purpose}`)).join(", ") || t("consent.none")}
          </span>
        </div>
      ))}
    </section>
  );
}
