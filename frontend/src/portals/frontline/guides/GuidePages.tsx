import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type { DoNowChecklistResponse } from "../../../api/phase4Types";
import type { CaseListResponse, CaseWorklistItem } from "../../../api/types";
import { DoNowChecklistCard } from "../../../components/DoNowChecklistCard";
import { Icon } from "../../../core/ui/Icon";
import { Empty, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { namesOf } from "../people";
import { GUIDES, isGuide, readGuide, saveGuide } from "./guides";

type ConditionPillKey = "sam" | "diarrhoea" | "infant" | "mam" | "post-discharge" | "pw";

interface ConditionPreset {
  key: ConditionPillKey;
  label: string;
  mockTargetId: string;
  preset: DoNowChecklistResponse;
}

const CONDITION_PRESETS: ConditionPreset[] = [
  {
    key: "sam",
    label: "SAM Uncomplicated",
    mockTargetId: "SAM",
    preset: {
      pseudonym_id: "PROTOCOL-SAM",
      case_id: "CONDITION-SAM",
      condition_summary: "SAM_UNCOMPLICATED · PROTOCOL GUIDE",
      dropout_risk_pct: null,
      items: [
        {
          id: "proto-sam-supervisor-reweigh",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Confirm same-day Supervisor re-weighing",
          instruction: "Verify weight/height with Supervisor today before routine PHC referral.",
          priority: "HIGH",
          completed: false,
        },
        {
          id: "proto-sam-appetite-75",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Run weight-based Appetite Test (75% pass rule)",
          instruction:
            "Offer RUTF by weight (15g if <5kg -> pass >=11.25g; 30g if 5–9.9kg -> pass >=22.5g; 45g if >=10kg -> pass >=33.75g) and start AWC SNP.",
          priority: "HIGH",
          completed: false,
        },
      ],
    },
  },
  {
    key: "diarrhoea",
    label: "Diarrhoea Danger",
    mockTargetId: "DIARRHOEA",
    preset: {
      pseudonym_id: "PROTOCOL-DIARRHOEA",
      case_id: "CONDITION-DIARRHOEA",
      condition_summary: "DIARRHOEA / VOMITING · DANGER SIGN",
      dropout_risk_pct: null,
      items: [
        {
          id: "proto-ors-zinc-kit",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Provide ORS-Zinc kit & check dehydration",
          instruction: "Check sunken eyes, skin pinch, and dry mouth; start ORS immediately.",
          priority: "HIGH",
          completed: false,
        },
        {
          id: "proto-ors-post-stool",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Counsel mother on post-stool ORS dosing",
          instruction: "Explain giving ORS sips after every loose stool and continuing feeding.",
          priority: "HIGH",
          completed: false,
        },
      ],
    },
  },
  {
    key: "infant",
    label: "Infant <6m",
    mockTargetId: "INFANT",
    preset: {
      pseudonym_id: "PROTOCOL-INFANT-LT6M",
      case_id: "CONDITION-INFANT",
      condition_summary: "INFANT <6M · MUAC BLOCKED",
      dropout_risk_pct: null,
      items: [
        {
          id: "proto-infant-weight-oedema",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Weight & oedema check only (MUAC blocked <6m)",
          instruction:
            "Record unclothed weight and check bilateral pedal oedema; do not measure MUAC under 6 months.",
          priority: "HIGH",
          completed: false,
        },
        {
          id: "proto-infant-latch-feeds",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Verify breastfeeding latch & 8+ feeds/day",
          instruction:
            "Observe positioning/attachment and confirm exclusive breastfeeding without water or top-feeds.",
          priority: "HIGH",
          completed: false,
        },
      ],
    },
  },
  {
    key: "mam",
    label: "MAM / Faltering",
    mockTargetId: "MAM",
    preset: {
      pseudonym_id: "PROTOCOL-MAM",
      case_id: "CONDITION-MAM",
      condition_summary: "MAM · EARLY WARNING",
      dropout_risk_pct: null,
      items: [
        {
          id: "proto-mam-diet-recall",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "7-day dietary recall (meals + oil/protein)",
          instruction: "Check daily meal frequency and addition of oil, dal, eggs, or local protein.",
          priority: "MEDIUM",
          completed: false,
        },
        {
          id: "proto-mam-reweigh-7d",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Lock 7-day centre re-weighing date",
          instruction: "Schedule and record next weight check at the Anganwadi centre within 7 days.",
          priority: "MEDIUM",
          completed: false,
        },
      ],
    },
  },
  {
    key: "post-discharge",
    label: "Post-Discharge",
    mockTargetId: "POST-DISCHARGE",
    preset: {
      pseudonym_id: "PROTOCOL-POST-DISCHARGE",
      case_id: "CONDITION-POST-DISCHARGE",
      condition_summary: "POST_DISCHARGE_FOLLOWUP · 60-DAY WATCH",
      dropout_risk_pct: null,
      items: [
        {
          id: "proto-post-discharge-weight",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Compare today's weight vs NRC discharge weight",
          instruction:
            "Weigh child now; any drop below discharge weight triggers immediate relapse referral.",
          priority: "HIGH",
          completed: false,
        },
        {
          id: "proto-post-discharge-rutf",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Verify RUTF continuation & oedema check",
          instruction:
            "Confirm prescribed RUTF sachets are consumed and feet have zero pedal oedema.",
          priority: "HIGH",
          completed: false,
        },
      ],
    },
  },
  {
    key: "pw",
    label: "High-Risk ANC",
    mockTargetId: "PW",
    preset: {
      pseudonym_id: "PROTOCOL-PW-ANC",
      case_id: "CONDITION-PW-ANC",
      condition_summary: "PW_SEVERE_ANAEMIA · HIGH-RISK ANC",
      dropout_risk_pct: null,
      items: [
        {
          id: "proto-pw-ifa-stock",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Verify IFA tablet stock & daily intake",
          instruction: "Count remaining IFA tablets and check for side-effects or missed doses.",
          priority: "HIGH",
          completed: false,
        },
        {
          id: "proto-pw-anc-hb",
          layer: "PROTOCOL",
          badge_label: "Govt Protocol",
          title: "Book next PHC ANC checkup & Hb test",
          instruction: "Confirm transport and next ANC visit date with ANM/PHC.",
          priority: "HIGH",
          completed: false,
        },
      ],
    },
  },
];

/** All problem guides & Do-Now action checklist, for My Work -> Guides. */
export function GuideListPage() {
  const { t } = useTranslation("common");
  const [queue, setQueue] = useState<CaseWorklistItem[]>([]);
  const [selectedCaseId, setSelectedCaseId] = useState<string>("");
  const [selectedCondition, setSelectedCondition] = useState<ConditionPillKey>("sam");

  useEffect(() => {
    let active = true;
    void apiClient
      .get<CaseListResponse>("/api/v1/cases?limit=100")
      .then((res) => {
        if (!active) return;
        const open = (res.items ?? []).filter((item) => !item.status.startsWith("CLOSED_"));
        setQueue(open);
      })
      .catch(() => {
        if (active) setQueue([]);
      });
    return () => {
      active = false;
    };
  }, []);

  const selectedCase = queue.find((item) => item.case_id === selectedCaseId) ?? null;
  const activeCondition =
    CONDITION_PRESETS.find((item) => item.key === selectedCondition) ?? CONDITION_PRESETS[0];
  const useMockConditionEndpoint = !selectedCase && apiClient.getMode() === "mock";

  return (
    <Screen nav>
      <Header
        title={t("guide.title")}
        subtitle={t("guide.subtitle")}
        backTo="/home"
        action={<LanguageSelect />}
      />
      <Main>
        <section className="card flex flex-col gap-3 p-4">
          <label className="flex flex-col gap-1.5">
            <span className="text-sm font-bold text-ink">
              Select active child or beneficiary
            </span>
            <select
              className="field min-h-[46px]"
              value={selectedCaseId}
              onChange={(event) => setSelectedCaseId(event.target.value)}
            >
              <option value="">Quick condition filter (general)</option>
              {queue.map((item) => {
                const { name } = namesOf(item);
                return (
                  <option key={item.case_id} value={item.case_id}>
                    {name} ({item.case_id}) — {item.tier1_primary_flag.replace(/_/g, " ")}
                  </option>
                );
              })}
            </select>
          </label>

          {!selectedCase && (
            <div className="flex flex-wrap gap-1.5" role="group" aria-label="Quick condition filters">
              {CONDITION_PRESETS.map((pill) => {
                const active = pill.key === selectedCondition;
                return (
                  <button
                    key={pill.key}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setSelectedCondition(pill.key)}
                    className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors ${
                      active
                        ? "border-[#0B7F8A] bg-[#0B7F8A] text-white"
                        : "border-line bg-surface text-ink hover:border-[#0B7F8A]/50"
                    }`}
                  >
                    {pill.label}
                  </button>
                );
              })}
            </div>
          )}
        </section>

        {selectedCase ? (
          <DoNowChecklistCard
            idOrPseudonym={selectedCase.case_id}
            subjectName={`${namesOf(selectedCase).name} · ${selectedCase.pseudonym_id}`}
          />
        ) : useMockConditionEndpoint ? (
          <DoNowChecklistCard
            idOrPseudonym={activeCondition.mockTargetId}
            subjectName={`${activeCondition.label} — Condition Protocol`}
          />
        ) : (
          <DoNowChecklistCard
            presetChecklist={activeCondition.preset}
            subjectName={`${activeCondition.label} — Condition Protocol`}
          />
        )}

        <SectionTitle icon="list">{t("guide.subtitle")}</SectionTitle>
        <div className="flex flex-col gap-3">
          {GUIDES.map((id) => (
            <Link key={id} to={`/guides/${id}`} className="card flex min-h-[72px] items-center gap-3 p-3">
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

/** A guide shows only the "Do now" checklist for the child's condition; ticks are saved. */
export function GuidePage() {
  const { t } = useTranslation("common");
  const toast = useToast();
  const { id = "" } = useParams();
  const [params] = useSearchParams();
  const caseId = params.get("case") ?? "";
  const name = params.get("name") ?? "";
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

  const steps = t(`guide.${guide}.steps`, { returnObjects: true }) as string[];

  const toggle = (index: number) => {
    const done = record.done.includes(index) ? record.done.filter((n) => n !== index) : [...record.done, index];
    const value = { ...record, done, at: new Date().toISOString() };
    if (!saveGuide(guide, caseId, value)) return toast(t("storage", { ns: "errors" }));
    setRecord(value);
  };

  return (
    <Screen nav>
      <Header
        title={t(`guide.${guide}.name`)}
        subtitle={name ? t("guide.for", { name }) : t(`guide.${guide}.short`)}
        backTo="/guides"
        action={<LanguageSelect />}
      />
      <Main>
        {caseId && <DoNowChecklistCard idOrPseudonym={caseId} subjectName={name || undefined} />}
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
      </Main>
    </Screen>
  );
}
