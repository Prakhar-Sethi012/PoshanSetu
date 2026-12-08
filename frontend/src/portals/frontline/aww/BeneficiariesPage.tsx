import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { phase3Client } from "../../../api/phase3Client";
import type { AwwRegistrationRequestItem } from "../../../api/phase3Types";
import { Icon } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen } from "../../../core/ui/layout";
import { useToast } from "../../../core/ui/Toast";
import { CATEGORIES, type CategoryId } from "./categories";
import { CategoryCard } from "./CategoryCard";
import { useCategoryCounts } from "./counts";

const MENU = [
  { to: "/migration", key: "move.title" },
  { to: "/category-changes", key: "change.title" },
  { to: "/service-end", key: "tenure.title" },
];

export default function BeneficiariesPage() {
  const { t } = useTranslation("common");
  const toast = useToast();
  const { counts, total } = useCategoryCounts();
  const [menu, setMenu] = useState<CategoryId | null>(null);
  const [pendingRegs, setPendingRegs] = useState<AwwRegistrationRequestItem[]>([]);
  const [busyId, setBusyId] = useState<string | null>(null);

  const loadPending = useCallback(async () => {
    try {
      const rows = await phase3Client.getRegistrationRequests("PENDING");
      setPendingRegs(rows);
    } catch {
      setPendingRegs([]);
    }
  }, []);

  useEffect(() => {
    void loadPending();
  }, [loadPending]);

  const handleApprove = async (requestId: string) => {
    setBusyId(requestId);
    try {
      const res = await phase3Client.approveRegistrationRequest(requestId);
      toast(`Approved & registered (${res.created_pseudonym_id ?? requestId})`);
      await loadPending();
    } catch {
      toast("Could not approve registration request");
    } finally {
      setBusyId(null);
    }
  };

  const handleReject = async (requestId: string) => {
    const reason = window.prompt("Reason for rejection:") ?? "";
    if (!reason.trim()) return;
    setBusyId(requestId);
    try {
      await phase3Client.rejectRegistrationRequest(requestId, reason.trim());
      toast("Registration request rejected");
      await loadPending();
    } catch {
      toast("Could not reject registration request");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <Screen nav>
      <Header title={t("ben.title")} backTo="/home" action={<LanguageSelect />} />
      <Main>
        {pendingRegs.length > 0 && (
          <section className="card flex flex-col gap-3 border-l-4 border-l-coral p-4">
            <h2 className="flex items-center gap-2 font-bold">
              <Icon name="people" size={20} />
              Pending Family Requests ({pendingRegs.length})
            </h2>
            {pendingRegs.map((req) => (
              <div key={req.request_id} className="flex flex-col gap-2 border-t border-line pt-2">
                <div>
                  <p className="font-bold">{req.beneficiary_name}</p>
                  <p className="text-sm text-muted">
                    {req.category} · {req.guardian_name ?? "Guardian"} · ••••{req.phone_last4}
                  </p>
                  {Boolean(req.payload_json.dob || req.payload_json.sex) && (
                    <p className="text-sm">
                      {[req.payload_json.dob ? `DOB ${String(req.payload_json.dob)}` : null, req.payload_json.sex === "M" ? "Boy" : req.payload_json.sex === "F" ? "Girl" : null, req.payload_json.age_months != null ? `${String(req.payload_json.age_months)} months` : null].filter(Boolean).join(" · ")}
                    </p>
                  )}
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={busyId === req.request_id}
                    className="min-h-[40px] flex-1 rounded-xl bg-brand-dark px-3 text-sm font-bold text-white disabled:opacity-50"
                    onClick={() => void handleApprove(req.request_id)}
                  >
                    Approve &amp; Register
                  </button>
                  <button
                    type="button"
                    disabled={busyId === req.request_id}
                    className="min-h-[40px] rounded-xl border border-danger px-3 text-sm font-bold text-danger disabled:opacity-50"
                    onClick={() => void handleReject(req.request_id)}
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))}
          </section>
        )}
        <div className="flex items-center justify-between">
          <span className="rounded-full border border-line bg-card px-3 py-1 font-semibold">
            {(total === null ? t("ui.loading") : t("dash.total", { count: total }))}
          </span>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {CATEGORIES.map((item) => (
            <CategoryCard
              key={item.id}
              category={item}
              count={counts[item.id]}
              corner={
                <>
                  <Link
                    to={`/beneficiaries/list/${item.id}`}
                    className="absolute inset-0 rounded-2xl"
                    aria-label={t(`cat.${item.id}`)}
                  />
                  <button
                    type="button"
                    className="tap absolute right-0 top-0 text-muted"
                    aria-label={t("ben.more", { name: t(`cat.${item.id}`) })}
                    aria-expanded={menu === item.id}
                    onClick={() => setMenu(menu === item.id ? null : item.id)}
                  >
                    <Icon name="dots" />
                  </button>
                  {menu === item.id && (
                    <div className="absolute inset-x-2 top-12 z-[15] rounded-xl border border-line bg-card shadow-lg">
                      <Link
                        to={`/beneficiaries/list/${item.id}`}
                        className="flex min-h-[48px] items-center px-3"
                      >
                        {t("ben.view_list")}
                      </Link>
                      {MENU.map((row) => (
                        <Link
                          key={row.to}
                          to={row.to}
                          className="flex min-h-[48px] items-center border-t border-line px-3"
                        >
                          {t(row.key)}
                        </Link>
                      ))}
                    </div>
                  )}
                </>
              }
            />
          ))}
        </div>
        <Link
          to="/beneficiaries/add"
          className="sticky bottom-[76px] z-10 flex min-h-[56px] items-center gap-2 self-end rounded-full bg-coral px-5 text-lg font-bold text-white shadow-lg"
        >
          <Icon name="plus" />
          {t("ben.add")}
        </Link>
      </Main>
    </Screen>
  );
}
