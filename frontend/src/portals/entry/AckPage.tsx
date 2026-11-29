import { useTranslation } from "react-i18next";
import { useState } from "react";
import { useParams } from "react-router-dom";
import { apiClient, ApiError } from "../../api/client";
import type { HandoverAckSubmitResponse, HandoverAckViewResponse } from "../../api/types";
import { useSettings } from "../../core/settings/SettingsContext";
import { speak } from "../../core/ui/capture";
import { Notice, Row } from "../../core/ui/forms";
import { Icon } from "../../core/ui/Icon";
import { FieldError, Header, Helpline, LanguageSelect, Main, MockBadge, Screen } from "../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";
import { isTranslated } from "../../i18n/languages";
import { useDateText } from "../frontline/ChildPages";

/** Opened from the SMS link with no login. Shows no name, phone or ID of the mother or child. */
export default function AckPage() {
  const { t } = useTranslation("common");
  const { token = "" } = useParams();
  const api = `/api/v1/ack/${encodeURIComponent(token)}`;
  const { language } = useSettings();
  const dateText = useDateText();
  const toast = useToast();
  const submit = useSubmit();
  const [choice, setChoice] = useState<"CONFIRMED" | "DISPUTED" | null>(null);
  const [used, setUsed] = useState(false);
  const [result, reload] = useLoad(token, async () => {
    try {
      return await apiClient.get<HandoverAckViewResponse>(api);
    } catch (error) {
      if (error instanceof ApiError && [404, 409, 410].includes(error.status)) return null;
      throw error;
    }
  });

  const answer = (value: "CONFIRMED" | "DISPUTED") =>
    submit.run(async () => {
      try {
        await apiClient.post<HandoverAckSubmitResponse>(api, { choice: value });
        setChoice(value);
      } catch (error) {
        if (!(error instanceof ApiError && [404, 409, 410].includes(error.status))) throw error;
        setUsed(true);
      }
    });

  const listen = async () => {
    if (!(await speak(t("ack.ask"), isTranslated(language) ? language : "en"))) toast(t("ration.no_voice"));
  };

  return (
    <Screen>
      <Header title={t("app_name")} action={<LanguageSelect />} />
      <Main>
        <LoadView result={result} reload={reload}>
          {(view) => {
            if (choice) {
              return (
                <Notice
                  tone={choice === "CONFIRMED" ? "ok" : "danger"}
                  icon={choice === "CONFIRMED" ? "check" : "warning"}
                >
                  <p className="text-xl">{t(choice === "CONFIRMED" ? "ack.thanks" : "ack.problem")}</p>
                  <MockBadge />
                </Notice>
              );
            }
            if (!view || !view.can_respond || used) {
              return (
                <Notice tone="grey" icon="warning">
                  <p className="text-lg">{t("ack.old")}</p>
                </Notice>
              );
            }
            return (
              <>
                <h2 className="text-center text-2xl font-bold">{t("ack.ask")}</h2>
                <section className="card p-4">
                  <div className="flex items-center justify-between text-brand-dark">
                    <Icon name="box" size={48} />
                    <MockBadge />
                  </div>
                  <Row label={t("ack.item")} value={view.item_type.replace(/_/g, " ")} />
                  <Row label={t("ack.centre")} value={view.awc_id} />
                  <Row label={t("person.date")} value={dateText(view.initiated_at)} />
                </section>
                <button type="button" className="btn-outline" onClick={() => void listen()}>
                  <Icon name="speaker" />
                  {t("ack.listen")}
                </button>
                <FieldError id="ack-error">{submit.error}</FieldError>
                <button
                  type="button"
                  disabled={submit.busy}
                  className="flex min-h-[72px] items-center justify-center gap-3 rounded-2xl bg-green-700 text-xl font-bold text-white disabled:opacity-50"
                  onClick={() => void answer("CONFIRMED")}
                >
                  <Icon name="check" size={32} />
                  {t("ack.got")}
                </button>
                <button
                  type="button"
                  disabled={submit.busy}
                  className="flex min-h-[72px] items-center justify-center gap-3 rounded-2xl bg-red-700 text-xl font-bold text-white disabled:opacity-50"
                  onClick={() => void answer("DISPUTED")}
                >
                  <Icon name="close" size={32} />
                  {t("ack.not_got")}
                </button>
              </>
            );
          }}
        </LoadView>
        <Helpline />
      </Main>
    </Screen>
  );
}
