import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router-dom";
import { Row, Tag } from "../../core/ui/forms";
import { Icon, type IconName } from "../../core/ui/Icon";
import { Main, SectionTitle } from "../../core/ui/layout";
import { useDateText } from "../frontline/ChildPages";
import { FamilyHeader, FamilyNav } from "./CitizenPages";
import { daysFromToday, FAMILY_MEMBERS, findMember, MAX_MEMBERS, type FamilyMember, type Step } from "./familyStore";

/**
 * The family's home: pick a linked member, then see the services for that member's category
 * (pregnant woman, lactating mother with baby, child by age group, adolescent girl).
 */
export function FamilyDashboardPage() {
  const { t } = useTranslation("common");
  const [params, setParams] = useSearchParams();
  const member = findMember(params.get("member"));
  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      <FamilyHeader />
      <Main>
        <div className="flex items-center justify-between">
          <h2 className="font-bold">{t("fdash.members")}</h2>
          <span className="text-sm text-muted">{t("fdash.linked", { count: FAMILY_MEMBERS.length, max: MAX_MEMBERS })}</span>
        </div>
        <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1" role="tablist" aria-label={t("fdash.members")}>
          {FAMILY_MEMBERS.map((item) => (
            <button
              key={item.pid}
              type="button"
              role="tab"
              aria-selected={item.pid === member.pid}
              className={`flex min-h-[56px] shrink-0 flex-col items-start justify-center rounded-xl border-2 px-3 text-left ${
                item.pid === member.pid ? "border-brand-dark bg-brand-soft" : "border-line bg-card"
              }`}
              onClick={() => setParams({ member: item.pid }, { replace: true })}
            >
              <span className="font-bold leading-tight">{item.name.split(" ")[0]}</span>
              <span className="text-xs text-muted">{t(`fdash.cat_${item.category}`)}</span>
            </button>
          ))}
        </div>
        <MemberCard member={member} />
        <MemberServices member={member} />
      </Main>
      <FamilyNav active="services" />
    </div>
  );
}

const CATEGORY_ICON: Record<FamilyMember["category"], IconName> = {
  pregnant: "heart",
  lactating: "heart",
  infant: "user",
  toddler: "user",
  preschool: "bowl",
  adolescent: "user",
};

function MemberCard({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const stage =
    member.category === "pregnant"
      ? t("fdash.weeks", { count: Number(member.stage) })
      : member.category === "lactating"
        ? t("fdash.mother_of", { name: member.stage })
        : member.stage;
  return (
    <section className="card flex items-center gap-3 p-4">
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-brand-dark">
        <Icon name={CATEGORY_ICON[member.category]} size={24} />
      </span>
      <span className="min-w-0 flex-1">
        <span className="block break-words text-lg font-bold">{member.name}</span>
        <span className="block text-sm text-muted">{stage}</span>
      </span>
      <Tag tone="ok">{t(`fdash.cat_${member.category}`)}</Tag>
    </section>
  );
}

function MemberServices({ member }: { member: FamilyMember }) {
  switch (member.category) {
    case "pregnant":
      return (
        <>
          <Ration member={member} />
          <Pregnancy member={member} />
        </>
      );
    case "lactating":
    case "infant":
      return (
        <>
          <Birth member={member} />
          <Ration member={member} />
          <Steps title="fdash.vaccines" icon="shield" steps={member.vaccines} />
          <Steps title="fdash.visits" icon="home" steps={member.visits} />
        </>
      );
    case "toddler":
      return (
        <>
          <Ration member={member} />
          <Growth member={member} />
          <Steps title="fdash.vaccines_health" icon="shield" steps={member.vaccines} />
        </>
      );
    case "preschool":
      return (
        <>
          <Meals member={member} />
          <Growth member={member} />
        </>
      );
    case "adolescent":
      return (
        <>
          <Ration member={member} />
          <Growth member={member} />
          <Iron member={member} />
        </>
      );
  }
}

function Ration({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const thr = member.thr;
  if (!thr) return null;
  return (
    <>
      <SectionTitle icon="box">{t("fdash.thr")}</SectionTitle>
      <section className="card px-4 py-1">
        <Row
          label={t("fdash.this_month")}
          value={
            thr.received ? (
              <Tag tone="ok">{t("fdash.received_on", { date: dateText(daysFromToday(thr.receivedDays)) })}</Tag>
            ) : (
              <Tag tone="warn">{t("fdash.waiting")}</Tag>
            )
          }
        />
        <Row label={t("fdash.packets")} value={thr.packets} />
        <Row label={t("fdash.next_ration")} value={dateText(daysFromToday(thr.nextDays))} />
        {thr.untilDays !== undefined && <Row label={t("fdash.thr_until")} value={dateText(daysFromToday(thr.untilDays))} />}
        {!thr.received && <p className="py-2 text-sm font-semibold text-brand-dark">{t("family.svc_ration_confirm")}</p>}
      </section>
    </>
  );
}

function Pregnancy({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const p = member.pregnancy;
  if (!p) return null;
  const hbTone = p.hb >= 11 ? "ok" : p.hb >= 7 ? "warn" : "danger";
  const hbKey = p.hb >= 11 ? "fdash.hb_ok" : p.hb >= 7 ? "fdash.hb_mild" : "fdash.hb_severe";
  return (
    <>
      <SectionTitle icon="heart">{t("fdash.health")}</SectionTitle>
      <section className="card px-4 py-1">
        <Row label={t("fdash.edd")} value={dateText(daysFromToday(p.eddDays))} />
        <Row label={t("fdash.month")} value={t("fdash.month_value", { month: Math.ceil(p.weeks / 4.35), weeks: p.weeks })} />
        <Row label={t("fdash.weight_gain")} value={`+${p.weightGainKg} kg`} />
        <Row
          label={t("fdash.hb")}
          value={
            <span className="flex items-center gap-2">
              {p.hb} g/dL <Tag tone={hbTone}>{t(hbKey)}</Tag>
            </span>
          }
        />
      </section>
      <Steps title="fdash.anc" icon="calendar" steps={p.anc} />
    </>
  );
}

function Birth({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const b = member.birth;
  if (!b) return null;
  return (
    <>
      <SectionTitle icon="heart">{t("fdash.birth")}</SectionTitle>
      <section className="card px-4 py-1">
        <Row label={t("fdash.baby")} value={b.baby} />
        <Row label={t("fdash.born_on")} value={dateText(daysFromToday(b.bornDays))} />
        <Row label={t("fdash.birth_weight")} value={`${b.weightKg} kg`} />
        <Row label={t("fdash.born_at")} value={b.place} />
        <Row label={t("fdash.delivery")} value={t(`fdash.delivery_${b.type}`)} />
      </section>
    </>
  );
}

function Growth({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const g = member.growth;
  if (!g) return null;
  const tone = g.status === "normal" ? "ok" : g.status === "mam" ? "warn" : "danger";
  return (
    <>
      <SectionTitle icon="scale">{t(member.category === "adolescent" ? "fdash.bmi_growth" : "fdash.growth")}</SectionTitle>
      <section className="card px-4 py-1">
        <Row label={t("fdash.status")} value={<Tag tone={tone}>{t(`fdash.status_${g.status}`)}</Tag>} />
        {g.bmi !== undefined && <Row label="BMI" value={g.bmi} />}
        <Row label={t("fdash.weight")} value={`${g.weightKg} kg`} />
        <Row label={t("fdash.height")} value={`${g.heightCm} cm`} />
        <Row label={t("fdash.measured_on")} value={dateText(daysFromToday(g.measuredDays))} />
      </section>
    </>
  );
}

function Iron({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  const ifa = member.ifa;
  if (!ifa) return null;
  return (
    <>
      <SectionTitle icon="heart">{t("fdash.ifa")}</SectionTitle>
      <section className="card px-4 py-1">
        <Row
          label={t("fdash.ifa_month")}
          value={<Tag tone={ifa.given >= ifa.due ? "ok" : "warn"}>{t("fdash.of", { done: ifa.given, total: ifa.due })}</Tag>}
        />
        <Row label={t("fdash.ifa_last")} value={dateText(daysFromToday(ifa.lastDays))} />
      </section>
    </>
  );
}

function Meals({ member }: { member: FamilyMember }) {
  const { t } = useTranslation("common");
  const m = member.meals;
  if (!m) return null;
  const pct = Math.round((m.present / m.days) * 100);
  return (
    <>
      <SectionTitle icon="bowl">{t("fdash.centre_month")}</SectionTitle>
      <section className="card flex flex-col gap-1 px-4 py-2">
        <Row label={t("fdash.hcm")} value={t("fdash.of", { done: m.hcm, total: m.days })} />
        <Row label={t("fdash.snacks")} value={t("fdash.of", { done: m.snacks, total: m.days })} />
        <Row label={t("fdash.attendance")} value={`${t("fdash.of", { done: m.present, total: m.days })} (${pct}%)`} />
        <div className="flex items-center justify-between gap-2 py-2">
          <span className="text-sm text-muted">{t("fdash.this_week")}</span>
          <span className="flex gap-1.5">
            {m.week.map((here, index) => (
              <span
                key={index}
                className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${here ? "bg-green-700 text-white" : "bg-red-100 text-danger"}`}
                title={t(here ? "fdash.present" : "fdash.absent")}
              >
                {t(`fdash.day${index}`)}
              </span>
            ))}
          </span>
        </div>
      </section>
    </>
  );
}

function Steps({ title, icon, steps }: { title: string; icon: IconName; steps?: Step[] }) {
  const { t } = useTranslation("common");
  const dateText = useDateText();
  if (!steps?.length) return null;
  return (
    <>
      <SectionTitle icon={icon}>{t(title)}</SectionTitle>
      <ul className="card divide-y divide-line">
        {steps.map((step) => {
          const late = !step.done && step.days < 0;
          return (
            <li key={step.name} className="flex min-h-[56px] items-center gap-3 px-4 py-2">
              <span
                className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
                  step.done ? "bg-green-700 text-white" : late ? "bg-red-100 text-danger" : "bg-brand-soft text-brand-dark"
                }`}
              >
                <Icon name={step.done ? "check" : "calendar"} size={16} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-semibold">{step.name}</span>
                <span className="block text-sm text-muted">{dateText(daysFromToday(step.days))}</span>
              </span>
              <Tag tone={step.done ? "ok" : late ? "danger" : "warn"}>{t(step.done ? "fdash.done" : late ? "fdash.late" : "fdash.due")}</Tag>
            </li>
          );
        })}
      </ul>
    </>
  );
}

/** Link used by the profile page to open one member's dashboard. */
export function memberLink(pid: string): string {
  return `/family/services?member=${encodeURIComponent(pid)}`;
}
