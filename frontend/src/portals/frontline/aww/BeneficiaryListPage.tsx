import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import type { CaseListResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { Tag, TextField } from "../../../core/ui/forms";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { HoldButton } from "../../../core/ui/proof";
import { LoadView, useLoad } from "../../../core/ui/request";
import { useToast } from "../../../core/ui/Toast";
import { flagTone, matchesTab, namesOf } from "../people";
import { fetchChild, useDateText } from "../ChildPages";
import { CATEGORIES } from "./categories";
import { childCategory, toDateKey } from "./dates";
import { ageYears, readWomen, writeWomen, type Woman, type WomanCategory } from "./women";

const CHILD = ["infant", "toddler", "preschool"];

export default function BeneficiaryListPage() {
  const { t } = useTranslation("common");
  const { category = "" } = useParams();
  if (!CATEGORIES.some((item) => item.id === category)) return <Navigate to="/beneficiaries" replace />;
  return (
    <Screen nav>
      <Header title={t(`cat.${category}`)} backTo="/beneficiaries" action={<LanguageSelect />} />
      <Main>
        {CHILD.includes(category) ? (
          <ChildList category={category} />
        ) : (
          <WomenList category={category as WomanCategory} />
        )}
      </Main>
    </Screen>
  );
}

type MenuItem = { label: string; icon: IconName; to?: string; state?: unknown; onClick?: () => void; danger?: boolean };

/** The ⋮ button on one person's row and the options for that person. */
function RowMenu({ name, items }: { name: string; items: MenuItem[] }) {
  const { t } = useTranslation("common");
  const [open, setOpen] = useState(false);
  const row = "flex min-h-[48px] w-full items-center gap-2 border-t border-line px-3 text-left first:border-t-0";
  return (
    <>
      <button
        type="button"
        className="tap shrink-0 text-muted"
        aria-label={t("ben.more", { name })}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        <Icon name="dots" />
      </button>
      {open && (
        <div className="absolute right-2 top-14 z-20 w-60 overflow-hidden rounded-xl border border-line bg-card shadow-lg">
          {items.map((item) =>
            item.to ? (
              <Link key={item.label} to={item.to} state={item.state} className={row}>
                <Icon name={item.icon} size={20} />
                {item.label}
              </Link>
            ) : (
              <button
                key={item.label}
                type="button"
                className={`${row} ${item.danger ? "text-danger" : ""}`}
                onClick={() => {
                  setOpen(false);
                  item.onClick?.();
                }}
              >
                <Icon name={item.icon} size={20} />
                {item.label}
              </button>
            ),
          )}
        </div>
      )}
    </>
  );
}

/** Options every beneficiary has, besides the ones for their own group. */
function useCommonItems(): MenuItem[] {
  const { t } = useTranslation("common");
  return [
    { label: t("move.title"), icon: "right", to: "/migration" },
    { label: t("change.title"), icon: "list", to: "/category-changes" },
    { label: t("tenure.title"), icon: "calendar", to: "/service-end" },
  ];
}

/** The server lists children only through their open cases, so each age comes from the child's own record. */
function ChildList({ category }: { category: string }) {
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const common = useCommonItems();
  const [search, setSearch] = useState("");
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
  const from = { from: `/beneficiaries/list/${category}` };

  return (
    <>
      <p className="text-sm text-muted">{t("list.note")}</p>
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
          if (rows.length === 0) return <p className="card p-4">{t("work.none")}</p>;
          return rows.map((item) => {
            const { name, mother } = namesOf(item);
            const base = `/child/${encodeURIComponent(item.pseudonym_id)}`;
            return (
              <div key={item.case_id} className="card relative flex items-center pr-1">
                <Link to={base} state={from} className="flex min-w-0 flex-1 items-center gap-3 p-3">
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
                <RowMenu
                  name={name}
                  items={[
                    { label: t("person.open"), icon: "user", to: base, state: from },
                    { label: t("measure.title"), icon: "scale", to: `${base}/measure` },
                    { label: t("card.title"), icon: "qr", to: `${base}/card` },
                    { label: t("abha.title"), icon: "id", to: `${base}/abha` },
                    ...common,
                  ]}
                />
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

/** Pregnant women, mothers and adolescent girls kept on this phone, each with their own options. */
function WomenList({ category }: { category: WomanCategory }) {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const toast = useToast();
  const dateText = useDateText();
  const common = useCommonItems();
  const today = toDateKey(new Date());
  const [all, setAll] = useState(() => readWomen(principal));
  const [search, setSearch] = useState("");
  const [sheet, setSheet] = useState<{ kind: "move" | "delete"; woman: Woman } | null>(null);
  const [babyDob, setBabyDob] = useState("");
  const [babyError, setBabyError] = useState(false);
  const rows = all.filter(
    (item) => item.category === category && item.name.toLowerCase().includes(search.trim().toLowerCase()),
  );
  const addTo = category === "pregnant" ? "/beneficiaries/add/pregnant" : `/beneficiaries/add/${category}`;

  const save = (next: Woman[], message: string) => {
    if (!writeWomen(principal, next)) return toast(t("storage", { ns: "errors" }));
    setAll(next);
    setSheet(null);
    setBabyDob("");
    toast(message);
  };

  const moveToLactating = (woman: Woman) => {
    if (!babyDob || babyDob > today) return setBabyError(true);
    save(
      all.map((item) => (item.id === woman.id ? { ...item, category: "lactating" as const, babyDob } : item)),
      t("ben.moved", { name: woman.name }),
    );
  };

  return (
    <>
      <TextField
        label={t("list.search")}
        type="search"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
      />
      {rows.length === 0 && <p className="card p-4">{t("list.empty")}</p>}
      {rows.map((woman) => {
        const years = ageYears(woman.dob, today);
        const items: MenuItem[] = [
          ...(category === "pregnant"
            ? [
                { label: t("preg.title"), icon: "heart" as const, to: `/pregnant?woman=${encodeURIComponent(woman.id)}` },
                { label: t("ben.move_lactating"), icon: "right" as const, onClick: () => setSheet({ kind: "move", woman }) },
              ]
            : []),
          ...(category === "lactating" ? [{ label: t("birth.title"), icon: "heart" as const, to: "/newborn" }] : []),
          { label: t("person.edit"), icon: "text", to: `${addTo}?edit=${encodeURIComponent(woman.id)}` },
          ...common,
          { label: t("person.delete"), icon: "close", danger: true, onClick: () => setSheet({ kind: "delete", woman }) },
        ];
        return (
          <div key={woman.id} className="card relative flex flex-col pr-1">
            <div className="flex items-center gap-3 p-3 pr-0">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
                {woman.name[0]}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-bold">{woman.name}</span>
                <span className="block text-sm text-muted">
                  {years !== null && t("daily.age", { years })}
                  {woman.relative && ` · ${woman.relative}`}
                </span>
                {category === "pregnant" && (
                  <Tag tone={woman.lastCheck ? "ok" : "warn"}>
                    {woman.lastCheck ? t("ben.checked_on", { date: dateText(woman.lastCheck) }) : t("ben.check_due")}
                  </Tag>
                )}
                {category === "lactating" && woman.babyDob && (
                  <Tag tone="grey">{t("ben.baby_born", { date: dateText(woman.babyDob) })}</Tag>
                )}
              </span>
              <RowMenu name={woman.name} items={items} />
            </div>
            {sheet?.woman.id === woman.id && (
              <div className="flex flex-col gap-3 border-t border-line p-3">
                {sheet.kind === "move" ? (
                  <>
                    <p className="font-bold">{t("ben.move_ask", { name: woman.name })}</p>
                    <TextField
                      label={t("birth.date")}
                      type="date"
                      max={today}
                      value={babyDob}
                      error={babyError && (!babyDob || babyDob > today) ? t("date", { ns: "errors" }) : null}
                      onChange={(event) => {
                        setBabyDob(event.target.value);
                        setBabyError(false);
                      }}
                    />
                    <HoldButton label={t("ben.move_lactating")} icon="check" onDone={() => moveToLactating(woman)} />
                  </>
                ) : (
                  <>
                    <p className="font-bold">{t("ben.delete_ask", { name: woman.name })}</p>
                    <HoldButton
                      label={t("person.delete")}
                      icon="close"
                      tone="danger"
                      onDone={() => save(all.filter((item) => item.id !== woman.id), t("ben.deleted", { name: woman.name }))}
                    />
                  </>
                )}
                <button type="button" className="btn-outline" onClick={() => setSheet(null)}>
                  {t("ui.cancel")}
                </button>
              </div>
            )}
          </div>
        );
      })}
      <Link to={addTo} className="btn-primary">
        <Icon name="plus" />
        {t("ben.add")}
      </Link>
    </>
  );
}
