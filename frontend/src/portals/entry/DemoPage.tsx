import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { apiClient } from "../../api/client";
import type { DemoResetResponse, DemoTimeWarpResponse, MockSmsOutboxResponse, Role } from "../../api/types";
import { useAuth } from "../../core/auth/AuthContext";
import { AskBox, Notice, Row } from "../../core/ui/forms";
import { FieldError, Header, LanguageSelect, Main, MockBadge, Screen } from "../../core/ui/layout";
import { LoadView, useLoad, useSubmit } from "../../core/ui/request";
import { useToast } from "../../core/ui/Toast";

const ROLES: Role[] = ["AWW", "ASHA", "SUPERVISOR", "PHC_MO", "CDPO", "DPO"];
const WARPS = ["+2h", "+48h", "+7d"];

/** Never available in a real deployment. */
export function isDemo(): boolean {
  return apiClient.getMode() === "mock" || import.meta.env.VITE_ENV === "demo";
}

export default function DemoPage() {
  if (!isDemo()) return <Navigate to="/" replace />;
  return <Demo />;
}

function Demo() {
  const { t } = useTranslation("common");
  const { principal, demoLogin } = useAuth();
  const navigate = useNavigate();
  const toast = useToast();
  const submit = useSubmit();
  const [warp, setWarp] = useState<DemoTimeWarpResponse | null>(null);
  const [now, setNow] = useState("—");
  const [asking, setAsking] = useState(false);
  const [sms, reloadSms] = useLoad("sms", () =>
    apiClient.get<MockSmsOutboxResponse>("/api/v1/demo/mock-sms-outbox"),
  );

  const show = (utc: string) => setNow(new Date(utc).toLocaleString());
  const alerts = warp
    ? warp.triggered_escalations.length +
      warp.overdue_post_discharge_tasks.length +
      warp.expired_handovers +
      warp.flagged_awws.length
    : 0;

  return (
    <Screen>
      <Header title={t("demo.title")} backTo={principal ? "/home" : "/"} action={<LanguageSelect />} />
      <Main>
        <Notice tone="warn" icon="warning">
          {t("demo.only")}
        </Notice>
        <section className="card p-4">
          <h2 className="mb-2 font-bold">{t("demo.role")}</h2>
          <div className="grid grid-cols-2 gap-2">
            {ROLES.map((role) => (
              <button
                key={role}
                type="button"
                aria-pressed={principal?.role === role}
                disabled={submit.busy}
                className={`min-h-[52px] rounded-xl border-2 px-2 font-semibold ${
                  principal?.role === role ? "border-brand-dark bg-brand-dark text-white" : "border-line"
                }`}
                onClick={() =>
                  void submit.run(async () => {
                    await demoLogin(role);
                    navigate("/home");
                  })
                }
              >
                {t(`roles.${role}`)}
              </button>
            ))}
          </div>
        </section>
        <Link to="/ack/demo-link" className="btn-outline">
          {t("demo.mother_link")}
        </Link>
        <section className="card p-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold">{t("demo.time")}</h2>
            <MockBadge />
          </div>
          <Row label={t("demo.now")} value={now} />
          <div className="mt-2 grid grid-cols-3 gap-2">
            {WARPS.map((preset) => (
              <button
                key={preset}
                type="button"
                className="btn-outline"
                disabled={submit.busy}
                onClick={() =>
                  void submit.run(async () => {
                    const result = await apiClient.post<DemoTimeWarpResponse>("/api/v1/demo/time-warp", {
                      preset,
                    });
                    setWarp(result);
                    show(result.new_now_utc);
                    reloadSms();
                  })
                }
              >
                {preset}
              </button>
            ))}
          </div>
          <Row label={t("demo.alerts")} value={alerts} />
        </section>
        <FieldError id="demo-error">{submit.error}</FieldError>
        <section className="card p-4">
          <div className="flex items-center justify-between">
            <h2 className="font-bold">{t("demo.sms")}</h2>
            <MockBadge />
          </div>
          <LoadView result={sms} reload={reloadSms}>
            {(data) => (
              <>
                {data.messages.length === 0 && <p>{t("consent.nothing")}</p>}
                {data.messages.slice(0, 10).map((item) => (
                  <p key={item.notif_id} className="border-b border-line py-3 last:border-0">
                    <span className="block text-sm text-muted">{item.template_key}</span>
                    {item.rendered_body}
                  </p>
                ))}
              </>
            )}
          </LoadView>
        </section>
        {asking ? (
          <AskBox
            text={t("demo.reset_ask")}
            yes={t("demo.reset")}
            busy={submit.busy}
            onNo={() => setAsking(false)}
            onYes={() =>
              void submit.run(async () => {
                const result = await apiClient.post<DemoResetResponse>("/api/v1/demo/reset");
                show(result.now_utc);
                setWarp(null);
                setAsking(false);
                toast(t("demo.reset_done"));
                reloadSms();
              })
            }
          />
        ) : (
          <button
            type="button"
            className="min-h-[52px] rounded-xl border-2 border-red-700 font-bold text-danger"
            onClick={() => setAsking(true)}
          >
            {t("demo.reset")}
          </button>
        )}
      </Main>
    </Screen>
  );
}
