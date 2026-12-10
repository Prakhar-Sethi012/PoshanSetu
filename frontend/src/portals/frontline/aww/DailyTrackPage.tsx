import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { ApiError } from "../../../api/client";
import { phase3Client } from "../../../api/phase3Client";
import type { DailyTrackChildRow } from "../../../api/phase3Types";
import { useSettings } from "../../../core/settings/SettingsContext";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { QrInput } from "../../../core/ui/capture";
import { Notice } from "../../../core/ui/forms";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { HoldButton, HoldCircle } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { intlLocale } from "../../../i18n/languages";
import { TRACK_KINDS, type Mark, type TrackKind } from "./dailyTrack";
import { fromDateKey, shiftDay, toDateKey } from "./dates";

const KIND_ICON: Record<TrackKind, IconName> = {
  attendance: "check",
  snack: "cookie",
  meal: "bowl",
};

interface VerifyState {
  by: "CARD" | "PARENT";
  qr_payload?: string;
}

export default function DailyTrackPage() {
  const today = toDateKey(new Date());
  const [date, setDate] = useState(today);
  return <DaySheet key={date} date={date} today={today} onDate={setDate} />;
}

interface DaySheetProps {
  date: string;
  today: string;
  onDate: (date: string) => void;
}

function DaySheet({ date, today, onDate }: DaySheetProps) {
  const { t } = useTranslation(["common", "errors"]);
  const { language } = useSettings();
  const toast = useToast();
  const [params, setParams] = useSearchParams();

  const [children, setChildren] = useState<DailyTrackChildRow[]>([]);
  /** The day as last saved on the server: a saved "Yes" cannot be changed back to "No". */
  const [savedRows, setSavedRows] = useState<DailyTrackChildRow[]>([]);
  const [isCentreOpen, setIsCentreOpen] = useState(true);
  const [isPastLocked, setIsPastLocked] = useState(date < today);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [verified, setVerified] = useState<Record<string, VerifyState>>({});
  const [open, setOpen] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [parentConfirmed, setParentConfirmed] = useState(false);

  const loadDay = useCallback(async () => {
    setLoading(true);
    try {
      const res = await phase3Client.getDailyTrack(date);
      setChildren(res.children);
      setSavedRows(res.children);
      setIsCentreOpen(res.is_centre_open);
      setIsPastLocked(res.is_past_locked);
      const initialVer: Record<string, VerifyState> = {};
      for (const c of res.children) {
        if (c.verified_by === "CARD" || c.verified_by === "PARENT") {
          initialVer[c.pseudonym_id] = { by: c.verified_by };
        }
      }
      setVerified(initialVer);
      setDirty(false);
    } catch {
      toast(t("unknown", { ns: "errors" }));
    } finally {
      setLoading(false);
    }
  }, [date, t, toast]);

  useEffect(() => {
    void loadDay();
  }, [loadDay]);

  const locked = isPastLocked || !isCentreOpen;
  const verifiedIds = children
    .filter((c) => Boolean(verified[c.pseudonym_id]))
    .map((c) => c.pseudonym_id);

  const requested = params.get("tab") as TrackKind | null;
  const kind: TrackKind =
    requested && TRACK_KINDS.includes(requested) ? requested : "attendance";

  const countFor = (k: TrackKind) => {
    let yes = 0;
    for (const c of children) {
      const val =
        k === "attendance"
          ? c.attendance
          : k === "snack"
            ? c.morning_snack
            : c.hot_cooked_meal;
      if (val) yes += 1;
    }
    return { yes, no: children.length - yes, left: 0, total: children.length };
  };

  const sum = countFor(kind);
  const number = new Intl.NumberFormat(intlLocale(language));
  const dateText = new Intl.DateTimeFormat(intlLocale(language), {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  }).format(fromDateKey(date));

  const setChildMark = (pid: string, k: TrackKind, mark: Mark) => {
    const val = mark === "yes";
    const saved = savedRows.find((row) => row.pseudonym_id === pid);
    const savedYes = Boolean(
      saved && (k === "attendance" ? saved.attendance : k === "snack" ? saved.morning_snack : saved.hot_cooked_meal),
    );
    if (savedYes && !val) return;
    setChildren((prev) =>
      prev.map((c) => {
        if (c.pseudonym_id !== pid) return c;
        if (k === "attendance") return { ...c, attendance: val };
        if (k === "snack") return { ...c, morning_snack: val };
        return { ...c, hot_cooked_meal: val };
      }),
    );
    setDirty(true);
  };

  const markAllVerified = () => {
    setChildren((prev) =>
      prev.map((c) => {
        if (!verified[c.pseudonym_id]) return c;
        if (kind === "attendance") return { ...c, attendance: true };
        if (kind === "snack") return { ...c, morning_snack: true };
        return { ...c, hot_cooked_meal: true };
      }),
    );
    setDirty(true);
  };

  const save = async () => {
    const items = children
      .filter((c) => Boolean(verified[c.pseudonym_id]))
      .map((c) => ({
        pseudonym_id: c.pseudonym_id,
        verified_by: verified[c.pseudonym_id].by,
        qr_payload: verified[c.pseudonym_id].qr_payload,
        attendance: c.attendance,
        morning_snack: c.morning_snack,
        hot_cooked_meal: c.hot_cooked_meal,
      }));
    if (items.length === 0) return true;
    setSaving(true);
    try {
      const res = await phase3Client.saveDailyTrack({ track_date: date, items });
      setChildren(res.children);
      setSavedRows(res.children);
      setDirty(false);
      toast(t("daily.saved"));
      return true;
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        if (err.code === "CENTRE_CLOSED") {
          toast("Centre not marked open for today");
        } else if (err.code === "PAST_DATE_LOCKED") {
          toast("This day is over. It can be seen but not changed.");
        } else if (err.code === "QR_CARD_REVOKED" || err.code === "QR_CHILD_MISMATCH") {
          toast("QR card is revoked or does not match this child");
        } else {
          toast(String(err.detail ?? "Conflict saving daily track"));
        }
      } else {
        toast(t("unknown", { ns: "errors" }));
      }
      return false;
    } finally {
      setSaving(false);
    }
  };

  const verify = (id: string, by: "CARD" | "PARENT", qrPayload?: string) => {
    setVerified((prev) => ({
      ...prev,
      [id]: { by, qr_payload: qrPayload },
    }));
    setOpen(null);
    setCode("");
    setDirty(true);
    toast(t("daily.verified_toast"));
  };

  const goTo = async (days: number) => {
    if (dirty && !locked) {
      const ok = await save();
      if (!ok) return;
    }
    onDate(shiftDay(date, days));
  };

  const ageYears = (dobIso: string) => {
    const diff = Date.now() - Date.parse(dobIso);
    return Math.max(3, Math.floor(diff / (365.25 * 86_400_000)));
  };

  const markButton = (child: DailyTrackChildRow, mark: Mark) => {
    const current =
      kind === "attendance"
        ? child.attendance
        : kind === "snack"
          ? child.morning_snack
          : child.hot_cooked_meal;
    const isChosen = mark === "yes" ? current : !current && Boolean(verified[child.pseudonym_id]);
    const saved = savedRows.find((row) => row.pseudonym_id === child.pseudonym_id);
    const savedYes = Boolean(
      saved && (kind === "attendance" ? saved.attendance : kind === "snack" ? saved.morning_snack : saved.hot_cooked_meal),
    );
    return (
      <HoldCircle
        label={t(`daily.${mark}`, { name: child.child_name })}
        icon={mark === "yes" ? "check" : "close"}
        tone={mark}
        chosen={isChosen}
        disabled={locked || !verified[child.pseudonym_id] || savedYes}
        onDone={() => setChildMark(child.pseudonym_id, kind, mark)}
      />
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
          <button
            type="button"
            className="tap"
            aria-label={t("daily.prev")}
            onClick={() => void goTo(-1)}
          >
            <Icon name="left" />
          </button>
          <span className="font-semibold">{dateText}</span>
          <button
            type="button"
            className="tap disabled:opacity-40"
            aria-label={t("daily.next")}
            disabled={date >= today}
            onClick={() => void goTo(1)}
          >
            <Icon name="right" />
          </button>
        </div>
      </Header>
      <Main>
        <Notice tone="grey" icon="help">
          Showing children aged 3–6 years enrolled for daily preschool snacks &amp; hot meals (under-3s receive Take-Home Ration).
        </Notice>
        <div className="grid grid-cols-3 gap-2" role="tablist">
          {TRACK_KINDS.map((item) => {
            const itemSum = countFor(item);
            return (
              <button
                key={item}
                type="button"
                role="tab"
                aria-selected={item === kind}
                className={`flex min-h-[84px] flex-col items-center justify-center rounded-2xl border-2 ${
                  item === kind
                    ? "border-brand-dark bg-brand-soft"
                    : "border-line bg-card"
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

        {isPastLocked ? (
          <Notice tone="grey" icon="lock">
            {t("daily.locked")}
          </Notice>
        ) : !isCentreOpen ? (
          <Notice tone="warn" icon="warning">
            Centre not marked open for today
          </Notice>
        ) : (
          <>
            <Notice
              tone={verifiedIds.length === children.length ? "ok" : "warn"}
              icon="id"
            >
              {t("daily.verify_note", {
                done: verifiedIds.length,
                total: children.length,
              })}
            </Notice>
            <button
              type="button"
              className="btn-outline"
              disabled={verifiedIds.length === 0}
              onClick={markAllVerified}
            >
              <Icon name="check" size={20} />
              {t(`daily.all_${kind}`)}
            </button>
          </>
        )}

        <p className="text-center font-semibold" aria-live="polite">
          {t("daily.summary", { yes: sum.yes, no: sum.no, left: sum.left })}
        </p>

        {loading ? (
          <p role="status" className="text-center text-muted">
            {t("ui.loading")}
          </p>
        ) : (
          <ul className="flex flex-col gap-2">
            {children.map((child) => {
              const ver = verified[child.pseudonym_id];
              return (
                <li key={child.pseudonym_id} className="card flex flex-col px-3 py-2">
                  <div className="flex min-h-[56px] items-center gap-3">
                    <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
                      {child.child_name[0] ?? "?"}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block font-bold">{child.child_name}</span>
                      <span className="text-sm text-muted">
                        {t("daily.age", { years: ageYears(child.dob) })}
                      </span>
                      {ver ? (
                        <span className="flex items-center gap-1 text-sm font-semibold text-ok">
                          <Icon name="check" size={16} />
                          {t(`daily.by_${ver.by === "CARD" ? "card" : "parent"}`)}
                        </span>
                      ) : (
                        !locked && (
                          <button
                            type="button"
                            className="mt-1 flex min-h-[40px] items-center gap-1 rounded-lg border-2 border-brand-dark px-2 text-sm font-bold text-ink"
                            aria-expanded={open === child.pseudonym_id}
                            onClick={() => {
                              setOpen(
                                open === child.pseudonym_id ? null : child.pseudonym_id,
                              );
                              setCode("");
                              setParentConfirmed(false);
                            }}
                          >
                            <Icon name="id" size={16} />
                            {t("daily.verify")}
                          </button>
                        )
                      )}
                    </span>
                    {markButton(child, "yes")}
                    {markButton(child, "no")}
                  </div>
                  {open === child.pseudonym_id && (
                    <div className="mt-2 flex flex-col gap-3 border-t border-line pt-3">
                      <p className="font-semibold">
                        {t("daily.verify_how", { name: child.child_name })}
                      </p>
                      <QrInput
                        kind="C"
                        label={t("daily.scan_card")}
                        value={code}
                        onChange={setCode}
                      />
                      <button
                        type="button"
                        className="btn-primary"
                        disabled={!code}
                        onClick={() => verify(child.pseudonym_id, "CARD", code)}
                      >
                        {t("daily.card_ok")}
                      </button>
                      <p className="text-center text-sm text-muted">{t("daily.or")}</p>
                      <label className="flex items-start gap-2 rounded-xl border border-line bg-base/40 p-2.5 text-sm font-semibold">
                        <input
                          type="checkbox"
                          className="mt-0.5 h-5 w-5"
                          checked={parentConfirmed}
                          onChange={(e) => setParentConfirmed(e.target.checked)}
                        />
                        <span>Confirm parent or guardian is physically present with {child.child_name}</span>
                      </label>
                      <HoldButton
                        label={t("daily.parent_ok")}
                        icon="people"
                        disabled={!parentConfirmed}
                        onDone={() => {
                          setParentConfirmed(false);
                          verify(child.pseudonym_id, "PARENT");
                        }}
                      />
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        )}

        {!locked && (
          <div className="sticky bottom-[60px] -mx-4 border-t border-line bg-card p-4">
            <button
              type="button"
              className="btn-primary disabled:opacity-50"
              disabled={saving || !dirty}
              onClick={() => void save()}
            >
              {t("daily.save")}
            </button>
            {dirty && (
              <p className="mt-2 text-center font-semibold text-warn">
                {t("daily.unsaved")}
              </p>
            )}
          </div>
        )}
      </Main>
    </Screen>
  );
}
