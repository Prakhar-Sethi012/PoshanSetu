import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useAuth, usePrincipal } from "../../core/auth/AuthContext";
import { flushOutbox, readOutbox, type OutboxState } from "../../core/outbox";
import { useSettings } from "../../core/settings/SettingsContext";
import { speak } from "../../core/ui/capture";
import { Notice, Tag, type Tone } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { Header, Helpline, LanguageSelect, Main, MockBadge, Screen, useOnline } from "../../core/ui/layout";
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
      <Header title={t("outbox.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        {!online && (
          <Notice tone="warn" icon="cloud">
            {t("outbox.offline")}
          </Notice>
        )}
        <div className="flex justify-end">
          <MockBadge />
        </div>
        {items.length === 0 && <p className="card p-4">{t("outbox.none")}</p>}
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

const STEPS = ["help.step1", "help.step2", "help.step3"];
const VIDEOS = ["help.video_add", "help.video_ekyc", "help.video_measure"];

export function HelpPage() {
  const { t } = useTranslation("common");
  const { principal } = useAuth();
  const { language } = useSettings();
  const toast = useToast();
  const [tab, setTab] = useState<"video" | "read">("read");

  const listen = async () => {
    const text = STEPS.map((key) => t(key)).join(". ");
    if (!(await speak(text, isTranslated(language) ? language : "en"))) toast(t("ration.no_voice"));
  };

  return (
    <Screen nav={principal?.role === "AWW" || principal?.role === "ASHA"}>
      <Header title={t("help.title")} backTo={principal ? "/home" : "/"} action={<LanguageSelect />} />
      <Main>
        <div className="grid grid-cols-2 gap-2" role="tablist">
          {(["read", "video"] as const).map((item) => (
            <button
              key={item}
              type="button"
              role="tab"
              aria-selected={tab === item}
              className={`min-h-[52px] rounded-xl border-2 font-semibold ${
                tab === item ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
              }`}
              onClick={() => setTab(item)}
            >
              {t(`help.${item}`)}
            </button>
          ))}
        </div>
        {tab === "video" ? (
          VIDEOS.map((key) => (
            <button
              key={key}
              type="button"
              className="card flex min-h-[88px] items-center gap-4 p-3 text-left text-lg font-bold"
              onClick={() => toast(t("ui.coming_soon"))}
            >
              <span className="flex h-16 w-24 items-center justify-center rounded-xl bg-brand-dark text-white">
                <Icon name="play" size={32} />
              </span>
              {t(key)}
            </button>
          ))
        ) : (
          <section className="card flex flex-col gap-4 p-4">
            <ol className="flex flex-col gap-3">
              {STEPS.map((key, index) => (
                <li key={key} className="flex items-center gap-3 text-lg">
                  <span className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-soft font-bold">
                    {index + 1}
                  </span>
                  {t(key)}
                </li>
              ))}
            </ol>
            <button type="button" className="btn-outline" onClick={() => void listen()}>
              <Icon name="speaker" />
              {t("ack.listen")}
            </button>
          </section>
        )}
        <Helpline />
      </Main>
    </Screen>
  );
}
