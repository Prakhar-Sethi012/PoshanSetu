import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Icon } from "../../../core/ui/Icon";
import { Empty, Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { GUIDES, isGuide, readGuide, saveGuide } from "./guides";

/** All problem guides, for My Work → Guides. */
export function GuideListPage() {
  const { t } = useTranslation("common");
  return (
    <Screen nav>
      <Header title={t("guide.title")} subtitle={t("guide.subtitle")} backTo="/home" action={<LanguageSelect />} />
      <Main>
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
