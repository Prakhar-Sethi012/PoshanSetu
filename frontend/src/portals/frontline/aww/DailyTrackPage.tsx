import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { useSettings } from "../../../core/settings/SettingsContext";
import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { QrInput } from "../../../core/ui/capture";
import { Notice } from "../../../core/ui/forms";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { HoldButton, HoldCircle } from "../../../core/ui/proof";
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
      verifyKey={scopedKey(principal, `verify:${date}`)}
      onDate={setDate}
    />
  );
}

interface DaySheetProps {
  date: string;
  today: string;
  storageKey: string;
  verifyKey: string;
  onDate: (date: string) => void;
}

type Check = "card" | "parent";

function DaySheet({ date, today, storageKey, verifyKey, onDate }: DaySheetProps) {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const toast = useToast();
  const [params, setParams] = useSearchParams();
  const [day, setDay] = useState<DayRecord>(() => readJson(storageKey, EMPTY_DAY));
  const [dirty, setDirty] = useState(false);
  const [checked, setChecked] = useState<Record<string, Check>>(() => readJson(verifyKey, {}));
  const [open, setOpen] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const locked = date < today;
  const verifiedIds = IDS.filter((id) => checked[id]);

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

  const verify = (id: string, how: Check) => {
    const next = { ...checked, [id]: how };
    if (!writeJson(verifyKey, next)) return toast(t("storage", { ns: "errors" }));
    setChecked(next);
    setOpen(null);
    setCode("");
    toast(t("daily.verified_toast"));
  };

  const goTo = (days: number) => {
    if (dirty && !save()) return;
    onDate(shiftDay(date, days));
  };

  const markButton = (id: string, name: string, mark: Mark) => (
    <HoldCircle
      label={t(`daily.${mark}`, { name })}
      icon={mark === "yes" ? "check" : "close"}
      tone={mark}
      chosen={day[kind][id] === mark}
      disabled={locked || !checked[id]}
      onDone={() => change(setMark(day, kind, id, mark))}
    />
  );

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

        {locked ? (
          <Notice tone="grey" icon="lock">
            {t("daily.locked")}
          </Notice>
        ) : (
          <>
            <Notice tone={verifiedIds.length === IDS.length ? "ok" : "warn"} icon="id">
              {t("daily.verify_note", { done: verifiedIds.length, total: IDS.length })}
            </Notice>
            <button
              type="button"
              className="btn-outline"
              disabled={verifiedIds.length === 0}
              onClick={() => change(markAll(day, kind, verifiedIds))}
            >
              <Icon name="check" size={20} />
              {t(`daily.all_${kind}`)}
            </button>
          </>
        )}
        <p className="text-center font-semibold" aria-live="polite">
          {t("daily.summary", { yes: sum.yes, no: sum.no, left: sum.left })}
        </p>

        <ul className="flex flex-col gap-2">
          {DEMO_CHILDREN.map((child) => (
            <li key={child.id} className="card flex flex-col px-3 py-2">
              <div className="flex min-h-[56px] items-center gap-3">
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
                  {checked[child.id] ? (
                    <span className="flex items-center gap-1 text-sm font-semibold text-ok">
                      <Icon name="check" size={16} />
                      {t(`daily.by_${checked[child.id]}`)}
                    </span>
                  ) : (
                    !locked && (
                      <button
                        type="button"
                        className="mt-1 flex min-h-[40px] items-center gap-1 rounded-lg border-2 border-brand-dark px-2 text-sm font-bold text-ink"
                        aria-expanded={open === child.id}
                        onClick={() => {
                          setOpen(open === child.id ? null : child.id);
                          setCode("");
                        }}
                      >
                        <Icon name="id" size={16} />
                        {t("daily.verify")}
                      </button>
                    )
                  )}
                </span>
                {markButton(child.id, child.name, "yes")}
                {markButton(child.id, child.name, "no")}
              </div>
              {open === child.id && (
                <div className="mt-2 flex flex-col gap-3 border-t border-line pt-3">
                  <p className="font-semibold">{t("daily.verify_how", { name: child.name })}</p>
                  <QrInput kind="C" label={t("daily.scan_card")} value={code} onChange={setCode} />
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={!code}
                    onClick={() => verify(child.id, "card")}
                  >
                    {t("daily.card_ok")}
                  </button>
                  <p className="text-center text-sm text-muted">{t("daily.or")}</p>
                  <HoldButton label={t("daily.parent_ok")} icon="people" onDone={() => verify(child.id, "parent")} />
                </div>
              )}
            </li>
          ))}
        </ul>

        {!locked && (
          <div className="sticky bottom-[60px] -mx-4 border-t border-line bg-card p-4">
            <button type="button" className="btn-primary" onClick={save}>
              {t("daily.save")}
            </button>
            {dirty && <p className="mt-2 text-center font-semibold text-warn">{t("daily.unsaved")}</p>}
          </div>
        )}
      </Main>
    </Screen>
  );
}
