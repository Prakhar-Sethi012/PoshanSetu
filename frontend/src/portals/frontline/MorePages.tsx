import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { homePathForRole, useAuth, usePrincipal } from "../../core/auth/AuthContext";
import { HELP_STEPS, helpTopic } from "../../core/help";
import { flushOutbox, readOutbox, type OutboxState } from "../../core/outbox";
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
    if (!online) return;
    void flushOutbox(principal).then(() => setItems(readOutbox(principal)));
  }, [online, principal]);

  const send = async () => {
    setBusy(true);
    await flushOutbox(principal, true);
    setItems(readOutbox(principal));
    setBusy(false);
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
        {items.length === 0 && <Empty>{t("outbox.none")}</Empty>}
        {items.map((item) => (
          <div key={item.client_event_id} className="card flex min-h-[68px] items-center gap-3 px-4">
            <span className="min-w-0 flex-1">
              <span className="block font-bold">{t(`outbox.${item.event_type}`)}</span>
              <span className="text-sm text-muted">{item.label}</span>
            </span>
            <Tag tone={TONE[item.state]}>{t(`outbox.${item.state}`)}</Tag>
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
  ASHA: ["cases", "pregnant", "ration", "visits", "profile"],
  PHC_MO: ["officer", "cases", "profile"],
};
