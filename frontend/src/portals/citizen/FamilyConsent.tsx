import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { apiClient } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import type { HouseholdMemberSummary } from "../../api/phase3Types";
import type { ConsentGrantsPayload, ConsentHistoryResponse, InitiateOtpResponse } from "../../api/types";
import { ActiveOtpCard } from "../../components/ActiveOtpCard";
import { useSettings } from "../../core/settings/SettingsContext";
import { Notice, Tag } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Empty, FieldError, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../core/ui/layout";
import { HoldButton } from "../../core/ui/proof";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { isTranslated } from "../../i18n/languages";
import { useDateText } from "../frontline/ChildPages";
import { resolveMemberCategory } from "./CitizenPages";
import { familyPhone } from "./FamilyLogin";

const PURPOSES = ["phc_referral_sharing", "abdm_record_sync", "sms_notifications"] as const;
type Purpose = (typeof PURPOSES)[number];
type Choices = Record<Purpose, boolean>;
const NOTICE_VERSION = "DPDP-2025-v1";
const NONE: Choices = { phc_referral_sharing: false, abdm_record_sync: false, sms_notifications: false };

/**
 * The family's own consent page: see what they agreed to for each child, give it with an OTP on their
 * own phone, and take it back at any time. The worker's consent page stays for families without a phone.
 */
export function FamilyConsentPage() {
  const { t } = useTranslation("common");
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedMember = searchParams.get("member");
  const [children, setChildren] = useState<HouseholdMemberSummary[]>([]);
  const [chosen, setChosen] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    void phase3Client
      .getBeneficiaryMe()
      .then((me) => {
        if (!active) return;
        setChildren(me.members);
        if (me.members.length > 0) {
          const match = requestedMember
            ? me.members.find((m) => m.pseudonym_id === requestedMember)
            : null;
          setChosen(match ? match.pseudonym_id : me.members[0].pseudonym_id);
        }
      })
      .catch(() => {
        if (active) setChildren([]);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [requestedMember]);

  const selectedMember = children.find((c) => c.pseudonym_id === chosen) ?? children[0] ?? null;

  return (
    <Screen>
      <Header
        title={t("fconsent.title")}
        backTo={selectedMember ? `/family/services?member=${encodeURIComponent(selectedMember.pseudonym_id)}` : "/family/services"}
        action={<LanguageSelect />}
      />
      <Main>
        <ActiveOtpCard />
        <Notice tone="grey" icon="shield">
          <p>{t("fconsent.you_decide")}</p>
          <p className="mt-1 font-normal">{t("fconsent.core")}</p>
        </Notice>
        {loading ? (
          <p role="status">{t("ui.loading")}</p>
        ) : children.length === 0 ? (
          <Empty>{t("fconsent.no_children")}</Empty>
        ) : (
          <>
            {children.length > 1 && (
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2" role="radiogroup" aria-label={t("extra.select_child")}>
                {children.map((child) => {
                  const isSelected = chosen === child.pseudonym_id;
                  return (
                    <button
                      key={child.pseudonym_id}
                      type="button"
                      role="radio"
                      aria-checked={isSelected}
                      className={`flex min-h-[52px] items-center justify-between gap-2 rounded-xl border-2 px-3 py-2 text-left ${
                        isSelected ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
                      }`}
                      onClick={() => {
                        setChosen(child.pseudonym_id);
                        setSearchParams({ member: child.pseudonym_id }, { replace: true });
                      }}
                    >
                      <span className="min-w-0">
                        <span className="block truncate font-bold">{child.full_name ?? child.pseudonym_id}</span>
                        <span className="block truncate font-mono text-xs text-muted">{child.pseudonym_id}</span>
                      </span>
                      {isSelected && <Icon name="check" size={18} />}
                    </button>
                  );
                })}
              </div>
            )}
            {selectedMember && (
              <section className="card flex items-center justify-between gap-2 border-l-4 border-l-brand-dark p-3" aria-live="polite">
                <div className="min-w-0">
                  <span className="block text-xs font-semibold uppercase tracking-wide text-muted">
                    {t("roles.beneficiary")}
                  </span>
                  <span className="block truncate text-base font-bold">
                    {selectedMember.full_name ?? selectedMember.pseudonym_id}
                  </span>
                  <span className="block font-mono text-xs text-muted">
                    {selectedMember.pseudonym_id}
                    {selectedMember.awc_id ? ` · ${selectedMember.awc_id}` : ""}
                  </span>
                </div>
                <Tag tone="ok">{t(`fdash.cat_${resolveMemberCategory(selectedMember.category, selectedMember.dob)}`)}</Tag>
              </section>
            )}
            <ChildConsent key={chosen} pid={chosen} member={selectedMember} />
          </>
        )}
      </Main>
    </Screen>
  );
}

function ChildConsent({ pid, member }: { pid: string; member: HouseholdMemberSummary | null }) {
  const { t } = useTranslation("common");
  const [result, reload] = useLoad(`family-consent:${pid}`, () =>
    apiClient.get<ConsentHistoryResponse>(`/api/v1/consent/${encodeURIComponent(pid)}`),
  );
  return (
    <LoadView result={result} reload={reload}>
      {(data) => (
        <>
          <Current grant={data.active_consent} member={member} pid={pid} reload={reload} />
          <Change
            key={`${pid}:${data.active_consent?.consent_id ?? "none"}:${data.active_consent?.status ?? "none"}`}
            pid={pid}
            current={data.active_consent}
            reload={reload}
          />
          <SectionTitle icon="calendar">{t("consent.history")}</SectionTitle>
          {data.history.length === 0 ? (
            <Empty>{t("consent.nothing")}</Empty>
          ) : (
            <History items={data.history} />
          )}
        </>
      )}
    </LoadView>
  );
}

/** What is agreed now, each purpose on its own line, and a hold-to-confirm "Take back". */
function Current({
  grant,
  member,
  pid,
  reload,
}: {
  grant: ConsentGrantsPayload | null;
  member: HouseholdMemberSummary | null;
  pid: string;
  reload: () => void;
}) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();

  const revoke = () => {
    if (!grant) return;
    void submit.run(async () => {
      await apiClient.post(`/api/v1/consent/${encodeURIComponent(grant.consent_id)}/revoke`);
      toast(t("consent.withdrawn"));
      reload();
    });
  };

  return (
    <section className="card flex flex-col gap-3 p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="font-bold">{t("fconsent.now")}</h2>
        <span className="truncate font-mono text-xs text-muted">{member?.full_name ?? pid}</span>
      </div>
      <ul className="flex flex-col divide-y divide-line">
        {PURPOSES.map((item) => {
          const given = Boolean(grant?.[item]);
          return (
            <li key={item} className="flex min-h-[52px] items-center justify-between gap-3">
              <span className="font-semibold">{t(`consent.${item}`)}</span>
              <Tag tone={given ? "ok" : "grey"}>{t(given ? "consent.given" : "consent.not_given")}</Tag>
            </li>
          );
        })}
      </ul>
      {grant && <p className="text-sm text-muted">{t("consent.until", { date: dateText(grant.retention_expires_at) })}</p>}
      <FieldError id="family-revoke-error">{submit.error}</FieldError>
      {grant && (
        <>
          <HoldButton label={t("fconsent.take_back_all")} icon="close" tone="danger" onDone={revoke} />
          <p className="text-center text-sm text-muted">{t("fconsent.take_back_note")}</p>
        </>
      )}
    </section>
  );
}

/** Choose what to agree to, get an OTP on the family's own phone, type it to confirm. */
function Change({ pid, current, reload }: { pid: string; current: ConsentGrantsPayload | null; reload: () => void }) {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const toast = useToast();
  const step = useSubmit();
  const [choice, setChoice] = useState<Choices>(
    current
      ? {
          phc_referral_sharing: current.phc_referral_sharing,
          abdm_record_sync: current.abdm_record_sync,
          sms_notifications: current.sms_notifications,
        }
      : NONE,
  );
  useEffect(() => {
    setChoice(
      current
        ? {
            phc_referral_sharing: current.phc_referral_sharing,
            abdm_record_sync: current.abdm_record_sync,
            sms_notifications: current.sms_notifications,
          }
        : NONE,
    );
    setSent(null);
    setOtp("");
    setOpen(false);
  }, [pid, current]);
  const [sent, setSent] = useState<InitiateOtpResponse | null>(null);
  const [otp, setOtp] = useState("");
  const phone = familyPhone();
  const anyChosen = PURPOSES.some((item) => choice[item]);
  // Opens like a dropdown; the OTP step opens only after a switch is changed.
  const [open, setOpen] = useState(false);
  const start: Choices = current
    ? { phc_referral_sharing: current.phc_referral_sharing, abdm_record_sync: current.abdm_record_sync, sms_notifications: current.sms_notifications }
    : NONE;
  const changed = PURPOSES.some((item) => choice[item] !== start[item]);

  const toggle = (item: Purpose) => {
    setChoice({ ...choice, [item]: !choice[item] });
    // An OTP was sent for the earlier choices, so it must not approve new ones.
    setSent(null);
    setOtp("");
  };

  const sendOtp = () =>
    void step.run(async () => {
      setOtp("");
      setSent(
        await apiClient.post<InitiateOtpResponse>("/api/v1/consent/initiate-otp", {
          pseudonym_id: pid,
          ...choice,
          locale: isTranslated(language) ? language : "en",
          notice_version: NOTICE_VERSION,
          guardian_phone: phone ? `+91${phone}` : null,
        }),
      );
      window.dispatchEvent(new CustomEvent("poshan:active-otp-changed"));
    });

  const confirm = () => {
    if (!/^\d{6}$/.test(otp)) return step.setErrorKey("otp");
    void step.run(async () => {
      await apiClient.post("/api/v1/consent/verify", { pseudonym_id: pid, otp });
      window.dispatchEvent(new CustomEvent("poshan:active-otp-changed"));
      toast(t("consent.saved"));
      setSent(null);
      setOtp("");
      reload();
    });
  };

  return (
    <section className="card flex flex-col gap-3 p-4">
      <button
        type="button"
        aria-expanded={open}
        className="flex min-h-[44px] w-full items-center justify-between gap-2 text-left font-bold"
        onClick={() => setOpen(!open)}
      >
        {t(current ? "fconsent.change" : "fconsent.give")}
        <Icon name="down" size={20} />
      </button>
      {open && PURPOSES.map((item) => (
        <button
          key={item}
          type="button"
          role="switch"
          aria-checked={choice[item]}
          className="flex min-h-[56px] items-center justify-between gap-3 text-left"
          onClick={() => toggle(item)}
        >
          <span>
            <span className="block font-semibold">{t(`consent.${item}`)}</span>
            <span className="block text-sm text-muted">{t(`fconsent.why_${item}`)}</span>
          </span>
          <span
            className={`flex h-8 w-14 shrink-0 items-center rounded-full border-2 border-muted p-1 transition-colors ${
              choice[item] ? "justify-end bg-brand-dark" : "justify-start bg-line"
            }`}
          >
            <span className="h-5 w-5 rounded-full bg-white" />
          </span>
        </button>
      ))}
      {open && (!sent ? (
        <button type="button" className="btn-primary" disabled={step.busy || !anyChosen || !changed} onClick={sendOtp}>
          <Icon name="phone" />
          {t(step.busy ? "ui.loading" : "fconsent.send_otp")}
        </button>
      ) : (
        <div className="flex flex-col gap-3 border-t border-line pt-3">
          <p className="text-sm text-muted">{t("fconsent.otp_sent", { phone: phone ?? "" })}</p>
          {sent.debug_otp && (
            <p className="rounded-xl bg-warn-soft p-3 font-semibold text-warn">{t("reset.demo_otp", { otp: sent.debug_otp })}</p>
          )}
          <label className="flex flex-col gap-1.5">
            <span className="font-semibold">{t("fconsent.otp")}</span>
            <input
              className="field font-mono tracking-[0.4em]"
              inputMode="numeric"
              autoComplete="one-time-code"
              maxLength={6}
              value={otp}
              onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))}
            />
          </label>
          <button type="button" className="btn-primary" disabled={step.busy || otp.length !== 6} onClick={confirm}>
            <Icon name="check" />
            {t(step.busy ? "ui.loading" : "fconsent.confirm")}
          </button>
        </div>
      ))}
      {open && !anyChosen && <p className="text-sm text-muted">{t("fconsent.choose_one")}</p>}
      {open && anyChosen && !changed && !sent && <p className="text-sm text-muted">{t("fconsent.change_first")}</p>}
      <FieldError id="family-consent-error">{step.error}</FieldError>
    </section>
  );
}

function History({ items }: { items: ConsentGrantsPayload[] }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  return (
    <div className="card divide-y divide-line">
      {items.map((item) => (
        <div key={item.consent_id} className="flex flex-col gap-1 px-4 py-3">
          <span className="flex items-center justify-between gap-2">
            <span className="font-semibold">{dateText(item.granted_at)}</span>
            <Tag tone={item.status === "ACTIVE" ? "ok" : "grey"}>{t(`consent.${item.status}`)}</Tag>
          </span>
          <span className="text-sm text-muted">
            {PURPOSES.filter((purpose) => item[purpose]).map((purpose) => t(`consent.${purpose}`)).join(" · ") ||
              t("consent.none")}
          </span>
        </div>
      ))}
    </div>
  );
}
