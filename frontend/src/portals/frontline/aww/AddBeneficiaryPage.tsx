import { useRef, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { errorKey, serverErrorDetail } from "../../../core/errors";
import { Choices, Notice, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { FieldError, Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { normalizeLoginId } from "../../entry/loginRules";
import { childCategory, toDateKey } from "./dates";
import { abhaProblem, nameProblem, phoneProblem } from "./women";

interface MintResult {
  pseudonym_id: string;
  created_new: boolean;
}

type Field = "child" | "mother" | "dob" | "sex" | "phone" | "abha" | "form";

type Migration = "RESIDENT" | "MIGRANT_IN" | "SEASONAL";

/** One reference per form, so pressing Save again after a lost reply cannot add the child twice. */
function newReference(): string {
  const random = crypto.getRandomValues(new Uint32Array(2));
  return `APP-${Array.from(random, (part) => part.toString(16).padStart(8, "0")).join("")}`;
}

export default function AddBeneficiaryPage() {
  const { t } = useTranslation(["common", "errors"]);
  const navigate = useNavigate();
  const principal = usePrincipal();
  const reference = useRef(newReference());
  const [child, setChild] = useState("");
  const [mother, setMother] = useState("");
  const [dob, setDob] = useState("");
  const [sex, setSex] = useState<"F" | "M" | null>(null);
  const [phone, setPhone] = useState("");
  const [abha, setAbha] = useState("");
  const [lives, setLives] = useState<Migration>("RESIDENT");
  const [school, setSchool] = useState<"yes" | "no">("no");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ field: Field; key: string; detail?: string | null } | null>(null);
  const [result, setResult] = useState<MintResult | null>(null);

  const today = toDateKey(new Date());
  const category = childCategory(dob, today);

  const fail = (field: Field, key: string, detail?: string | null) =>
    setError({ field, key, detail });
  const message = (field: Field) =>
    error?.field === field ? error.detail || t(error.key, { ns: "errors" }) : null;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    const childIssue = nameProblem(child);
    if (childIssue) return fail("child", childIssue);
    const motherIssue = nameProblem(mother);
    if (motherIssue) return fail("mother", motherIssue);
    if (!category) return fail("dob", "dob");
    if (!sex) return fail("sex", "sex");
    if (phoneProblem(phone)) return fail("phone", "phone");
    const abhaDigits = abha.replace(/[\s-]/g, "");
    if (abhaProblem(abha)) return fail("abha", "abha");
    const { awc_id, village_lgd_code, sector_id, block_id, district_id } = principal;
    if (!awc_id || !village_lgd_code || !sector_id || !block_id || !district_id) {
      return fail("form", "scope");
    }
    setBusy(true);
    try {
      setResult(
        await apiClient.post<MintResult>("/api/v1/identity/mint", {
          source_child_ref: reference.current,
          awc_id,
          village_lgd_code,
          sector_id,
          block_id,
          district_id,
          sex,
          dob,
          child_name: child.trim().replace(/\s+/g, " "),
          mother_name: mother.trim().replace(/\s+/g, " "),
          guardian_phone: phone.trim() ? `+91${normalizeLoginId(phone)}` : null,
          abha_raw: abhaDigits || null,
          migration_status: lives,
          school_going_flag: school === "yes",
        }),
      );
    } catch (err) {
      fail("form", errorKey(err), serverErrorDetail(err));
    } finally {
      setBusy(false);
    }
  };

  const reset = () => {
    reference.current = newReference();
    setChild("");
    setMother("");
    setDob("");
    setSex(null);
    setPhone("");
    setAbha("");
    setLives("RESIDENT");
    setSchool("no");
    setResult(null);
  };

  if (result) {
    return (
      <Screen nav>
        <Header title={t("add.title")} backTo="/beneficiaries/add" action={<LanguageSelect />} />
        <Main>
          <div role="status" className="card flex flex-col items-center gap-3 p-6 text-center">
            <span className="rounded-full bg-ok-soft p-4 text-ok">
              <Icon name="check" size={40} />
            </span>
            <p className="text-lg font-bold">
              {t(result.created_new ? "add.saved" : "add.exists", { id: result.pseudonym_id })}
            </p>
          </div>
          <button
            type="button"
            className="btn-primary"
            onClick={() => navigate(`/child/${encodeURIComponent(result.pseudonym_id)}/card`)}
          >
            <Icon name="qr" />
            {t("add.card")}
          </button>
          <button type="button" className="btn-outline" onClick={reset}>
            <Icon name="plus" />
            {t("add.another")}
          </button>
          <button type="button" className="btn-outline" onClick={() => navigate("/beneficiaries")}>
            {t("ben.title")}
          </button>
        </Main>
      </Screen>
    );
  }

  const sexButton = (value: "F" | "M", label: string) => (
    <button
      type="button"
      aria-pressed={sex === value}
      className={`min-h-[64px] rounded-xl border-2 text-lg font-bold ${
        sex === value ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
      }`}
      onClick={() => setSex(value)}
    >
      {label}
    </button>
  );

  return (
    <Screen nav>
      <Header title={t("add.title")} backTo="/beneficiaries/add" action={<LanguageSelect />} />
      <Main>
        <Notice tone="ok" icon="check">
          {t("add.free")}
        </Notice>
        <form onSubmit={(event) => void submit(event)} noValidate className="card flex flex-col gap-4 p-5">
          <div>
            <label htmlFor="child" className="mb-2 block font-semibold">
              {t("add.child_name")} *
            </label>
            <input
              id="child"
              className="field"
              autoComplete="off"
              maxLength={80}
              value={child}
              onChange={(event) => setChild(event.target.value)}
            />
            <FieldError id="child-error">{message("child")}</FieldError>
          </div>
          <div>
            <label htmlFor="mother" className="mb-2 block font-semibold">
              {t("add.mother_name")} *
            </label>
            <input
              id="mother"
              className="field"
              autoComplete="off"
              maxLength={80}
              value={mother}
              onChange={(event) => setMother(event.target.value)}
            />
            <FieldError id="mother-error">{message("mother")}</FieldError>
          </div>
          <div>
            <label htmlFor="dob" className="mb-2 block font-semibold">
              {t("add.dob")} *
            </label>
            <input
              id="dob"
              type="date"
              className="field"
              max={today}
              value={dob}
              onChange={(event) => setDob(event.target.value)}
            />
            {category && (
              <p className="mt-2 font-semibold">
                {t("add.category", { name: t(`cat.${category}`) })}
              </p>
            )}
            <FieldError id="dob-error">{message("dob")}</FieldError>
          </div>
          <div role="group" aria-labelledby="sex-label">
            <p id="sex-label" className="mb-2 font-semibold">
              {t("add.sex")}
            </p>
            <div className="grid grid-cols-2 gap-3">
              {sexButton("F", t("add.girl"))}
              {sexButton("M", t("add.boy"))}
            </div>
            <FieldError id="sex-error">{message("sex")}</FieldError>
          </div>
          <div>
            <label htmlFor="family-phone" className="mb-2 block font-semibold">
              {t("add.phone")}
            </label>
            <input
              id="family-phone"
              className="field"
              inputMode="tel"
              autoComplete="off"
              maxLength={14}
              value={phone}
              onChange={(event) => setPhone(event.target.value.replace(/[^\d+ -]/g, ""))}
            />
            <p className="mt-1 text-sm text-muted">{t("add.phone_hint")}</p>
            <FieldError id="phone-error">{message("phone")}</FieldError>
          </div>
          <TextField
            label={t("add.abha")}
            inputMode="numeric"
            maxLength={17}
            value={abha}
            hint={t("add.abha_hint")}
            error={message("abha")}
            onChange={(event) => setAbha(event.target.value.replace(/[^\d -]/g, ""))}
          />
          <Choices
            label={t("add.lives")}
            value={lives}
            options={[
              { value: "RESIDENT", label: t("add.RESIDENT") },
              { value: "MIGRANT_IN", label: t("add.MIGRANT_IN") },
              { value: "SEASONAL", label: t("add.SEASONAL") },
            ]}
            onChange={setLives}
          />
          <Choices
            label={t("add.school")}
            value={school}
            options={[
              { value: "yes", label: t("ui.yes") },
              { value: "no", label: t("ui.no") },
            ]}
            onChange={setSchool}
          />
          <FieldError id="add-error">{message("form")}</FieldError>
          <button type="submit" className="btn-primary" disabled={busy}>
            {t(busy ? "ui.loading" : "add.save")}
          </button>
        </form>
      </Main>
    </Screen>
  );
}
