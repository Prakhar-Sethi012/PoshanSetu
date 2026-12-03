import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Choices, Notice, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { CATEGORIES, type CategoryId } from "./categories";
import { normalizeLoginId } from "../../entry/loginRules";
import { shiftDay, toDateKey } from "./dates";
import {
  abhaProblem,
  ageProblem,
  nameProblem,
  newWomanId,
  phoneProblem,
  readWomen,
  writeWomen,
  type Woman,
  type WomanCategory,
} from "./women";

const TARGET: Record<CategoryId, string> = {
  infant: "/beneficiaries/add/child",
  toddler: "/beneficiaries/add/child",
  preschool: "/beneficiaries/add/child",
  pregnant: "/beneficiaries/add/pregnant",
  lactating: "/beneficiaries/add/lactating",
  adolescent: "/beneficiaries/add/adolescent",
};

const ORDER: CategoryId[] = ["infant", "toddler", "preschool", "pregnant", "lactating", "adolescent"];

export function AddTypePage() {
  const { t } = useTranslation("common");
  return (
    <Screen nav>
      <Header title={t("ben.add")} backTo="/beneficiaries" action={<LanguageSelect />} />
      <Main>
        <h2 className="text-xl font-bold">{t("type.ask")}</h2>
        <div className="grid grid-cols-2 gap-3">
          {ORDER.map((id) => (
            <Link
              key={id}
              to={TARGET[id]}
              className="flex min-h-[170px] flex-col items-center justify-between rounded-2xl border-2 border-brand-dark bg-card p-3 text-center font-bold"
            >
              <img
                src={CATEGORIES.find((item) => item.id === id)?.art}
                alt=""
                className="h-24 w-24 rounded-full bg-white object-cover"
              />
              {t(`cat.${id}`)}
            </Link>
          ))}
        </div>
        <Link to="/help?topic=add&from=%2Fbeneficiaries%2Fadd" className="btn-outline">
          <Icon name="play" />
          {t("help.title")}
        </Link>
      </Main>
    </Screen>
  );
}

function Free() {
  const { t } = useTranslation("common");
  return (
    <Notice tone="ok" icon="check">
      {t("add.free")}
    </Notice>
  );
}

type YesNo = "yes" | "no";
type Problems = Partial<Record<"name" | "dob" | "relative" | "phone" | "abha" | "baby", string>>;

export function AddPregnantPage() {
  return <WomanForm category="pregnant" />;
}

export function AddOtherPage() {
  const { kind } = useParams();
  if (kind !== "adolescent" && kind !== "lactating") return <Navigate to="/beneficiaries/add" replace />;
  return <WomanForm key={kind} category={kind} />;
}

/** Registration asks only who the person is. Checks and moves come later, from the person's row in the list. */
function WomanForm({ category }: { category: WomanCategory }) {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const [params] = useSearchParams();
  const today = toDateKey(new Date());
  const editing = readWomen(principal).find((item) => item.id === params.get("edit")) ?? null;
  const [name, setName] = useState(editing?.name ?? "");
  const [dob, setDob] = useState(editing?.dob ?? "");
  const [relative, setRelative] = useState(editing?.relative ?? "");
  const [phone, setPhone] = useState(editing?.phone ?? "");
  const [abha, setAbha] = useState(editing?.abha ?? "");
  const [lives, setLives] = useState<"RESIDENT" | "MIGRANT_IN">(editing?.lives ?? "RESIDENT");
  const [school, setSchool] = useState<YesNo | null>(editing?.school ?? null);
  const [babyDob, setBabyDob] = useState(editing?.babyDob ?? "");
  const [babyName, setBabyName] = useState(editing?.babyName ?? "");
  const [problems, setProblems] = useState<Problems>({});
  const [saved, setSaved] = useState<Woman | null>(null);
  const girl = category === "adolescent";
  const err = (field: keyof Problems) => (problems[field] ? t(problems[field] as string, { ns: "errors" }) : null);
  const listTo = `/beneficiaries/list/${category}`;

  const save = () => {
    const found: Problems = {};
    const nameIssue = nameProblem(name);
    if (nameIssue) found.name = nameIssue;
    const ageIssue = ageProblem(category, dob, today);
    if (ageIssue) found.dob = ageIssue;
    const relativeIssue = nameProblem(relative);
    if (relativeIssue) found.relative = relativeIssue;
    const phoneIssue = phoneProblem(phone);
    if (phoneIssue) found.phone = phoneIssue;
    const abhaIssue = abhaProblem(abha);
    if (abhaIssue) found.abha = abhaIssue;
    if (category === "lactating" && (!babyDob || babyDob > today || babyDob < shiftDay(today, -730))) found.baby = "baby_dob";
    if (babyName.trim() && nameProblem(babyName)) found.baby = "name_letters";
    setProblems(found);
    if (Object.keys(found).length > 0) {
      toast(t("add.fix_red"));
      return;
    }
    const woman: Woman = {
      id: editing?.id ?? newWomanId(),
      category,
      name: name.trim().replace(/\s+/g, " "),
      dob,
      relative: relative.trim().replace(/\s+/g, " "),
      phone: phone.trim() ? normalizeLoginId(phone) : "",
      abha: abha.replace(/[\s-]/g, ""),
      lives,
      school: girl ? school : null,
      ...(category === "lactating" ? { babyDob, babyName: babyName.trim() } : {}),
      ...(editing?.lastCheck ? { lastCheck: editing.lastCheck } : {}),
      addedAt: editing?.addedAt ?? today,
    };
    const list = readWomen(principal);
    const next = editing ? list.map((item) => (item.id === woman.id ? woman : item)) : [...list, woman];
    if (!writeWomen(principal, next)) return toast(t("storage", { ns: "errors" }));
    setSaved(woman);
  };

  if (saved) {
    return (
      <Screen nav>
        <Header title={t(`cat.${category}`)} backTo={listTo} action={<LanguageSelect />} />
        <Main>
          <div role="status" className="card flex flex-col items-center gap-3 p-6 text-center">
            <span className="rounded-full bg-ok-soft p-4 text-ok">
              <Icon name="check" size={40} />
            </span>
            <p className="text-lg font-bold">{t(editing ? "add.updated" : "add.saved_person", { name: saved.name })}</p>
          </div>
          {category === "pregnant" && (
            <Link to={`/pregnant?woman=${encodeURIComponent(saved.id)}`} className="btn-primary">
              <Icon name="heart" />
              {t("add.check_now")}
            </Link>
          )}
          <Link to={listTo} className={category === "pregnant" ? "btn-outline" : "btn-primary"}>
            {t("ben.view_list")}
          </Link>
          {!editing && (
            <button type="button" className="btn-outline" onClick={() => navigate(0)}>
              <Icon name="plus" />
              {t("add.another")}
            </button>
          )}
        </Main>
      </Screen>
    );
  }

  return (
    <Screen nav>
      <Header
        title={editing ? t("person.edit") : t(`cat.${category}`)}
        backTo={editing ? listTo : "/beneficiaries/add"}
        action={<LanguageSelect />}
      />
      <Main>
        <Free />
        {!editing && category !== "pregnant" && (
          <div className="grid grid-cols-2 gap-2" role="tablist">
            {(["lactating", "adolescent"] as const).map((item) => (
              <button
                key={item}
                type="button"
                role="tab"
                aria-selected={item === category}
                className={`min-h-[52px] rounded-xl border-2 px-2 font-semibold ${
                  item === category ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
                }`}
                onClick={() => navigate(`/beneficiaries/add/${item}`, { replace: true })}
              >
                {t(`cat.${item}`)}
              </button>
            ))}
          </div>
        )}
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={`${t("person.name")} *`}
            value={name}
            maxLength={80}
            autoComplete="off"
            error={err("name")}
            onChange={(event) => setName(event.target.value)}
          />
          <TextField
            label={`${t("add.dob")} *`}
            type="date"
            max={today}
            value={dob}
            hint={t(girl ? "add.age_girl" : "add.age_mother")}
            error={err("dob")}
            onChange={(event) => setDob(event.target.value)}
          />
          <TextField
            label={`${t(girl ? "add.mother_name" : "add.husband")} *`}
            value={relative}
            maxLength={80}
            autoComplete="off"
            error={err("relative")}
            onChange={(event) => setRelative(event.target.value)}
          />
          <TextField
            label={t("add.phone")}
            inputMode="tel"
            maxLength={14}
            value={phone}
            hint={t("add.phone_hint")}
            error={err("phone")}
            onChange={(event) => setPhone(event.target.value.replace(/[^\d+ -]/g, ""))}
          />
          <TextField
            label={t("add.abha")}
            inputMode="numeric"
            maxLength={17}
            value={abha}
            hint={t("add.abha_hint")}
            error={err("abha")}
            onChange={(event) => setAbha(event.target.value.replace(/[^\d -]/g, ""))}
          />
          {girl && (
            <Choices
              label={t("add.school")}
              value={school}
              options={[
                { value: "yes", label: t("ui.yes") },
                { value: "no", label: t("ui.no") },
              ]}
              onChange={setSchool}
            />
          )}
          {category === "lactating" && (
            <>
              <TextField
                label={`${t("birth.date")} *`}
                type="date"
                max={today}
                value={babyDob}
                error={err("baby")}
                onChange={(event) => setBabyDob(event.target.value)}
              />
              <TextField label={t("reg.baby")} value={babyName} maxLength={80} onChange={(event) => setBabyName(event.target.value)} />
            </>
          )}
          <Choices
            label={t("add.lives")}
            value={lives}
            options={[
              { value: "RESIDENT", label: t("add.RESIDENT") },
              { value: "MIGRANT_IN", label: t("add.MIGRANT_IN") },
            ]}
            onChange={setLives}
          />
        </section>
        {category === "pregnant" && !editing && (
          <Notice tone="grey" icon="heart">
            {t("add.check_later")}
          </Notice>
        )}
        <button type="button" className="btn-primary" onClick={save}>
          {t("add.save")}
        </button>
      </Main>
    </Screen>
  );
}
