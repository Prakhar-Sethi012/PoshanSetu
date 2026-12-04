import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type { CaseListResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Tag, TextField } from "../../../core/ui/forms";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, Empty } from "../../../core/ui/layout";
import { LoadView, useLoad } from "../../../core/ui/request";
import { HoldButton } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { flagTone, matchesTab, namesOf } from "../people";
import { fetchChild } from "../ChildPages";
import { CATEGORIES } from "./categories";
import { childCategory, toDateKey } from "./dates";
import { ageYears, readWomen, writeWomen, type Woman } from "./women";

const CHILD = ["infant", "toddler", "preschool"];

export default function BeneficiaryListPage() {
  const { t } = useTranslation("common");
  const { category = "" } = useParams();
  if (!CATEGORIES.some((item) => item.id === category)) return <Navigate to="/beneficiaries" replace />;
  return (
    <Screen nav>
      <Header title={t(`cat.${category}`)} backTo="/beneficiaries" action={<LanguageSelect />} />
      <Main>
        {CHILD.includes(category) ? <ChildList category={category} /> : <OtherList category={category} />}
      </Main>
    </Screen>
  );
}

/** The server lists children only through their open cases, so each age comes from the child's own record. */
function ChildList({ category }: { category: string }) {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const toast = useToast();
  const [search, setSearch] = useState("");
  const [menu, setMenu] = useState<string | null>(null);
  const [result, reload] = useLoad(`${principal.user_id}:${category}`, async () => {
    const cases = await apiClient.get<CaseListResponse>("/api/v1/cases?limit=200");
    const open = new Map(
      cases.items.filter((item) => matchesTab(item, "all")).map((item) => [item.pseudonym_id, item]),
    );
    const today = toDateKey(new Date());
    const rows = await Promise.all(
      [...open.values()].map(async (item) => {
        const child = await fetchChild(encodeURIComponent(item.pseudonym_id));
        return childCategory(child.dob, today) === category ? item : null;
      }),
    );
    return rows.filter((item) => item !== null);
  });

  const soon = () => {
    setMenu(null);
    toast(t("ui.coming_soon"));
  };

  return (
    <>
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm text-muted">{t("list.note")}</p>
      </div>
      <TextField
        label={t("list.search")}
        type="search"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
      />
      <LoadView result={result} reload={reload}>
        {(data) => {
          const rows = data.filter((item) => {
            const { name, mother } = namesOf(item);
            return `${name} ${mother ?? ""}`.toLowerCase().includes(search.trim().toLowerCase());
          });
          if (rows.length === 0) return <Empty>{t("work.none")}</Empty>;
          return rows.map((item) => {
            const { name, mother } = namesOf(item);
            const base = `/child/${encodeURIComponent(item.pseudonym_id)}`;
            return (
              <div key={item.case_id} className="card relative flex items-center">
                <Link to={base} className="flex min-w-0 flex-1 items-center gap-3 p-3">
                  <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
                    {name[0]}
                  </span>
                  <span className="min-w-0">
                    <span className="block font-bold">{name}</span>
                    {mother && (
                      <span className="block text-sm text-muted">{t("person.mother", { name: mother })}</span>
                    )}
                    <Tag tone={flagTone(item.tier1_primary_flag)}>{t(`flag.${item.tier1_primary_flag}`)}</Tag>
                  </span>
                </Link>
                <button
                  type="button"
                  className="tap text-muted"
                  aria-label={t("ben.more", { name })}
                  aria-expanded={menu === item.case_id}
                  onClick={() => setMenu(menu === item.case_id ? null : item.case_id)}
                >
                  <Icon name="dots" />
                </button>
                {menu === item.case_id && (
                  <div className="absolute right-2 top-14 z-10 w-44 rounded-xl border border-line bg-card shadow-lg">
                    <button type="button" className="min-h-[48px] w-full px-4 text-left" onClick={soon}>
                      {t("person.edit")}
                    </button>
                    <button
                      type="button"
                      className="min-h-[48px] w-full border-t border-line px-4 text-left text-danger"
                      onClick={soon}
                    >
                      {t("person.delete")}
                    </button>
                    <Link
                      to={`${base}/abha`}
                      className="flex min-h-[48px] items-center border-t border-line px-4"
                    >
                      {t("abha.title")}
                    </Link>
                  </div>
                )}
              </div>
            );
          });
        }}
      </LoadView>
      <Link to="/beneficiaries/add" className="btn-primary">
        <Icon name="plus" />
        {t("ben.add")}
      </Link>
    </>
  );
}

/** Women and girls registered on this phone. A pregnant woman's check and move come after she is registered. */
function OtherList({ category }: { category: string }) {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const toast = useToast();
  const today = toDateKey(new Date());
  const [all, setAll] = useState(() => readWomen(principal));
  const [moving, setMoving] = useState<string | null>(null);
  const [babyDob, setBabyDob] = useState("");
  const [bad, setBad] = useState(false);
  const rows = all.filter((item) => item.category === category);

  const move = (woman: Woman) => {
    if (!babyDob || babyDob > today) return setBad(true);
    const next = all.map((item) => (item.id === woman.id ? { ...item, category: "lactating" as const, babyDob } : item));
    if (!writeWomen(principal, next)) return toast(t("storage", { ns: "errors" }));
    setAll(next);
    setMoving(null);
    setBabyDob("");
    toast(t("ben.moved", { name: woman.name }));
  };

  return (
    <>
      {rows.length === 0 && <Empty>{t("list.empty")}</Empty>}
      {rows.map((woman) => {
        const years = ageYears(woman.dob, today);
        return (
          <div key={woman.id} className="card flex flex-col gap-3 p-3">
            <Link to={`/beneficiaries/woman/${encodeURIComponent(woman.id)}`} className="flex items-center gap-3">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
                {woman.name[0]}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-bold">{woman.name}</span>
                <span className="block text-sm text-muted">
                  {years !== null && t("daily.age", { years })}
                  {woman.relative && ` · ${woman.relative}`}
                </span>
              </span>
              <Icon name="right" size={20} />
            </Link>
            {category === "pregnant" && (
              <div className="grid grid-cols-2 gap-2">
                <Link to={`/pregnant?woman=${encodeURIComponent(woman.id)}`} className="btn-outline min-h-[48px] px-2 text-sm">
                  <Icon name="heart" size={18} />
                  {t("preg.title")}
                </Link>
                <button
                  type="button"
                  className="btn-outline min-h-[48px] px-2 text-sm"
                  aria-expanded={moving === woman.id}
                  onClick={() => {
                    setMoving(moving === woman.id ? null : woman.id);
                    setBad(false);
                  }}
                >
                  <Icon name="right" size={18} />
                  {t("ben.move_lactating")}
                </button>
              </div>
            )}
            {moving === woman.id && (
              <div className="flex flex-col gap-3 border-t border-line pt-3">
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
                <HoldButton label={t("ben.move_lactating")} icon="check" onDone={() => move(woman)} />
              </div>
            )}
          </div>
        );
      })}
      <Link
        to={category === "pregnant" ? "/beneficiaries/add/pregnant" : `/beneficiaries/add/${category}`}
        className="btn-primary"
      >
        <Icon name="plus" />
        {t("ben.add")}
      </Link>
    </>
  );
}
