import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { getBeneficiaryImmunizations } from "../../api/phase4Client";
import type { BeneficiaryImmunizationsResponse } from "../../api/phase4Types";
import { phase3Client } from "../../api/phase3Client";
import type {
  BeneficiaryDashboardResponse,
  MemberDashboardCard,
} from "../../api/phase3Types";
import { Row, Tag } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { Empty, Main, SectionTitle } from "../../core/ui/layout";
import { useDateText } from "../frontline/ChildPages";
import { FamilyHeader, FamilyNav } from "./CitizenPages";

function uiCategory(member: MemberDashboardCard): string {
  if (member.category === "PREGNANT") return "pregnant";
  if (member.category === "LACTATING") return "lactating";
  if (member.category === "ADOLESCENT") return "adolescent";
  if (member.daily_track_summary) return "preschool";
  const ageDays = (Date.now() - Date.parse(member.dob)) / 86_400_000;
  if (ageDays < 183) return "infant";
  if (ageDays < 1096) return "toddler";
  return "preschool";
}

const CATEGORY_ICON: Record<string, IconName> = {
  pregnant: "heart",
  lactating: "heart",
  infant: "user",
  toddler: "user",
  preschool: "bowl",
  adolescent: "user",
};

export function FamilyDashboardPage() {
  const { t } = useTranslation("common");
  const [params, setParams] = useSearchParams();
  const [dash, setDash] = useState<BeneficiaryDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void phase3Client
      .getBeneficiaryDashboard()
      .then(setDash)
      .catch(() => setDash({ account_id: "", member_count: 0, members: [] }))
      .finally(() => setLoading(false));
  }, []);

  const members = dash?.members ?? [];
  const selectedPid = params.get("member");
  const member =
    members.find((m) => m.pseudonym_id === selectedPid) ?? members[0] ?? null;

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      <FamilyHeader />
      <Main>
        <div className="flex items-center justify-between">
          <h2 className="font-bold">{t("fdash.members")}</h2>
          <span className="text-sm text-muted">
            {t("fdash.linked", { count: members.length, max: 5 })}
          </span>
        </div>

        {loading ? (
          <p role="status">{t("ui.loading")}</p>
        ) : !member ? (
          <Empty>No household members linked yet.</Empty>
        ) : (
          <>
            <div
              className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1"
              role="tablist"
              aria-label={t("fdash.members")}
            >
              {members.map((item) => {
                const cat = uiCategory(item);
                return (
                  <button
                    key={item.pseudonym_id}
                    type="button"
                    role="tab"
                    aria-selected={item.pseudonym_id === member.pseudonym_id}
                    className={`flex min-h-[56px] shrink-0 flex-col items-start justify-center rounded-xl border-2 px-3 text-left ${
                      item.pseudonym_id === member.pseudonym_id
                        ? "border-brand-dark bg-brand-soft"
                        : "border-line bg-card"
                    }`}
                    onClick={() =>
                      setParams({ member: item.pseudonym_id }, { replace: true })
                    }
                  >
                    <span className="font-bold leading-tight">
                      {item.full_name.split(" ")[0]}
                    </span>
                    <span className="text-xs text-muted">
                      {t(`fdash.cat_${cat}`)}
                    </span>
                  </button>
                );
              })}
            </div>
            <MemberCard member={member} />
            <MemberServices member={member} />
          </>
        )}
      </Main>
      <FamilyNav active="services" />
    </div>
  );
}

function MemberCard({ member }: { member: MemberDashboardCard }) {
  const { t } = useTranslation("common");
  const cat = uiCategory(member);
  return (
    <section className="card flex items-center gap-3 p-4">
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-brand-dark">
        <Icon name={CATEGORY_ICON[cat] ?? "user"} size={24} />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block break-words text-lg font-bold">
          {member.full_name}
        </span>
        <span className="block text-sm text-muted">
          {member.awc_id} · {member.pseudonym_id}
        </span>
      </span>
      <Tag tone="ok">{t(`fdash.cat_${cat}`)}</Tag>
    </section>
  );
}

function MemberServices({ member }: { member: MemberDashboardCard }) {
  const dateText = useDateText();
  const cat = uiCategory(member);

  return (
    <>
      {member.maternal_profile && (
        <>
          <SectionTitle icon="heart">Maternal Profile</SectionTitle>
          <section className="card px-4 py-1">
            <Row
              label="Status"
              value={String(member.maternal_profile.status ?? "—")}
            />
            <Row
              label="Gestational Week"
              value={
                member.maternal_profile.gestational_week
                  ? `${member.maternal_profile.gestational_week}w`
                  : "—"
              }
            />
            <Row
              label="Hb (g/dL)"
              value={
                member.maternal_profile.hb_g_dl
                  ? String(member.maternal_profile.hb_g_dl)
                  : "—"
              }
            />
            <Row
              label="EDD"
              value={
                member.maternal_profile.edd_date
                  ? dateText(String(member.maternal_profile.edd_date))
                  : "—"
              }
            />
          </section>
        </>
      )}

      {member.recent_anc_visits.length > 0 && (
        <>
          <SectionTitle icon="calendar">Recent ANC Checkups</SectionTitle>
          <section className="card divide-y divide-line">
            {member.recent_anc_visits.map((v, idx) => (
              <div key={String(v.anc_visit_id ?? idx)} className="px-4 py-2 text-sm">
                <p className="font-bold">{dateText(String(v.visit_date))}</p>
                <p className="text-muted">
                  Week {String(v.gestational_week ?? "—")} · Hb{" "}
                  {String(v.hb_g_dl ?? "—")} · BP {String(v.bp_mmhg ?? "—")}
                </p>
              </div>
            ))}
          </section>
        </>
      )}

      {member.birth_records.length > 0 && (
        <>
          <SectionTitle icon="heart">Birth Details</SectionTitle>
          <section className="card px-4 py-1">
            {member.birth_records.map((b, idx) => (
              <Row
                key={String(b.birth_id ?? idx)}
                label={dateText(String(b.delivery_date))}
                value={`${b.birth_weight_kg} kg`}
              />
            ))}
          </section>
        </>
      )}

      {member.daily_track_summary && (
        <>
          <SectionTitle icon="bowl">This Month at AWC</SectionTitle>
          <section className="card px-4 py-1">
            <Row
              label="Days Present"
              value={String(member.daily_track_summary.days_present ?? 0)}
            />
            <Row
              label="Morning Snacks"
              value={String(member.daily_track_summary.morning_snacks ?? 0)}
            />
            <Row
              label="Hot Cooked Meals"
              value={String(member.daily_track_summary.hot_cooked_meals ?? 0)}
            />
          </section>
        </>
      )}

      {cat === "adolescent" && member.latest_adolescent_assessment && (
        <>
          <SectionTitle icon="scale">Adolescent Health</SectionTitle>
          <section className="card px-4 py-1">
            <Row
              label="BMI"
              value={String(member.latest_adolescent_assessment.bmi ?? "—")}
            />
            <Row
              label="Hb (g/dL)"
              value={String(member.latest_adolescent_assessment.hb_g_dl ?? "—")}
            />
            <Row
              label="IFA Tablets"
              value={String(
                member.latest_adolescent_assessment.ifa_tablets_given ?? 0,
              )}
            />
          </section>
        </>
      )}

      {member.latest_measurement && (
        <>
          <SectionTitle icon="scale">Latest Growth Measurement</SectionTitle>
          <section className="card px-4 py-1">
            <Row
              label="Date"
              value={dateText(String(member.latest_measurement.measurement_date))}
            />
            <Row
              label="Weight / Height"
              value={`${member.latest_measurement.weight_kg} kg / ${member.latest_measurement.height_cm ?? "—"} cm`}
            />
            <Row
              label="WHZ / WAZ"
              value={`${member.latest_measurement.whz ?? "—"} / ${member.latest_measurement.waz ?? "—"}`}
            />
          </section>
        </>
      )}

      {member.recent_handovers.length > 0 && (
        <>
          <SectionTitle icon="box">Ration Handovers</SectionTitle>
          <section className="card divide-y divide-line">
            {member.recent_handovers.map((h, idx) => (
              <div
                key={String(h.handover_id ?? idx)}
                className="flex items-center justify-between px-4 py-2 text-sm"
              >
                <span className="font-semibold">
                  {String(h.item_type)} · {dateText(String(h.initiated_at))}
                </span>
                <Tag tone={h.status === "DISPUTED" ? "danger" : "ok"}>
                  {String(h.status)}
                </Tag>
              </div>
            ))}
          </section>
        </>
      )}

      {member.recent_cases.length > 0 && (
        <>
          <SectionTitle icon="warning">Active / Recent Cases</SectionTitle>
          <section className="card divide-y divide-line">
            {member.recent_cases.map((c, idx) => (
              <div
                key={String(c.case_id ?? idx)}
                className="flex items-center justify-between px-4 py-2 text-sm"
              >
                <span className="font-semibold">{String(c.case_id)}</span>
                <Tag tone="warn">{String(c.status)}</Tag>
              </div>
            ))}
          </section>
        </>
      )}
      <MemberImmunizationTimeline pseudonymId={member.pseudonym_id} />
    </>
  );
}

function MemberImmunizationTimeline({ pseudonymId }: { pseudonymId: string }) {
  const [data, setData] = useState<BeneficiaryImmunizationsResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setData(null);
    setError("");
    void getBeneficiaryImmunizations(pseudonymId)
      .then((response) => {
        if (active) setData(response);
      })
      .catch((loadError: unknown) => {
        if (active) {
          setError(loadError instanceof Error ? loadError.message : "Could not load vaccine records.");
        }
      });
    return () => {
      active = false;
    };
  }, [pseudonymId]);

  if (error) return <p role="alert" className="card p-4 text-sm text-danger">{error}</p>;
  if (!data) return <p role="status" className="card p-4 text-sm text-muted">Loading vaccination timeline…</p>;

  return (
    <>
      <SectionTitle icon="check">Vaccination progress</SectionTitle>
      <section className="card flex flex-col gap-3 p-4">
        <div className="flex flex-wrap gap-2 text-sm">
          <Tag tone="ok">Administered: {data.summary.administered}</Tag>
          <Tag tone="warn">Due: {data.summary.due}</Tag>
          <Tag tone={data.summary.overdue > 0 ? "danger" : "grey"}>Overdue: {data.summary.overdue}</Tag>
        </div>
        {data.records.map((record) => (
          <div key={record.immunization_id} className="flex items-center justify-between gap-2 border-t border-line pt-2 text-sm">
            <span className="min-w-0">
              <span className="block font-bold">{record.vaccine_code} · dose {record.dose_number}</span>
              <span className="text-muted">Due {record.due_date}{record.administered_date ? ` · Given ${record.administered_date}` : ""}</span>
            </span>
            <Tag tone={record.is_overdue ? "danger" : record.status === "ADMINISTERED" ? "ok" : "warn"}>
              {record.is_overdue ? "Overdue" : record.status}
            </Tag>
          </div>
        ))}
        {data.records.length === 0 && <p className="text-sm text-muted">No vaccination records are available.</p>}
      </section>
    </>
  );
}
