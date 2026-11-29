import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { Choices, Notice, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { CATEGORIES, type CategoryId } from "./categories";
import { toDateKey } from "./dates";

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
        <Link to="/help" className="btn-outline">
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

/** The server cannot register women or girls yet, so nothing typed here is kept or sent. */
function useNotYet() {
  const { t } = useTranslation("common");
  const toast = useToast();
  return () => toast(t("add.not_saved"));
}

type YesNo = "yes" | "no";

export function AddPregnantPage() {
  const { t } = useTranslation(["common", "errors"]);
  const notYet = useNotYet();
  const today = toDateKey(new Date());
  const [name, setName] = useState("");
  const [error, setError] = useState(false);
  const [regular, setRegular] = useState<YesNo | null>(null);
  const [lost, setLost] = useState<YesNo | null>(null);
  const [photo, setPhoto] = useState("");
  const yesNo = [
    { value: "yes" as const, label: t("ui.yes") },
    { value: "no" as const, label: t("ui.no") },
  ];

  return (
    <Screen nav>
      <Header title={t("cat.pregnant")} backTo="/beneficiaries/add" action={<LanguageSelect />} />
      <Main>
        <Free />
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("person.name")}
            value={name}
            maxLength={120}
            error={error && !name.trim() ? t("name", { ns: "errors" }) : null}
            onChange={(event) => setName(event.target.value)}
          />
          <TextField label={t("add.dob")} type="date" max={today} />
          <TextField label={t("add.phone")} inputMode="tel" />
          <TextField label={t("add.abha")} inputMode="numeric" />
        </section>
        <section className="card flex flex-col gap-4 p-4">
          <h2 className="font-bold">{t("reg.periods")}</h2>
          <TextField label={t("reg.lmp")} type="date" max={today} />
          <Choices label={t("reg.regular")} value={regular} options={yesNo} onChange={setRegular} />
          <Choices label={t("reg.miscarriage")} value={lost} options={yesNo} onChange={setLost} />
          {lost === "yes" && <TextField label={t("reg.how_many")} inputMode="numeric" />}
        </section>
        <section className="card flex flex-col gap-4 p-4">
          <h2 className="font-bold">{t("reg.hb_report")}</h2>
          <TextField label={t("preg.hb")} inputMode="decimal" />
          <label className="flex min-h-[96px] cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed border-muted p-3 text-center font-semibold">
            <Icon name="camera" size={32} />
            {photo || t("reg.photo")}
            <input
              type="file"
              accept="image/*"
              capture="environment"
              className="sr-only"
              onChange={(event) => setPhoto(event.target.files?.[0]?.name ?? "")}
            />
          </label>
        </section>
        <button
          type="button"
          className="btn-primary"
          onClick={() => {
            setError(true);
            if (name.trim()) notYet();
          }}
        >
          {t("add.save")}
        </button>
      </Main>
    </Screen>
  );
}

export function AddOtherPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { kind } = useParams();
  const navigate = useNavigate();
  const notYet = useNotYet();
  const today = toDateKey(new Date());
  const girl = kind === "adolescent";
  const [name, setName] = useState("");
  const [dob, setDob] = useState("");
  const [error, setError] = useState(false);
  const [school, setSchool] = useState<YesNo | null>(null);
  const [lives, setLives] = useState<"RESIDENT" | "MIGRANT_IN">("RESIDENT");

  if (kind !== "adolescent" && kind !== "lactating") return <Navigate to="/beneficiaries/add" replace />;
  return (
    <Screen nav>
      <Header title={t("ben.add")} backTo="/beneficiaries/add" action={<LanguageSelect />} />
      <Main>
        <Free />
        <div className="grid grid-cols-2 gap-2" role="tablist">
          {(["lactating", "adolescent"] as const).map((item) => (
            <button
              key={item}
              type="button"
              role="tab"
              aria-selected={(item === "adolescent") === girl}
              className={`min-h-[52px] rounded-xl border-2 px-2 font-semibold ${
                (item === "adolescent") === girl
                  ? "border-brand-dark bg-brand-dark text-white"
                  : "border-line bg-card"
              }`}
              onClick={() => navigate(`/beneficiaries/add/${item}`, { replace: true })}
            >
              {t(`cat.${item}`)}
            </button>
          ))}
        </div>
        <section className="card flex flex-col gap-4 p-4">
          <TextField
            label={t("person.name")}
            value={name}
            maxLength={120}
            error={error && !name.trim() ? t("name", { ns: "errors" }) : null}
            onChange={(event) => setName(event.target.value)}
          />
          <TextField
            label={t("add.dob")}
            type="date"
            max={today}
            value={dob}
            error={error && !dob ? t("date", { ns: "errors" }) : null}
            onChange={(event) => setDob(event.target.value)}
          />
          <TextField label={t("add.phone")} inputMode="tel" />
          <TextField label={t("add.abha")} inputMode="numeric" />
          {girl ? (
            <>
              <TextField label={t("add.mother_name")} />
              <Choices
                label={t("add.school")}
                value={school}
                options={[
                  { value: "yes", label: t("ui.yes") },
                  { value: "no", label: t("ui.no") },
                ]}
                onChange={setSchool}
              />
            </>
          ) : (
            <>
              <TextField label={t("birth.date")} type="date" max={today} />
              <TextField label={t("reg.baby")} />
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
        <button
          type="button"
          className="btn-primary"
          onClick={() => {
            setError(true);
            if (name.trim() && dob) notYet();
          }}
        >
          {t("add.save")}
        </button>
      </Main>
    </Screen>
  );
}
