import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { useSettings } from "../../../core/settings/SettingsContext";
import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { DemoBadge, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { intlLocale } from "../../../i18n/languages";
import {
  DEMO_CHILDREN,
  EMPTY_DAY,
  TRACK_KINDS,
  dayKey,
  markAll,
  setMark,
  summarize,
  type DayRecord,
  type Mark,
  type TrackKind,
} from "./dailyTrack";
import { fromDateKey, shiftDay, toDateKey } from "./dates";

const IDS = DEMO_CHILDREN.map((child) => child.id);
const KIND_ICON: Record<TrackKind, IconName> = { attendance: "check", snack: "cookie", meal: "bowl" };

export default function DailyTrackPage() {
  const principal = usePrincipal();
  const today = toDateKey(new Date());
  const [date, setDate] = useState(today);
  // A new day starts from its own saved record, so unsaved marks never leak into another date.
  return (
    <DaySheet
      key={date}
      date={date}
      today={today}
      storageKey={scopedKey(principal, dayKey(date))}
      onDate={setDate}
    />
  );
}

interface DaySheetProps {
  date: string;
  today: string;
  storageKey: string;
  onDate: (date: string) => void;
}

function DaySheet({ date, today, storageKey, onDate }: DaySheetProps) {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const [day, setDay] = useState<DayRecord>(() => readJson(storageKey, EMPTY_DAY));
  const [dirty, setDirty] = useState(false);

  const requested = params.get("tab") as TrackKind | null;
  const kind: TrackKind = requested && TRACK_KINDS.includes(requested) ? requested : "attendance";
  const sum = summarize(day, kind, IDS);
  const number = new Intl.NumberFormat(intlLocale(language));
  const dateText = new Intl.DateTimeFormat(intlLocale(language), {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(fromDateKey(date));

  const change = (next: DayRecord) => {
    setDay(next);
    setDirty(true);
  };

  const save = () => {
    if (!writeJson(storageKey, day)) {
      toast(t("storage", { ns: "errors" }));
      return false;
    }
    setDirty(false);
    toast(t("daily.saved"));
    return true;
  };

  const goTo = (days: number) => {
    if (dirty && !save()) return;
    onDate(shiftDay(date, days));
  };

  const markButton = (id: string, name: string, mark: Mark) => {
    const active = day[kind][id] === mark;
    const colour = mark === "yes" ? "border-green-700 bg-green-700" : "border-red-700 bg-red-700";
    return (
      <button
        type="button"
        aria-label={t(`daily.${mark}`, { name })}
        aria-pressed={active}
        className={`tap h-12 w-12 rounded-full border-2 ${
          active ? `${colour} text-white` : "border-line text-muted"
        }`}
        onClick={() => change(setMark(day, kind, id, mark))}
      >
        <Icon name={mark === "yes" ? "check" : "close"} />
      </button>
    );
  };

  return (
    <Screen nav>
      <Header
        title={t("daily.title")}
        subtitle={t("daily.sub")}
        backTo="/home"
        action={<LanguageSelect />}
      >
        <div className="mt-2 flex items-center justify-between rounded-xl border border-white">
          <button type="button" className="tap" aria-label={t("daily.prev")} onClick={() => goTo(-1)}>
            <Icon name="left" />
          </button>
          <span className="font-semibold">{dateText}</span>
          <button
            type="button"
            className="tap disabled:opacity-40"
            aria-label={t("daily.next")}
            disabled={date >= today}
            onClick={() => goTo(1)}
          >
            <Icon name="right" />
          </button>
        </div>
      </Header>
      <Main>
        <div className="flex justify-end">
          <DemoBadge />
        </div>
        <div className="grid grid-cols-3 gap-2" role="tablist">
          {TRACK_KINDS.map((item) => {
            const itemSum = summarize(day, item, IDS);
            return (
              <button
                key={item}
                type="button"
                role="tab"
                aria-selected={item === kind}
                className={`flex min-h-[84px] flex-col items-center justify-center rounded-2xl border-2 ${
                  item === kind ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
                }`}
                onClick={() => setParams({ tab: item }, { replace: true })}
              >
                <Icon name={KIND_ICON[item]} />
                <span className="text-sm">{t(`daily.${item}`)}</span>
                <span className="font-bold">
                  {number.format(itemSum.yes)}/{number.format(itemSum.total)}
                </span>
              </button>
            );
          })}
        </div>

        <button type="button" className="btn-outline" onClick={() => change(markAll(day, kind, IDS))}>
          <Icon name="check" size={20} />
          {t(`daily.all_${kind}`)}
        </button>
        <p className="text-center font-semibold" aria-live="polite">
          {t("daily.summary", { yes: sum.yes, no: sum.no, left: sum.left })}
        </p>

        <ul className="flex flex-col gap-2">
          {DEMO_CHILDREN.map((child) => (
            <li key={child.id} className="card flex min-h-[68px] items-center gap-3 px-3">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
                {child.name[0]}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-bold">
                  {child.name}
                  {child.sam && (
                    <span className="ml-2 rounded bg-warn-soft px-2 text-sm text-warn">SAM</span>
                  )}
                </span>
                <span className="text-sm text-muted">{t("daily.age", { years: child.age })}</span>
              </span>
              {markButton(child.id, child.name, "yes")}
              {markButton(child.id, child.name, "no")}
            </li>
          ))}
        </ul>

        <div className="sticky bottom-[60px] -mx-4 border-t border-line bg-card p-4">
          <button type="button" className="btn-primary" onClick={save}>
            {t(date === today ? "daily.save" : "daily.save_day")}
          </button>
          {dirty && <p className="mt-2 text-center font-semibold text-warn">{t("daily.unsaved")}</p>}
        </div>
      </Main>
    </Screen>
  );
}
