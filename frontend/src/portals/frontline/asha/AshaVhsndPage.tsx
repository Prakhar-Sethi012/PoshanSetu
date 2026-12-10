import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import {
  addAwwNewCaseFlag,
  toggleVhsndMobilized,
  usePortalState,
} from "../../../api/mocks/portalState";
import type {
  CaseListResponse,
  CommunityMuacApi,
  FrontlineFlagApi,
  VhsndItemApi,
} from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { newEventId } from "../../../core/outbox";
import { Choices, Notice, readNumber, Tag, TextField } from "../../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { toDateKey } from "../aww/dates";

type VhsndTab = "due" | "flag" | "muac";

export default function AshaVhsndPage() {
  const { t } = useTranslation(["common", "errors"]);
  const [params] = useSearchParams();
  const initialTab = (params.get("tab") as VhsndTab | null) ?? "due";
  const [tab, setTab] = useState<VhsndTab>(
    ["due", "flag", "muac"].includes(initialTab) ? initialTab : "due",
  );

  const principal = usePrincipal();
  const portal = usePortalState();
  const toast = useToast();
  const submit = useSubmit();
  const today = toDateKey(new Date());

  // Flag New Pregnancy / Home Birth state
  const [flagKind, setFlagKind] = useState<"NEW_PREGNANCY" | "HOME_BIRTH">("NEW_PREGNANCY");
  const [motherName, setMotherName] = useState("");
  const [guardianName, setGuardianName] = useState("");
  const [village, setVillage] = useState("Porla (538401)");
  const [eventDate, setEventDate] = useState(today);
  const [birthWeight, setBirthWeight] = useState("");
  const [flagNotes, setFlagNotes] = useState("");
  const [flagError, setFlagError] = useState<string | null>(null);

  // Community MUAC Screening state
  const [muacPid, setMuacPid] = useState("PS-GDC-515A1C");
  const [muacCm, setMuacCm] = useState("");
  const [muacErr, setMuacErr] = useState<string | null>(null);

  const [mobilizedOverrides, setMobilizedOverrides] = useState<Record<string, boolean>>({});
  const [togglingId, setTogglingId] = useState<string | null>(null);

  const [result, reload] = useLoad("asha-vhsnd", async () => {
    const [casesRes, vhsndItems, flagsList] = await Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200").catch(() => ({
        items: [],
        total: 0,
        limit: 50,
        offset: 0,
      })),
      apiClient.get<VhsndItemApi[]>("/api/v1/asha/vhsnd").catch(() => []),
      apiClient.get<FrontlineFlagApi[]>("/api/v1/asha/flags").catch(() => []),
    ]);
    return { cases: casesRes.items, vhsndItems, flagsList };
  });

  const parsedMuac = readNumber(muacCm, 5, 30);
  const previewBand =
    parsedMuac !== null && !Number.isNaN(parsedMuac)
      ? parsedMuac < 11.5
        ? "RED"
        : parsedMuac <= 12.5
          ? "AMBER"
          : "GREEN"
      : null;

  const submitFlag = () => {
    if (!motherName.trim()) return setFlagError(t("name", { ns: "errors" }));
    const bw = flagKind === "HOME_BIRTH" ? readNumber(birthWeight, 0.3, 7) : null;
    if (flagKind === "HOME_BIRTH" && birthWeight.trim() && (bw === null || Number.isNaN(bw))) {
      return setFlagError(t("number", { ns: "errors" }));
    }
    setFlagError(null);

    void submit.run(async () => {
      let urgent = false;
      if (flagKind === "HOME_BIRTH" && bw !== null && !Number.isNaN(bw)) {
        const evalRes = await apiClient.post<{ requires_express_lane: boolean }>(
          "/api/v1/clinical/evaluate-birth",
          {
            pseudonym_id: `PS-NEW-${newEventId().slice(0, 6).toUpperCase()}`,
            source_record_id: `HB-${newEventId()}`,
            awc_id: "AWC-GDC-001",
            village_lgd_code: principal.village_lgd_code ?? "538401",
            delivery_date: eventDate || today,
            birth_weight_kg: bw,
          },
        );
        urgent = evalRes.requires_express_lane || bw < 2.5;
      }

      await apiClient.post<FrontlineFlagApi>("/api/v1/asha/flags", {
        flag_type: flagKind,
        awc_id: "AWC-GDC-001",
        village_lgd_code: principal.village_lgd_code ?? "538401",
        mother_name: motherName.trim(),
        husband_name: guardianName.trim() || undefined,
        event_date: eventDate || today,
        birth_weight_kg: bw !== null && !Number.isNaN(bw) ? bw : undefined,
        notes: flagNotes.trim() || undefined,
        // One flag per send: the server keeps the single entry, already marked urgent when needed.
        urgent,
        village: village.trim() || "Porla",
      });
      setMotherName("");
      setGuardianName("");
      setBirthWeight("");
      setFlagNotes("");
      toast(t("asha.flag_sent_toast"));
      reload();
    });
  };

  const submitMuac = (childName: string) => {
    if (parsedMuac === null || Number.isNaN(parsedMuac)) {
      return setMuacErr(t("number", { ns: "errors" }));
    }
    setMuacErr(null);
    void submit.run(async () => {
      const pid = muacPid.trim() || "PS-GDC-CUSTOM";
      // One screening is one record: the server saves it once, with the child's name.
      const saved = await apiClient.post<CommunityMuacApi>("/api/v1/asha/muac-screenings", {
        pseudonym_id: pid,
        child_name: childName,
        muac_cm: parsedMuac,
      });
      if (saved.band === "RED") {
        addAwwNewCaseFlag({
          kind: "HOME_BIRTH",
          mother_name: `${childName} (${saved.pseudonym_id})`,
          guardian_name: "ASHA Community MUAC < 11.5 cm",
          village: "Porla (538401)",
          event_date: today,
          birth_weight_kg: null,
          notes: `Urgent MUAC ${saved.muac_cm.toFixed(1)} cm RED band`,
          urgent: true,
          flagged_by: principal.user_id,
        });
        toast(t("asha.muac_red_alert"));
      } else {
        toast(t("asha.muac_saved"));
      }
      setMuacCm("");
      reload();
    });
  };

  return (
    <Screen nav>
      <Header title={t("asha.vhsnd_title")} backTo="/asha/home" action={<LanguageSelect />} />
      <Main>
        <div className="grid grid-cols-3 gap-1.5" role="tablist">
          {(
            [
              ["due", "asha.vhsnd_due"],
              ["flag", "asha.flag_tab"],
              ["muac", "asha.muac_tab"],
            ] as Array<[VhsndTab, string]>
          ).map(([key, labelKey]) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={tab === key}
              className={`min-h-[48px] rounded-full border-2 px-2 text-xs font-semibold leading-tight ${
                tab === key
                  ? "border-brand-dark bg-brand-dark text-white"
                  : "border-line bg-card text-ink"
              }`}
              onClick={() => setTab(key)}
            >
              {t(labelKey)}
            </button>
          ))}
        </div>

        <LoadView result={result} reload={reload}>
          {({ cases, vhsndItems }) => {
            const baseRows =
              vhsndItems.length > 0
                ? vhsndItems.map((v) => ({
                    id: v.mobilization_id,
                    name:
                      portal.vhsndDue.find((p) => p.id === v.mobilization_id)?.name ??
                      v.pseudonym_id,
                    pseudonym_id: v.pseudonym_id,
                    awc_id: v.awc_id,
                    detail: v.due_detail ?? v.due_category,
                    mobilized:
                      v.mobilization_id in mobilizedOverrides
                        ? mobilizedOverrides[v.mobilization_id]
                        : v.mobilized,
                  }))
                : portal.vhsndDue.map((v) => ({
                    ...v,
                    mobilized:
                      v.id in mobilizedOverrides ? mobilizedOverrides[v.id] : v.mobilized,
                  }));
            const mobilizedCount = baseRows.filter((row) => row.mobilized).length;
            const pendingCount = baseRows.length - mobilizedCount;

            const handleToggleMobilize = async (id: string, currentlyMobilized: boolean) => {
              const optimisticNext = !currentlyMobilized;
              setTogglingId(id);
              setMobilizedOverrides((prev) => ({ ...prev, [id]: optimisticNext }));
              toggleVhsndMobilized(id, optimisticNext);
              try {
                const updated = await apiClient.post<VhsndItemApi>(
                  `/api/v1/asha/vhsnd/${encodeURIComponent(id)}/toggle`,
                  {},
                );
                if (typeof updated?.mobilized === "boolean") {
                  setMobilizedOverrides((prev) => ({ ...prev, [id]: updated.mobilized }));
                  toggleVhsndMobilized(id, updated.mobilized);
                  toast(updated.mobilized ? "Marked mobilized" : "Marked pending");
                }
                if (apiClient.getMode() === "live") {
                  reload();
                }
              } catch (err) {
                if (apiClient.getMode() === "live") {
                  // Revert optimistic state in live mode so UI never pretends unpersisted changes succeeded.
                  setMobilizedOverrides((prev) => ({ ...prev, [id]: currentlyMobilized }));
                  toggleVhsndMobilized(id, currentlyMobilized);
                  toast(err instanceof Error && err.message ? err.message : "Could not update mobilization status");
                }
              } finally {
                setTogglingId(null);
              }
            };

            const selectedChild = cases.find((c) => c.pseudonym_id === muacPid);
            const selectedName =
              selectedChild && "child_name" in selectedChild && selectedChild.child_name
                ? selectedChild.child_name
                : muacPid;

            if (tab === "due") {
              return (
                <>
                  <section className="card grid grid-cols-2 gap-2 p-3 text-center">
                    <div className="rounded-xl bg-ok-soft p-2">
                      <span className="block text-xl font-bold text-ok" data-testid="vhsnd-mobilized-count">
                        {mobilizedCount} / {baseRows.length}
                      </span>
                      <span className="text-xs font-semibold text-ok">Mobilized</span>
                    </div>
                    <div className="rounded-xl bg-warn-soft p-2">
                      <span className="block text-xl font-bold text-warn">{pendingCount}</span>
                      <span className="text-xs font-semibold text-warn">Due / Pending</span>
                    </div>
                  </section>
                  <SectionTitle icon="calendar">{t("asha.vhsnd_due")}</SectionTitle>
                  {baseRows.map((row) => (
                    <article key={row.id} className="card flex items-center justify-between gap-3 p-4">
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <p className="font-bold">{row.name}</p>
                          <Tag tone={row.mobilized ? "ok" : "warn"}>
                            {row.mobilized ? "Mobilized" : "Pending"}
                          </Tag>
                        </div>
                        <p className="text-sm text-muted">
                          {row.pseudonym_id} · {row.awc_id}
                        </p>
                        <p className="mt-1 text-sm">{row.detail}</p>
                      </div>
                      <button
                        type="button"
                        disabled={togglingId === row.id}
                        className={row.mobilized ? "btn-outline w-auto shrink-0 text-xs" : "btn-primary w-auto shrink-0 text-xs"}
                        onClick={() => void handleToggleMobilize(row.id, row.mobilized)}
                      >
                        {t(row.mobilized ? "asha.mobilized_done" : "asha.mark_mobilized")}
                      </button>
                    </article>
                  ))}
                </>
              );
            }

            if (tab === "flag") {
              return (
                <>
                  <section className="card flex flex-col gap-4 p-4">
                    <h2 className="font-bold">{t("asha.flag_birth_preg")}</h2>
                    <Choices
                      label={t("asha.flag_kind")}
                      value={flagKind}
                      options={[
                        { value: "NEW_PREGNANCY", label: t("asha.flag_NEW_PREGNANCY") },
                        { value: "HOME_BIRTH", label: t("asha.flag_HOME_BIRTH") },
                      ]}
                      onChange={setFlagKind}
                    />
                    <TextField
                      label={`${t("add.mother_name")} *`}
                      value={motherName}
                      onChange={(e) => setMotherName(e.target.value)}
                    />
                    <TextField
                      label={t("add.husband")}
                      value={guardianName}
                      onChange={(e) => setGuardianName(e.target.value)}
                    />
                    <TextField
                      label={t("extra.village")}
                      value={village}
                      onChange={(e) => setVillage(e.target.value)}
                    />
                    <TextField
                      label={t("person.date")}
                      type="date"
                      max={today}
                      value={eventDate}
                      onChange={(e) => setEventDate(e.target.value)}
                    />
                    {flagKind === "HOME_BIRTH" && (
                      <TextField
                        label={t("birth.weight")}
                        inputMode="decimal"
                        value={birthWeight}
                        onChange={(e) => setBirthWeight(e.target.value)}
                      />
                    )}
                    <TextField
                      label={t("close.notes")}
                      value={flagNotes}
                      onChange={(e) => setFlagNotes(e.target.value)}
                    />
                    <FieldError id="flag-err">{flagError ?? submit.error}</FieldError>
                    <button
                      type="button"
                      className="btn-primary"
                      disabled={submit.busy}
                      onClick={submitFlag}
                    >
                      {t("asha.send_to_aww_queue")}
                    </button>
                  </section>

                  {portal.awwFlags.length > 0 && (
                    <>
                      <SectionTitle icon="check">{t("asha.sent_aww_flags")}</SectionTitle>
                      {portal.awwFlags.map((flag) => (
                        <article key={flag.flag_id} className="card flex items-center justify-between gap-2 p-3.5">
                          <div>
                            <p className="font-bold">{flag.mother_name}</p>
                            <p className="text-xs text-muted">
                              {t(`asha.flag_${flag.kind}`)} · {flag.village} · {flag.event_date}
                            </p>
                          </div>
                          <Tag tone={flag.urgent ? "danger" : "ok"}>
                            {flag.urgent ? t("work.tab_urgent") : t("outbox.sent")}
                          </Tag>
                        </article>
                      ))}
                    </>
                  )}
                </>
              );
            }

            return (
              <>
                <section className="card flex flex-col gap-4 p-4">
                  <h2 className="font-bold">{t("asha.community_muac")}</h2>
                  <Notice tone="grey" icon="scale">
                    {t("asha.muac_non_overwrite_note")}
                  </Notice>
                  {cases.length > 0 && (
                    <label className="flex flex-col gap-1.5 font-semibold">
                      <span>{t("ration.child_select")}</span>
                      <select
                        className="field"
                        value={muacPid}
                        onChange={(e) => setMuacPid(e.target.value)}
                      >
                        {cases.map((c) => (
                          <option key={c.pseudonym_id} value={c.pseudonym_id}>
                            {"child_name" in c && c.child_name
                              ? `${c.child_name} (${c.pseudonym_id})`
                              : c.pseudonym_id}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                  <TextField
                    label={t("measure.arm")}
                    inputMode="decimal"
                    value={muacCm}
                    error={muacErr}
                    onChange={(e) => setMuacCm(e.target.value)}
                  />
                  {previewBand && (
                    <div className="flex items-center gap-2">
                      <Tag
                        tone={
                          previewBand === "RED"
                            ? "danger"
                            : previewBand === "AMBER"
                              ? "warn"
                              : "ok"
                        }
                      >
                        {t(`asha.muac_band_${previewBand}`)}
                      </Tag>
                    </div>
                  )}
                  {previewBand === "RED" && (
                    <Notice tone="danger" icon="warning">
                      {t("asha.muac_red_alert")}
                    </Notice>
                  )}
                  <button
                    type="button"
                    className="btn-primary"
                    onClick={() => submitMuac(selectedName)}
                  >
                    {t("asha.save_muac_screening")}
                  </button>
                </section>

                {portal.muacScreenings.length > 0 && (
                  <>
                    <SectionTitle icon="list">{t("asha.recent_muac")}</SectionTitle>
                    {portal.muacScreenings.map((rec) => (
                      <article key={rec.screening_id} className="card flex items-center justify-between gap-2 p-3.5">
                        <div>
                          <p className="font-bold">
                            {rec.child_name} · {rec.muac_cm.toFixed(1)} cm
                          </p>
                          <p className="text-xs text-muted">{rec.pseudonym_id}</p>
                        </div>
                        <Tag
                          tone={
                            rec.band === "RED" ? "danger" : rec.band === "AMBER" ? "warn" : "ok"
                          }
                        >
                          {t(`asha.muac_band_${rec.band}`)}
                        </Tag>
                      </article>
                    ))}
                  </>
                )}
              </>
            );
          }}
        </LoadView>
      </Main>
    </Screen>
  );
}
