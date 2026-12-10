import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { homePathForRole, useAuth, usePrincipal } from "../../core/auth/AuthContext";
import { HELP_STEPS, helpTopic } from "../../core/help";
import { discardOutboxItem, flushOutbox, readOutbox, type OutboxState } from "../../core/outbox";
import { useSettings } from "../../core/settings/SettingsContext";
import { speak } from "../../core/ui/capture";
import { Notice, Tag, type Tone } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, SectionTitle, useOnline, Empty } from "../../core/ui/layout";
import { useToast } from "../../core/ui/Toast";
import { isTranslated } from "../../i18n/languages";

const TONE: Record<OutboxState, Tone> = { waiting: "warn", sent: "ok", already: "grey", problem: "danger" };

export function OutboxPage() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const online = useOnline();
  const [items, setItems] = useState(() => readOutbox(principal));
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const refresh = () => setItems(readOutbox(principal));
    window.addEventListener("poshan:outbox-synced", refresh);
    return () => window.removeEventListener("poshan:outbox-synced", refresh);
  }, [principal]);

  useEffect(() => {
    if (!online) return;
    void flushOutbox(principal).then(() => setItems(readOutbox(principal)));
  }, [online, principal]);

  const send = async () => {
    setBusy(true);
    await flushOutbox(principal, true);
    setItems(readOutbox(principal));
    setBusy(false);
  };

  const discard = (id: string) => {
    discardOutboxItem(principal, id);
    setItems(readOutbox(principal));
  };

  return (
    <Screen nav>
      <Header title={t("outbox.title")} backTo={homePathForRole(principal.role)} action={<LanguageSelect />} />
      <Main>
        {!online && (
          <Notice tone="warn" icon="cloud">
            {t("outbox.offline")}
          </Notice>
        )}
        <OfflineReport items={items} />
        {items.length === 0 && <Empty>{t("outbox.none")}</Empty>}
        {items.map((item) => (
          <div key={item.client_event_id} className="card flex flex-col gap-2 px-4 py-3">
            <div className="flex items-center gap-3">
              <span className="min-w-0 flex-1">
                <span className="block font-bold">{t(`outbox.${item.event_type}`)}</span>
                <span className="text-sm text-muted">{item.label}</span>
              </span>
              <Tag tone={TONE[item.state]}>{t(`outbox.${item.state}`)}</Tag>
            </div>
            {item.state === "problem" && (
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-2 text-xs">
                <span className="font-semibold text-danger">
                  {item.errorDetail || "Rejected by server — edit & resubmit or discard."}
                </span>
                <button
                  type="button"
                  className="rounded-lg border border-danger px-2.5 py-1 font-bold text-danger"
                  onClick={() => discard(item.client_event_id)}
                >
                  Discard invalid item
                </button>
              </div>
            )}
          </div>
        ))}
        <button
          type="button"
          className="btn-primary"
          disabled={busy || items.every((item) => item.state === "sent" || item.state === "already")}
          onClick={() => void send()}
        >
          <Icon name="cloud" />
          {t(busy ? "ui.loading" : "outbox.send")}
        </button>
      </Main>
    </Screen>
  );
}

/** A short report of the work saved on the phone that is still waiting to be sent, by kind. */
function OfflineReport({ items }: { items: ReturnType<typeof readOutbox> }) {
  const { t } = useTranslation("common");
  const waiting = items.filter((item) => item.state === "waiting" || item.state === "problem");
  if (waiting.length === 0) return null;
  const kinds = new Map<string, number>();
  for (const item of waiting) kinds.set(item.event_type, (kinds.get(item.event_type) ?? 0) + 1);
  return (
    <section className="card flex flex-col gap-2 p-4">
      <h2 className="font-bold">{t("outbox.report", { count: waiting.length })}</h2>
      <ul className="flex flex-col divide-y divide-line">
        {[...kinds.entries()].map(([kind, count]) => (
          <li key={kind} className="flex min-h-[40px] items-center justify-between gap-2">
            <span>{t(`outbox.${kind}`)}</span>
            <span className="font-bold">{count}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** On the home page: a reminder to sync when work is waiting on the phone. */
export function SyncReminder() {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const online = useOnline();
  const toast = useToast();
  const readPending = () =>
    readOutbox(principal).filter((item) => item.state !== "sent" && item.state !== "already");
  const [pending, setPending] = useState(readPending);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const refresh = () => setPending(readPending());
    window.addEventListener("poshan:outbox-synced", refresh);
    return () => window.removeEventListener("poshan:outbox-synced", refresh);
  });

  const count = pending.length;
  const problemCount = pending.filter((item) => item.state === "problem").length;
  if (count === 0) return null;
  const sync = async () => {
    setBusy(true);
    await flushOutbox(principal, true);
    const leftItems = readPending();
    setPending(leftItems);
    setBusy(false);
    const left = leftItems.length;
    toast(t(left === 0 ? "outbox.synced" : "outbox.still_waiting", { count: left }));
  };
  return (
    <div className="flex flex-wrap items-center gap-3 rounded-2xl border-2 border-amber-500 bg-warn-soft p-3">
      <Icon name="cloud" />
      <span className="min-w-0 flex-1 text-sm font-semibold text-warn">
        {t("outbox.reminder", { count })}
        {problemCount > 0 ? ` (${problemCount} invalid — review in Saved on phone)` : ""}
      </span>
      <div className="flex shrink-0 items-center gap-2">
        {online && (
          <button
            type="button"
            className="shrink-0 rounded-xl bg-brand-dark px-3 py-2 text-sm font-bold text-white"
            disabled={busy}
            onClick={() => void sync()}
          >
            {t(busy ? "ui.loading" : "outbox.sync_now")}
          </button>
        )}
        {(!online || problemCount > 0) && (
          <Link to="/outbox" className="shrink-0 text-sm font-bold underline">
            {t("outbox.title")}
          </Link>
        )}
      </div>
    </div>
  );
}

export function HelpPage() {
  const { t } = useTranslation("common");
  const { principal } = useAuth();
  const { language } = useSettings();
  const toast = useToast();
  const [params] = useSearchParams();
  const wanted = params.get("topic") ?? "";
  const topic = wanted in HELP_STEPS ? wanted : helpTopic("/home", principal?.role ?? undefined);
  const from = params.get("from");
  const back = from && from.startsWith("/") && !from.startsWith("//") ? from : principal ? homePathForRole(principal.role) : "/";
  const steps = Array.from({ length: HELP_STEPS[topic] }, (_, index) => t(`helptopic.${topic}.s${index + 1}`));
  const others = (principal ? MORE_TOPICS[principal.role] ?? ["general"] : ["start", "login", "reset", "family"]).filter(
    (item) => item !== topic,
  );

  const listen = async () => {
    const text = [t(`helptopic.${topic}.title`), ...steps].join(". ");
    if (!(await speak(text, isTranslated(language) ? language : "en"))) toast(t("ration.no_voice"));
  };

  return (
    <Screen nav={principal !== null}>
      <Header title={t("help.title")} backTo={back} action={<LanguageSelect />} />
      <Main>
        <section className="card flex flex-col gap-4 p-4">
          <h2 className="flex items-center gap-2 text-xl font-bold">
            <Icon name="help" />
            {t(`helptopic.${topic}.title`)}
          </h2>
          <ol className="flex flex-col gap-3">
            {steps.map((text, index) => (
              <li key={text} className="flex items-start gap-3 text-lg">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-soft font-bold">
                  {index + 1}
                </span>
                <span className="pt-1">{text}</span>
              </li>
            ))}
          </ol>
          <button type="button" className="btn-outline" onClick={() => void listen()}>
            <Icon name="speaker" />
            {t("ack.listen")}
          </button>
        </section>
        <SectionTitle icon="help">{t("help.other")}</SectionTitle>
        <div className="card divide-y divide-line">
          {others.map((item) => (
            <Link
              key={item}
              to={`/help?topic=${item}${from ? `&from=${encodeURIComponent(from)}` : ""}`}
              replace
              className="flex min-h-[56px] items-center gap-3 px-4 font-semibold"
            >
              <span className="flex-1">{t(`helptopic.${item}.title`)}</span>
              <Icon name="right" size={20} />
            </Link>
          ))}
        </div>
      </Main>
    </Screen>
  );
}

const MORE_TOPICS: Record<string, string[]> = {
  AWW: ["home", "beneficiaries", "add", "daily", "ration", "growth", "visits", "profile"],
  ASHA: ["asha_home", "asha_referrals", "asha_vhsnd", "asha_visit", "asha_cosign", "profile"],
  PHC_MO: ["doc_inbox", "doc_scan", "doc_triage", "doc_nrc", "doc_discharge", "profile"],
  SUPERVISOR: ["sup_home", "centrelist", "rationreport", "quality", "fieldvisit", "profile"],
};
