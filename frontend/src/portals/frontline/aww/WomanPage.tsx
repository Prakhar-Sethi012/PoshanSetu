import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router-dom";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Row, Tag, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { HoldButton } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { useDateText } from "../ChildPages";
import { toDateKey } from "./dates";
import { ageYears, readWomen, writeWomen } from "./women";

/** One woman's or girl's details, with the options that come after registration. */
export default function WomanPage() {
  const { t } = useTranslation(["common", "errors"]);
  const { id = "" } = useParams();
  const principal = usePrincipal();
  const toast = useToast();
  const dateText = useDateText();
  const today = toDateKey(new Date());
  const [all, setAll] = useState(() => readWomen(principal));
  const [moving, setMoving] = useState(false);
  const [babyDob, setBabyDob] = useState("");
  const [bad, setBad] = useState(false);
  const woman = all.find((item) => item.id === id);
  if (!woman) return <Navigate to="/beneficiaries" replace />;
  const years = ageYears(woman.dob, today);
  const girl = woman.category === "adolescent";
  const addTo = woman.category === "pregnant" ? "/beneficiaries/add/pregnant" : `/beneficiaries/add/${woman.category}`;

  const move = () => {
    if (!babyDob || babyDob > today) return setBad(true);
    const next = all.map((item) => (item.id === woman.id ? { ...item, category: "lactating" as const, babyDob } : item));
    if (!writeWomen(principal, next)) return toast(t("storage", { ns: "errors" }));
    setAll(next);
    setMoving(false);
    toast(t("ben.moved", { name: woman.name }));
  };

  return (
    <Screen nav>
      <Header title={t(`cat.${woman.category}`)} backTo={`/beneficiaries/list/${woman.category}`} action={<LanguageSelect />} />
      <Main>
        <section className="card flex items-center gap-4 p-4">
          <span className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-brand-soft text-2xl font-bold">
            {woman.name[0]}
          </span>
          <span className="min-w-0 flex-1">
            <span className="block break-words text-xl font-bold">{woman.name}</span>
            <span className="block text-muted">{years !== null && t("daily.age", { years })}</span>
            <Tag tone="ok">{t(`cat.${woman.category}`)}</Tag>
          </span>
        </section>

        <section className="card px-4 py-1">
          <Row label={t("add.dob")} value={dateText(woman.dob)} />
          <Row label={t(girl ? "add.mother_name" : "add.husband")} value={woman.relative || "—"} />
          <Row label={t("person.phone")} value={woman.phone ? `+91 ${woman.phone}` : "—"} />
          <Row label={t("add.abha")} value={woman.abha || "—"} />
          <Row label={t("add.lives")} value={t(`add.${woman.lives}`)} />
          {girl && <Row label={t("add.school")} value={woman.school ? t(woman.school === "yes" ? "ui.yes" : "ui.no") : "—"} />}
          {woman.category === "pregnant" && (
            <Row label={t("preg.title")} value={woman.lastCheck ? dateText(woman.lastCheck) : t("ben.check_due")} />
          )}
          {woman.category === "lactating" && (
            <>
              <Row label={t("birth.date")} value={woman.babyDob ? dateText(woman.babyDob) : "—"} />
              <Row label={t("reg.baby")} value={woman.babyName || "—"} />
            </>
          )}
        </section>

        {woman.category === "pregnant" && (
          <div className="grid grid-cols-2 gap-2">
            <Link to={`/pregnant?woman=${encodeURIComponent(woman.id)}`} className="btn-primary px-2">
              <Icon name="heart" size={20} />
              {t("preg.title")}
            </Link>
            <button type="button" className="btn-outline px-2" aria-expanded={moving} onClick={() => setMoving(!moving)}>
              <Icon name="right" size={20} />
              {t("ben.move_lactating")}
            </button>
          </div>
        )}
        {moving && (
          <section className="card flex flex-col gap-3 p-4">
            <p className="font-bold">{t("ben.move_ask", { name: woman.name })}</p>
            <TextField
              label={t("birth.date")}
              type="date"
              max={today}
              value={babyDob}
              error={bad ? t("date", { ns: "errors" }) : null}
              onChange={(event) => {
                setBabyDob(event.target.value);
                setBad(false);
              }}
            />
            <HoldButton label={t("ben.move_lactating")} icon="check" onDone={move} />
          </section>
        )}
        <Link to={`${addTo}?edit=${encodeURIComponent(woman.id)}`} className="btn-outline">
          <Icon name="text" size={20} />
          {t("person.edit")}
        </Link>
      </Main>
    </Screen>
  );
}
