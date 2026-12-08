import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { phase3Client } from "../../../api/phase3Client";
import type { WomanAdolescentRecord } from "../../../api/phase3Types";
import { Choices, Notice, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { CATEGORIES, type CategoryId } from "./categories";
import { CategoryCard } from "./CategoryCard";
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
  type WomanCategory,
} from "./women";
import { usePrincipal } from "../../../core/auth/AuthContext";

const TARGET: Record<CategoryId, string> = {
  infant: "/beneficiaries/add/child",
  toddler: "/beneficiaries/add/child",
  preschool: "/beneficiaries/add/child",
  pregnant: "/beneficiaries/add/pregnant",
  lactating: "/beneficiaries/add/lactating",
  adolescent: "/beneficiaries/add/adolescent",
};

export function AddTypePage() {
  const { t } = useTranslation("common");
  return (
    <Screen nav>
      <Header title={t("ben.add")} backTo="/beneficiaries" action={<LanguageSelect />} />
      <Main>
        <h2 className="text-xl font-bold">{t("type.ask")}</h2>
        <div className="grid grid-cols-2 gap-3">
          {CATEGORIES.map((item) => (
            <Link key={item.id} to={TARGET[item.id]} className="block rounded-2xl" aria-label={t(`cat.${item.id}`)}>
              <CategoryCard category={item} showCount={false} />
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
  const today = toDateKey(new Date());
  const [name, setName] = useState("");
  const [dob, setDob] = useState("");
  const [relative, setRelative] = useState("");
  const [phone, setPhone] = useState("");
  const [abha, setAbha] = useState("");
  const [lives, setLives] = useState<"RESIDENT" | "MIGRANT_IN">("RESIDENT");
  const [school, setSchool] = useState<YesNo | null>(null);
  const [babyDob, setBabyDob] = useState("");
  const [babyName, setBabyName] = useState("");
  const [problems, setProblems] = useState<Problems>({});
  const [saved, setSaved] = useState<WomanAdolescentRecord | null>(null);
  const girl = category === "adolescent";
  const err = (field: keyof Problems) => (problems[field] ? t(problems[field] as string, { ns: "errors" }) : null);
  const listTo = `/beneficiaries/list/${category}`;

  const save = async () => {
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
    try {
      const cleanName = name.trim().replace(/\s+/g, " ");
      const cleanRel = relative.trim().replace(/\s+/g, " ");
      const cleanPhone = phone.trim() ? normalizeLoginId(phone) : undefined;
      let res: WomanAdolescentRecord;
      if (category === "adolescent") {
        res = await phase3Client.registerAdolescent({
          full_name: cleanName,
          guardian_name: cleanRel,
          dob,
          guardian_phone: cleanPhone,
          school_going_flag: school !== "no",
        });
      } else {
        res = await phase3Client.registerWoman({
          full_name: cleanName,
          husband_or_guardian_name: cleanRel,
          dob,
          category: category === "lactating" ? "LACTATING" : "PREGNANT",
          guardian_phone: cleanPhone,
        });
      }
      // The list on this phone shows the new person straight away.
      writeWomen(principal, [
        {
          id: res.pseudonym_id || newWomanId(),
          category,
          name: cleanName,
          dob,
          phone: cleanPhone ?? "",
          abha: abha.trim(),
          relative: cleanRel,
          lives,
          school: category === "adolescent" ? school : null,
          ...(category === "lactating" ? { babyDob, ...(babyName.trim() ? { babyName: babyName.trim() } : {}) } : {}),
          addedAt: today,
        },
        ...readWomen(principal).filter((item) => item.id !== res.pseudonym_id),
      ]);
      setSaved(res);
    } catch {
      toast(t("unknown", { ns: "errors" }));
    }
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
            <p className="text-lg font-bold">{t("add.saved_person", { name: saved.full_name })}</p>
            <p className="font-mono text-sm text-muted">{saved.pseudonym_id}</p>
          </div>
          {category === "pregnant" && (
            <>
              <Link to={`/pregnant?woman=${encodeURIComponent(saved.pseudonym_id)}`} className="btn-primary">
                <Icon name="heart" />
                {t("add.check_now")}
              </Link>
              <Link to="/beneficiaries/list/pregnant" className="btn-outline">
                <Icon name="right" />
                {t("ben.move_lactating")}
              </Link>
            </>
          )}
          <Link to={listTo} className={category === "pregnant" ? "btn-outline" : "btn-primary"}>
            {t("ben.view_list")}
          </Link>
          {(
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
        title={t(`cat.${category}`)}
        backTo="/beneficiaries/add"
        action={<LanguageSelect />}
      />
      <Main>
        <Free />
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
        {category === "pregnant" && (
          <Notice tone="grey" icon="heart">
            {t("add.check_later")}
          </Notice>
        )}
        <button type="button" className="btn-primary" onClick={() => void save()}>
          {t("add.save")}
        </button>
      </Main>
    </Screen>
  );
}
