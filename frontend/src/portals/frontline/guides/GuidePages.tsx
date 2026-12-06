import { useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { useSettings } from "../../../core/settings/SettingsContext";
import { speak } from "../../../core/ui/capture";
import { Notice } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Empty, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../ChildPages";
import { GuideArt } from "./GuideArt";
import {
  GUIDE_GAP_DAYS,
  GUIDE_TONE,
  GUIDES,
  SCENES,
  isGuide,
  readGuide,
  saveGuide,
  type FollowUp,
  type GuideId,
} from "./guides";

/** All problem guides, for My Work → Guides. */
export function GuideListPage() {
  const { t } = useTranslation("common");
  return (
    <Screen nav>
      <Header title={t("guide.title")} subtitle={t("guide.subtitle")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        <div className="flex flex-col gap-3">
          {GUIDES.map((id) => (
            <Link key={id} to={`/guides/${id}`} className="card flex min-h-[72px] items-center gap-3 p-3">
              <span className="w-28 shrink-0 overflow-hidden rounded-xl">
                <GuideArt guide={id} scene={0} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-bold">{t(`guide.${id}.name`)}</span>
                <span className="block text-sm text-muted">{t(`guide.${id}.short`)}</span>
              </span>
              <Icon name="right" size={20} />
            </Link>
          ))}
        </div>
      </Main>
    </Screen>
  );
}

/** The animated guide: pictures change part by part, and the phone reads each part aloud. */
function Player({ guide }: { guide: GuideId }) {
  const { t } = useTranslation("common");
  const { language } = useSettings();
  const [scene, setScene] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [noVoice, setNoVoice] = useState(false);
  const timer = useRef<number>();
  const lines = t(`guide.${guide}.scenes`, { returnObjects: true }) as string[];
  const line = lines[scene] ?? "";

  useEffect(() => {
    if (!playing) return;
    let gone = false;
    void speak(line, language).then((ok) => {
      if (!gone && !ok) setNoVoice(true);
    });
    // Long enough to read the line slowly, even without a voice.
    timer.current = window.setTimeout(() => {
      if (scene + 1 < SCENES) setScene(scene + 1);
      else setPlaying(false);
    }, Math.max(6000, line.length * 85));
    return () => {
      gone = true;
      window.clearTimeout(timer.current);
    };
  }, [playing, scene, line, language]);

  useEffect(() => () => window.speechSynthesis?.cancel(), []);

  const stop = () => {
    setPlaying(false);
    window.speechSynthesis?.cancel();
  };
  const play = () => {
    if (!playing && scene + 1 >= SCENES) setScene(0);
    setPlaying(true);
  };
  const jump = (index: number) => {
    window.speechSynthesis?.cancel();
    setScene(index);
  };

  return (
    <section className="card overflow-hidden">
      <GuideArt guide={guide} scene={scene} />
      <div className="flex flex-col gap-3 p-4">
        <p className="text-sm font-semibold text-muted">{t("guide.part", { n: scene + 1, total: SCENES })}</p>
        <p className="min-h-[3rem] text-lg font-bold leading-snug" aria-live="polite">
          {line}
        </p>
        <div className="flex gap-1" role="group" aria-label={t("guide.parts")}>
          {Array.from({ length: SCENES }, (_, index) => (
            <button
              key={index}
              type="button"
              onClick={() => jump(index)}
              aria-label={t("guide.part", { n: index + 1, total: SCENES })}
              aria-current={index === scene}
              className={`h-2 min-h-0 flex-1 rounded-full ${index <= scene ? "bg-brand-dark" : "bg-line"}`}
            />
          ))}
        </div>
        <button type="button" onClick={playing ? stop : play} className="btn-primary">
          <Icon name={playing ? "close" : "play"} />
          {playing ? t("guide.pause") : scene > 0 ? t("guide.replay") : t("guide.play")}
        </button>
        {noVoice && <p className="text-sm text-muted">{t("guide.no_voice")}</p>}
      </div>
    </section>
  );
}

function List({ items, tone }: { items: string[]; tone: "danger" | "plain" }) {
  return (
    <ul className="flex flex-col gap-2">
      {items.map((item) => (
        <li key={item} className="flex items-start gap-2">
          <span className={`mt-1 shrink-0 ${tone === "danger" ? "text-danger" : "text-brand-dark"}`}>
            <Icon name={tone === "danger" ? "warning" : "speaker"} size={18} />
          </span>
          <span>{item}</span>
        </li>
      ))}
    </ul>
  );
}

export function GuidePage() {
  const { t } = useTranslation("common");
  const toast = useToast();
  const dateText = useDateText();
  const { id = "" } = useParams();
  const [params] = useSearchParams();
  const caseId = params.get("case") ?? "";
  const name = params.get("name") ?? "";
  const again = params.get("visit") === "again";
  const guide = isGuide(id) ? id : null;
  const [record, setRecord] = useState(() => (guide ? readGuide(guide, caseId) : null));

  if (!guide || !record) {
    return (
      <Screen nav>
        <Header title={t("guide.title")} backTo="/guides" />
        <Main>
          <Empty>{t("guide.missing")}</Empty>
        </Main>
      </Screen>
    );
  }

  const list = (part: string) => t(`guide.${guide}.${part}`, { returnObjects: true }) as string[];
  const steps = list("steps");
  const next = new Date(Date.now() + GUIDE_GAP_DAYS[guide] * 86_400_000).toISOString();

  const update = (change: Partial<typeof record>) => {
    const value = { ...record, ...change, at: new Date().toISOString() };
    if (!saveGuide(guide, caseId, value)) return toast(t("storage", { ns: "errors" }));
    setRecord(value);
  };
  const toggle = (index: number) =>
    update({ done: record.done.includes(index) ? record.done.filter((n) => n !== index) : [...record.done, index] });

  const followUp = (
    <section className="card flex flex-col gap-3 p-4">
      <h2 className="font-bold">{t("guide.followup")}</h2>
      <div className="grid grid-cols-3 gap-2">
        {(["better", "same", "worse"] as FollowUp[]).map((choice) => (
          <button
            key={choice}
            type="button"
            onClick={() => update({ followUp: choice })}
            aria-pressed={record.followUp === choice}
            className={`min-h-[48px] rounded-xl border-2 font-bold ${
              record.followUp === choice
                ? choice === "worse"
                  ? "border-danger bg-error-container"
                  : choice === "same"
                    ? "border-warn bg-warn-soft"
                    : "border-ok bg-ok-soft"
                : "border-line bg-white"
            }`}
          >
            {t(`guide.${choice}`)}
          </button>
        ))}
      </div>
      {record.followUp && (
        <Notice tone={record.followUp === "worse" ? "danger" : record.followUp === "same" ? "warn" : "ok"} icon="help">
          {t(`guide.${guide}.${record.followUp}`)}
        </Notice>
      )}
      <p className="text-sm font-semibold">{t("guide.check_next")}</p>
      <List items={list("check")} tone="plain" />
    </section>
  );

  return (
    <Screen nav>
      <Header
        title={t(`guide.${guide}.name`)}
        subtitle={name ? t("guide.for", { name }) : t(`guide.${guide}.short`)}
        backTo="/guides"
        action={<LanguageSelect />}
      />
      <Main>
        {again && followUp}
        <Player guide={guide} />

        <section className="card flex flex-col gap-3 p-4">
          <SectionTitle icon="list" right={<span className="text-sm font-semibold text-muted">{t("guide.done_count", { done: record.done.length, total: steps.length })}</span>}>
            {t("guide.do_now")}
          </SectionTitle>
          {steps.map((step, index) => (
            <label key={step} className="flex min-h-[48px] items-start gap-3">
              <input
                type="checkbox"
                className="mt-1 h-6 w-6 shrink-0 accent-[#0B7F8A]"
                checked={record.done.includes(index)}
                onChange={() => toggle(index)}
              />
              <span className={record.done.includes(index) ? "text-muted line-through" : ""}>
                <b>{index + 1}.</b> {step}
              </span>
            </label>
          ))}
        </section>

        <section className="flex flex-col gap-3 rounded-2xl border-2 border-danger bg-error-container p-4">
          <h2 className="flex items-center gap-2 font-bold text-danger">
            <Icon name="warning" />
            {t("guide.danger")}
          </h2>
          <List items={list("danger")} tone="danger" />
          <a href="tel:108" className="btn-primary !bg-danger">
            <Icon name="phone" />
            {t("guide.call")}
          </a>
        </section>

        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-bold">{t("guide.tell")}</h2>
          <List items={list("tell")} tone="plain" />
        </section>

        <section className={`flex items-center gap-3 rounded-2xl p-4 ${GUIDE_TONE[guide]}`}>
          <Icon name="calendar" />
          <span className="font-bold">{t("guide.next_on", { date: dateText(next) })}</span>
        </section>

        {!again && followUp}

        <p className="text-sm text-muted">{t("guide.source")}</p>
      </Main>
    </Screen>
  );
}
