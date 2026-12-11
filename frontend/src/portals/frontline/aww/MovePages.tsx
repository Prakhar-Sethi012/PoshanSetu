import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { phase3Client } from "../../../api/phase3Client";
import type {
  CategoryChangeItem,
  TenureRecordItem,
  WomanAdolescentRecord,
} from "../../../api/phase3Types";
import type { CaseListResponse } from "../../../api/types";
import { usePrincipal } from "../../../core/auth/AuthContext";
import { serverErrorDetail } from "../../../core/errors";
import { useStitch, useWords } from "../../../core/ui/stitch";
import { namesOf } from "../people";
import { shiftDay, toDateKey } from "./dates";
import { readWomen, writeWomen } from "./women";

export function MigrationPage() {
  const [params] = useSearchParams();
  return params.get("tab") === "out" ? <MigratedOut /> : <MigrateIn />;
}

interface IncomingProfile {
  id: string;
  name: string;
  initial: string;
  fromAwc: string;
  categoryLabel: string;
  status: "Migrated Successfully" | "In Progress";
  dateLabel: string;
  notes: string;
}

const INITIAL_INCOMING: IncomingProfile[] = [
  {
    id: "IN-1",
    name: "Sunita Ramesh Madavi",
    initial: "S",
    fromAwc: "AWC-GDC-004",
    categoryLabel: "Pregnant Woman",
    status: "Migrated Successfully",
    dateLabel: "19 Nov 2026",
    notes: "Transferred with 2nd trimester ANC history and IFA ledger.",
  },
  {
    id: "IN-2",
    name: "Kavita Mohan Gawande",
    initial: "K",
    fromAwc: "AWC-GDC-009",
    categoryLabel: "Lactating Mother",
    status: "In Progress",
    dateLabel: "24 Nov 2026",
    notes: "Awaiting final THR handover confirmation from source AWC.",
  },
  {
    id: "IN-3",
    name: "Aarti Suresh Kumre",
    initial: "A",
    fromAwc: "AWC-GDC-002",
    categoryLabel: "Child (6M–3Y)",
    status: "Migrated Successfully",
    dateLabel: "14 Nov 2026",
    notes: "Growth history (6 visits) & UIP immunizations synced cleanly.",
  },
];

function MigrateIn() {
  const x = useWords();
  const { navigate, toast } = useStitch();
  const [id, setId] = useState("");
  const [category, setCategory] = useState<"CHILD" | "ADOLESCENT" | "PREGNANT" | "LACTATING">("CHILD");
  const [incoming, setIncoming] = useState<IncomingProfile[]>(INITIAL_INCOMING);
  const [expandedInId, setExpandedInId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const handleMigrateIn = async () => {
    if (!id.trim()) {
      toast(x("Please enter an Aadhaar, ABHA, or 10-digit mobile number."));
      return;
    }
    setBusy(true);
    try {
      const res = await phase3Client.migrateBeneficiary(id.trim(), {
        direction: "IN",
        destination_notes: `Category: ${category}`,
      });
      const catNames: Record<string, string> = {
        CHILD: "Child (0–6Y)",
        ADOLESCENT: "Adolescent Girl (11–18Y)",
        PREGNANT: "Pregnant Woman",
        LACTATING: "Lactating Mother",
      };
      setIncoming((prev) => [
        {
          id: `IN-${Date.now()}`,
          name: res.pseudonym_id,
          initial: res.pseudonym_id[0] ?? "B",
          fromAwc: res.awc_id,
          categoryLabel: catNames[category] ?? category,
          status: "Migrated Successfully",
          dateLabel: toDateKey(new Date()),
          notes: `Requested via OTP verification (${category}).`,
        },
        ...prev,
      ]);
      toast(`Migrated In (${catNames[category]}): ${res.pseudonym_id} (${res.awc_id})`);
      setId("");
    } catch {
      toast("Could not migrate beneficiary in. Check ID and try again.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="mx-auto w-full max-w-[480px] bg-surface font-outfit text-a-body-md text-ink flex flex-col min-h-screen !bg-[#F7F5F2]">
      <header className="bg-brand sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label={x("Go back")} onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="truncate text-xl font-bold leading-tight text-white">
              {x("Beneficiaries")}
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface" style={{ backgroundColor: "rgb(247, 245, 242)" }}>
        <div className="flex flex-col w-full gap-4 py-4">
          <div className="bg-surface-container-low p-1 rounded-xl flex items-center gap-1 shadow-sm" aria-label={x("Migration direction")}>
            <button type="button" className="flex-1 min-h-[48px] rounded-lg bg-primary text-on-primary font-outfit text-a-label-lg flex items-center justify-center transition-all shadow-sm" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)" }} aria-pressed="true">
              {x("Migrate In")}
            </button>
            <button type="button" className="flex-1 min-h-[48px] rounded-lg bg-surface-container-lowest text-muted font-outfit text-a-label-lg flex items-center justify-center transition-all" onClick={() => navigate("/migration?tab=out", { replace: true })}>
              {x("Migrated Out")}
            </button>
          </div>
          <div className="flex flex-col gap-4">
            <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-4" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
              <div className="flex flex-col gap-2">
                <label htmlFor="migrate-in-category" className="font-outfit text-a-label-lg text-ink">
                  Beneficiary Category
                </label>
                <select
                  id="migrate-in-category"
                  className="w-full min-h-[48px] rounded-lg bg-surface-container-low px-3 font-outfit text-a-body-md text-ink border border-line"
                  value={category}
                  onChange={(e) => setCategory(e.target.value as "CHILD" | "ADOLESCENT" | "PREGNANT" | "LACTATING")}
                >
                  <option value="CHILD">Children (0–6 years)</option>
                  <option value="ADOLESCENT">Adolescent Girls (11–18 years)</option>
                  <option value="PREGNANT">Pregnant Women</option>
                  <option value="LACTATING">Lactating Mothers</option>
                </select>
              </div>
              <div className="flex flex-col gap-2">
                <label htmlFor="beneficiary-id-input" className="font-outfit text-a-label-lg text-ink">
                  {x("ID Number or Registered Mobile *")}
                </label>
                <input id="beneficiary-id-input" className="w-full min-h-[48px] rounded-lg bg-surface-container-low px-4 font-outfit text-a-body-md text-ink placeholder:text-outline focus:outline-none focus:bg-surface-container transition-colors" inputMode="numeric" placeholder={x("Enter Aadhaar, ABHA, or 10-digit mobile")} type="text" value={id} onChange={(event) => setId(event.target.value)} />
              </div>
              <button type="button" disabled={busy} className="w-full min-h-[48px] rounded-lg bg-primary text-on-primary font-outfit text-a-label-lg flex items-center justify-center gap-2 shadow-sm active:scale-[0.99] transition-transform disabled:opacity-50" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)" }} onClick={() => void handleMigrateIn()}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified_user</span>
                <span>
                  {x("Verify via OTP")}
                </span>
              </button>
            </div>
            <div className="bg-tertiary-fixed/60 text-on-tertiary-fixed rounded-xl p-4 flex items-start gap-2">
              <span className="material-symbols-outlined text-tertiary text-[20px] shrink-0 mt-0.5" aria-hidden="true">info</span>
              <p className="font-outfit text-a-body-md text-on-tertiary-fixed">
                {x("Verified profiles update into your active beneficiary list within 12 hours.")}
              </p>
            </div>
            <div className="flex items-center justify-between pt-1">
              <h2 className="font-outfit text-a-headline-sm text-ink">
                {x("Incoming migrated profiles")}
              </h2>
              <span className="font-outfit text-a-label-md text-primary bg-primary-fixed/40 px-2 py-1 rounded-full">
                {incoming.length} profiles
              </span>
            </div>
            <div className="flex flex-col gap-2">
              {incoming.map((prof) => {
                const isExpanded = expandedInId === prof.id;
                return (
                  <div
                    key={prof.id}
                    className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-2"
                    style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2 min-w-0">
                        <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                          {prof.initial}
                        </div>
                        <div className="flex flex-col min-w-0">
                          <span className="font-outfit text-a-body-lg-medium text-ink truncate">
                            {prof.name}
                          </span>
                          <span className="font-outfit text-a-body-md text-muted truncate">
                            {prof.categoryLabel} · From {prof.fromAwc}
                          </span>
                        </div>
                      </div>
                      <span className={`shrink-0 rounded-full px-2 py-1 font-outfit text-a-label-sm ${prof.status === "Migrated Successfully" ? "bg-secondary-container text-on-secondary-container" : "bg-tertiary-fixed text-on-tertiary-fixed-variant"}`}>
                        {prof.status}
                      </span>
                    </div>
                    <div className="flex justify-end">
                      <button
                        type="button"
                        className="rounded-lg border border-line bg-surface-container-low px-2.5 py-1 text-xs font-bold text-ink"
                        onClick={() => setExpandedInId(isExpanded ? null : prof.id)}
                      >
                        {isExpanded ? "Hide Details" : "View Details"}
                      </button>
                    </div>
                    {isExpanded && (
                      <div className="rounded-lg border border-line bg-surface-container-low p-3 text-xs text-ink">
                        <p><span className="font-semibold text-muted">Category:</span> {prof.categoryLabel}</p>
                        <p><span className="font-semibold text-muted">Origin AWC:</span> {prof.fromAwc}</p>
                        <p><span className="font-semibold text-muted">Received:</span> {prof.dateLabel}</p>
                        <p><span className="font-semibold text-muted">Record Status:</span> {prof.notes}</p>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(255, 255, 255)", borderTopWidth: "1px", borderTopStyle: "solid", borderTopColor: "rgb(229, 231, 235)", boxShadow: "none" }}>
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-muted hover:text-ink transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-outfit text-a-label-sm">
              {x("Home")}
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors text-primary font-bold" style={{ color: "rgb(11, 127, 138)" }}>
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-outfit text-a-label-sm">
              {x("Beneficiaries")}
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-muted hover:text-ink transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-outfit text-a-label-sm">
              {x("Daily Track")}
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-muted hover:text-ink transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-outfit text-a-label-sm">
              {x("Profile")}
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

interface ActiveBeneficiaryOption {
  id: string;
  name: string;
  categoryLabel: string;
}

interface MigratedOutRecord {
  id: string;
  name: string;
  initial: string;
  categoryLabel: string;
  dateLabel: string;
  reasonLabel: string;
  destination: string;
}

const INITIAL_OUT_LOG: MigratedOutRecord[] = [
  {
    id: "OUT-1",
    name: "Rohan Tukaram Patil",
    initial: "R",
    categoryLabel: "Child 6M–3Y",
    dateLabel: "18 Nov 2026",
    reasonLabel: "Temporary Relocation",
    destination: "AWC-GDC-008 · Mulchera",
  },
  {
    id: "OUT-2",
    name: "Meena Rajesh Alam",
    initial: "M",
    categoryLabel: "Pregnant Woman",
    dateLabel: "12 Nov 2026",
    reasonLabel: "Permanent Move",
    destination: "AWC-GDC-011 · Etapalli",
  },
];

function MigratedOut() {
  const x = useWords();
  const { navigate, toast } = useStitch();
  const principal = usePrincipal();
  const today = toDateKey(new Date());
  const [options, setOptions] = useState<ActiveBeneficiaryOption[]>([]);
  const [who, setWho] = useState("");
  const [reason, setReason] = useState(0);
  const [destination, setDestination] = useState("");
  const [migrationDate, setMigrationDate] = useState(today);
  const [outLog, setOutLog] = useState<MigratedOutRecord[]>(INITIAL_OUT_LOG);
  const [expandedOutId, setExpandedOutId] = useState<string | null>(null);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let active = true;
    void Promise.all([
      apiClient.get<CaseListResponse>("/api/v1/cases?limit=200").catch(() => ({ items: [], total: 0 })),
      phase3Client.listWomen().catch(() => [] as WomanAdolescentRecord[]),
    ]).then(([casesResp, womenList]) => {
      if (!active) return;
      const seen = new Map<string, ActiveBeneficiaryOption>();
      for (const c of casesResp.items) {
        if (!c.pseudonym_id || seen.has(c.pseudonym_id)) continue;
        seen.set(c.pseudonym_id, {
          id: c.pseudonym_id,
          name: namesOf(c).name,
          categoryLabel: "Child",
        });
      }
      const catNames: Record<string, string> = {
        PREGNANT: "Pregnant Woman",
        LACTATING: "Lactating Mother",
        ADOLESCENT: "Adolescent Girl",
      };
      for (const w of womenList) {
        if (!w.pseudonym_id || seen.has(w.pseudonym_id)) continue;
        seen.set(w.pseudonym_id, {
          id: w.pseudonym_id,
          name: w.full_name,
          categoryLabel: catNames[w.category] ?? w.category,
        });
      }
      if (principal) {
        for (const lw of readWomen(principal)) {
          if (!lw.id || seen.has(lw.id)) continue;
          seen.set(lw.id, {
            id: lw.id,
            name: lw.name,
            categoryLabel: catNames[lw.category.toUpperCase()] ?? lw.category,
          });
        }
      }
      setOptions([...seen.values()]);
    });
    return () => {
      active = false;
    };
  }, [principal]);

  const handleMigrateOut = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!who.trim()) {
      setFormError("Please select an active beneficiary from the list.");
      return;
    }
    if (!destination.trim() || destination.trim().length < 2) {
      setFormError("Please enter the destination AWC or village name.");
      return;
    }
    if (!migrationDate || migrationDate > today) {
      setFormError("Migration date cannot be in the future.");
      return;
    }
    setFormError("");
    setSaving(true);
    const chosen = options.find((opt) => opt.id === who);
    const reasonLabel = reason === 0 ? "Temporary Relocation" : "Permanent Move";
    try {
      const res = await phase3Client.migrateBeneficiary(who.trim(), {
        direction: "OUT",
        target_awc_id: destination.trim(),
        destination_notes: `${reasonLabel} on ${migrationDate} to ${destination.trim()}`,
      });
      const displayName = chosen?.name ?? res.pseudonym_id;
      setOutLog((prev) => [
        {
          id: `OUT-${Date.now()}`,
          name: displayName,
          initial: displayName[0] ?? "B",
          categoryLabel: chosen?.categoryLabel ?? "Beneficiary",
          dateLabel: migrationDate,
          reasonLabel,
          destination: destination.trim(),
        },
        ...prev,
      ]);
      toast(`Marked Migrated Out: ${displayName}`);
      setWho("");
      setDestination("");
    } catch {
      toast("Could not mark beneficiary migrated out");
    } finally {
      setSaving(false);
    }
  };
  return (
    <div className="mx-auto w-full max-w-[480px] bg-surface font-outfit text-a-body-md text-ink flex flex-col min-h-screen !bg-[#F7F5F2]">
      <header className="bg-brand sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label={x("Go back")} onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="truncate text-xl font-bold leading-tight text-white">
              {x("Beneficiaries")}
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex flex-col w-full gap-4 py-4">
          <div className="grid grid-cols-2 gap-2 p-1 bg-surface-container-low rounded-xl shadow-sm" aria-label={x("Migration Direction")}>
            <button type="button" className="min-h-[48px] rounded-lg bg-surface-container-lowest text-muted font-outfit text-a-label-lg flex items-center justify-center gap-1 transition-all active:scale-[0.98]" onClick={() => navigate("/migration", { replace: true })}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">login</span>
              <span>
                {x("Migrate In")}
              </span>
            </button>
            <button type="button" className="min-h-[48px] rounded-lg bg-primary text-on-primary font-outfit text-a-label-lg flex items-center justify-center gap-1 shadow-sm transition-all active:scale-[0.98]" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)", borderRadius: "8px" }} aria-pressed="true">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">logout</span>
              <span>
                {x("Migrated Out")}
              </span>
            </button>
          </div>
          <div className="flex items-start gap-2 p-4 rounded-xl bg-secondary-container text-on-secondary-container shadow-sm">
            <span className="material-symbols-outlined text-[20px] shrink-0 mt-0.5" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">info</span>
            <p className="font-outfit text-a-body-md">
              {x("Migrated-out beneficiaries are removed from daily THR/HCM targets while preserving historical growth records.")}
            </p>
          </div>
          <form className="flex flex-col gap-4 p-4 rounded-xl bg-surface-container-lowest text-ink shadow-sm" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }} noValidate onSubmit={(e) => void handleMigrateOut(e)}>
            <div className="flex flex-col gap-1">
              <label htmlFor="beneficiary-input" className="font-outfit text-a-label-lg text-ink">
                {x("Select active beneficiary")}{" "}
                <span className="text-tertiary">
                  *
                </span>
              </label>
              <select
                id="beneficiary-input"
                className="w-full min-h-[48px] px-3 rounded-lg bg-surface-container-low text-ink font-outfit text-a-body-md border border-line focus:outline-none focus:bg-surface-container transition-colors"
                value={who}
                onChange={(event) => {
                  setWho(event.target.value);
                  setFormError("");
                }}
              >
                <option value="">Select active beneficiary (Child / Girl / Mother)…</option>
                {options.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.name} — {opt.categoryLabel} ({opt.id})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1">
              <span className="font-outfit text-a-label-lg text-ink">
                {x("Migration reason")}{" "}
                <span className="text-tertiary">
                  *
                </span>
              </span>
              <div className="grid grid-cols-2 gap-2" aria-label={x("Migration reason")}>
                <button type="button" className={reason === 0 ? "min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-outfit text-a-label-md flex items-center justify-center text-center shadow-sm transition-all active:scale-[0.98]" : "min-h-[48px] px-2 rounded-lg bg-surface-container-low text-muted font-outfit text-a-label-md flex items-center justify-center text-center transition-all active:scale-[0.98]"} aria-pressed={reason === 0} onClick={() => setReason(0)}>
                  {x("Temporary Relocation")}
                </button>
                <button type="button" className={reason === 1 ? "min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-outfit text-a-label-md flex items-center justify-center text-center shadow-sm transition-all active:scale-[0.98]" : "min-h-[48px] px-2 rounded-lg bg-surface-container-low text-muted font-outfit text-a-label-md flex items-center justify-center text-center transition-all active:scale-[0.98]"} aria-pressed={reason === 1} onClick={() => setReason(1)}>
                  {x("Permanent Move")}
                </button>
              </div>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="destination-input" className="font-outfit text-a-label-lg text-ink">
                Destination AWC / Village <span className="text-tertiary">*</span>
              </label>
              <input
                id="destination-input"
                className="w-full min-h-[48px] px-4 rounded-lg bg-surface-container-low text-ink placeholder:text-muted font-outfit text-a-body-md focus:outline-none focus:bg-surface-container transition-colors"
                placeholder="e.g. AWC-GDC-007 or village name"
                type="text"
                value={destination}
                onChange={(event) => {
                  setDestination(event.target.value);
                  setFormError("");
                }}
              />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="migration-date-input" className="font-outfit text-a-label-lg text-ink">
                Migration Date <span className="text-tertiary">*</span>
              </label>
              <input
                id="migration-date-input"
                className="w-full min-h-[48px] px-4 rounded-lg bg-surface-container-low text-ink font-outfit text-a-body-md focus:outline-none focus:bg-surface-container transition-colors"
                type="date"
                max={today}
                value={migrationDate}
                onChange={(event) => {
                  setMigrationDate(event.target.value);
                  setFormError("");
                }}
              />
            </div>
            {formError && <p role="alert" className="text-sm font-semibold text-danger">{formError}</p>}
            <button type="submit" disabled={saving} className="w-full min-h-[52px] mt-1 rounded-lg bg-primary text-on-primary font-outfit text-a-label-lg flex items-center justify-center gap-2 shadow-sm hover:bg-primary-container transition-all active:scale-[0.98] disabled:opacity-50" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)", borderRadius: "8px" }}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">how_to_reg</span>
              <span>
                {x("Mark as Migrated Out")}
              </span>
            </button>
          </form>
          <div className="flex items-center justify-between pt-1">
            <h2 className="font-outfit text-a-headline-sm text-ink">
              {x("Migrated out log")}
            </h2>
            <span className="px-2.5 py-1 rounded-full bg-surface-container text-muted font-outfit text-a-label-sm">
              {outLog.length} Records
            </span>
          </div>
          <div className="flex flex-col gap-2">
            {outLog.map((rec) => {
              const isExpanded = expandedOutId === rec.id;
              return (
                <div
                  key={rec.id}
                  className="flex flex-col gap-2 p-4 rounded-xl bg-surface-container-lowest text-ink shadow-sm"
                  style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-outfit text-a-headline-sm flex items-center justify-center shrink-0">
                        {rec.initial}
                      </div>
                      <div className="flex flex-col min-w-0">
                        <span className="font-outfit text-a-body-lg-medium text-ink truncate">
                          {rec.name}
                        </span>
                        <span className="font-outfit text-a-body-md text-muted truncate">
                          {rec.categoryLabel} • {rec.dateLabel}
                        </span>
                      </div>
                    </div>
                    <span className="px-2.5 py-1 rounded-full bg-error-container text-on-error-container font-outfit text-a-label-sm shrink-0">
                      {x("Migrated Out")}
                    </span>
                  </div>
                  <div className="flex justify-end">
                    <button
                      type="button"
                      className="rounded-lg border border-line bg-surface-container-low px-2.5 py-1 text-xs font-bold text-ink"
                      onClick={() => setExpandedOutId(isExpanded ? null : rec.id)}
                    >
                      {isExpanded ? "Hide Details" : "View Details"}
                    </button>
                  </div>
                  {isExpanded && (
                    <div className="rounded-lg border border-line bg-surface-container-low p-3 text-xs text-ink">
                      <p><span className="font-semibold text-muted">Category:</span> {rec.categoryLabel}</p>
                      <p><span className="font-semibold text-muted">Reason:</span> {rec.reasonLabel}</p>
                      <p><span className="font-semibold text-muted">Destination:</span> {rec.destination}</p>
                      <p><span className="font-semibold text-muted">Migration Date:</span> {rec.dateLabel}</p>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(255, 255, 255)", borderTopWidth: "1px", borderTopStyle: "solid", borderTopColor: "rgb(229, 231, 235)" }}>
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-muted hover:text-ink transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-outfit text-a-label-sm">
              {x("Home")}
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors text-primary font-bold" style={{ color: "rgb(11, 127, 138)" }}>
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-outfit text-a-label-sm">
              {x("Beneficiaries")}
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-muted hover:text-ink transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-outfit text-a-label-sm">
              {x("Daily Track")}
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-muted hover:text-ink transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-outfit text-a-label-sm">
              {x("Profile")}
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}


export function MoveToLactatingPage() {
  const x = useWords();
  const { navigate, toast } = useStitch();
  const principal = usePrincipal();
  const [params] = useSearchParams();
  const wantedWoman = params.get("woman");
  const [women, setWomen] = useState<WomanAdolescentRecord[]>([]);
  const [selectedPid, setSelectedPid] = useState("");
  const today = toDateKey(new Date());
  const minDate = shiftDay(today, -183);
  const [deliveryDate, setDeliveryDate] = useState(today);
  const [babyName, setBabyName] = useState("");
  const [babySex, setBabySex] = useState<"M" | "F">("F");
  const [outcomeNotes, setOutcomeNotes] = useState("");
  const [submitError, setSubmitError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    void phase3Client
      .listWomen("PREGNANT")
      .catch(() => [] as WomanAdolescentRecord[])
      .then((remoteList) => {
        const merged = new Map<string, WomanAdolescentRecord>();
        for (const w of remoteList) merged.set(w.pseudonym_id, w);
        if (principal) {
          for (const lw of readWomen(principal)) {
            if (lw.category !== "pregnant" || merged.has(lw.id)) continue;
            merged.set(lw.id, {
              pseudonym_id: lw.id,
              category: "PREGNANT",
              full_name: lw.name,
              dob: lw.dob,
              awc_id: principal.awc_id ?? "",
              village_lgd_code: principal.village_lgd_code ?? "",
              status: "ACTIVE",
              school_going_flag: lw.school !== "no",
            });
          }
        }
        const combined = [...merged.values()];
        setWomen(combined);
        if (wantedWoman && combined.some((w) => w.pseudonym_id === wantedWoman)) {
          setSelectedPid(wantedWoman);
        } else if (combined.length > 0) {
          setSelectedPid(combined[0].pseudonym_id);
        }
      });
  }, [principal, wantedWoman]);

  const deliveryInvalid = !deliveryDate || deliveryDate > today || deliveryDate < minDate;

  const handleSubmit = async () => {
    if (deliveryInvalid) {
      toast(x("Delivery date must be within the last 6 months"));
      return;
    }
    if (!selectedPid) {
      toast("Select a pregnant woman");
      return;
    }
    setBusy(true);
    setSubmitError("");
    try {
      const res = await phase3Client.moveToLactating(selectedPid, {
        delivery_date: deliveryDate,
        baby_name: babyName.trim() || undefined,
        baby_sex: babyName.trim() ? babySex : undefined,
        outcome_notes: outcomeNotes.trim() || undefined,
      });
      if (principal) {
        writeWomen(
          principal,
          readWomen(principal).map((item) =>
            item.id === selectedPid ? { ...item, category: "lactating" as const, babyDob: deliveryDate } : item,
          ),
        );
      }
      window.dispatchEvent(new CustomEvent("poshan:women-updated"));
      toast(`Moved to Lactating: ${res.mother_pseudonym_id}`);
      setWomen((prev) => prev.filter((w) => w.pseudonym_id !== selectedPid));
      setBabyName("");
      setOutcomeNotes("");
      navigate("/beneficiaries/lactating", { replace: true });
    } catch (err) {
      const detail = serverErrorDetail(err);
      setSubmitError(detail ?? "Could not move to lactating");
      toast(detail ?? "Could not move to lactating");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-[480px] font-outfit text-a-body-md text-ink flex flex-col bg-[#F7F5F2] min-h-screen">
      <header className="bg-brand sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]">
        <div className="h-16 px-4 flex items-center gap-2">
          <button
            type="button"
            className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary"
            aria-label={x("Go back")}
            onClick={() => navigate("/beneficiaries")}
          >
            <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
          </button>
          <h1 className="truncate text-xl font-bold leading-tight text-white">
            {x("Move to Lactating")}
          </h1>
        </div>
      </header>
      <main className="flex flex-col flex-1 px-4 py-4 gap-4">
        <section className="p-4 flex flex-col gap-3 bg-white border border-[#E5E7EB] rounded-lg">
          <label className="font-bold text-ink">
            Select Pregnant Woman
            <select
              className="mt-1 w-full min-h-[48px] rounded-lg border border-[#E5E7EB] px-3"
              value={selectedPid}
              onChange={(e) => setSelectedPid(e.target.value)}
            >
              {women.length === 0 && <option value="">No pregnant women found</option>}
              {women.map((w) => (
                <option key={w.pseudonym_id} value={w.pseudonym_id}>
                  {w.full_name} ({w.pseudonym_id})
                </option>
              ))}
            </select>
          </label>
          <label className="font-bold text-ink">
            Delivery Date
            <input
              type="date"
              min={minDate}
              max={today}
              className="mt-1 w-full min-h-[48px] rounded-lg border border-[#E5E7EB] px-3"
              value={deliveryDate}
              onChange={(e) => setDeliveryDate(e.target.value)}
            />
            {deliveryInvalid && (
              <span role="alert" className="mt-1 block text-xs font-medium text-[#B91C1C]">
                {x("Delivery date must be within the last 6 months (cannot be future or > 6 months ago)")}
              </span>
            )}
          </label>
          <label className="font-bold text-ink">
            Baby Name (optional)
            <input
              type="text"
              className="mt-1 w-full min-h-[48px] rounded-lg border border-[#E5E7EB] px-3"
              placeholder="Enter newborn name to auto-mint"
              value={babyName}
              onChange={(e) => setBabyName(e.target.value)}
            />
          </label>
          <div className="flex gap-2">
            {(["F", "M"] as const).map((sx) => (
              <button
                key={sx}
                type="button"
                className={`min-h-[44px] flex-1 rounded-lg border font-bold ${
                  babySex === sx ? "bg-[#0B7F8A] text-white border-[#0B7F8A]" : "bg-white text-ink border-[#E5E7EB]"
                }`}
                onClick={() => setBabySex(sx)}
              >
                {sx === "F" ? "Girl" : "Boy"}
              </button>
            ))}
          </div>
          <label className="font-bold text-ink">
            Outcome Notes
            <input
              type="text"
              className="mt-1 w-full min-h-[48px] rounded-lg border border-[#E5E7EB] px-3"
              value={outcomeNotes}
              onChange={(e) => setOutcomeNotes(e.target.value)}
            />
          </label>
          {submitError && (
            <p role="alert" className="text-sm font-semibold text-[#B91C1C]">
              {submitError}
            </p>
          )}
          <button
            type="button"
            disabled={busy || !selectedPid || deliveryInvalid}
            className="w-full min-h-[48px] rounded-lg bg-[#0B7F8A] text-white font-bold disabled:opacity-50"
            onClick={() => void handleSubmit()}
          >
            {busy ? "Saving..." : "Confirm & Shift to Lactating"}
          </button>
        </section>
      </main>
    </div>
  );
}

export function CategoryChangesPage() {
  const x = useWords();
  const { navigate } = useStitch();
  const [items, setItems] = useState<CategoryChangeItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void phase3Client
      .getCategoryChanges()
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto w-full max-w-[480px] font-outfit text-a-body-md text-ink flex flex-col bg-[#F7F5F2] min-h-screen">
      <header className="bg-brand sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]">
        <div className="h-16 px-4 flex items-center gap-2">
          <button
            type="button"
            className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary"
            aria-label={x("Go back")}
            onClick={() => navigate("/beneficiaries")}
          >
            <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
          </button>
          <h1 className="truncate text-xl font-bold leading-tight text-white">
            {x("Category Changes")}
          </h1>
        </div>
      </header>
      <main className="flex flex-col flex-1 px-4 py-4 gap-3">
        <div className="rounded-xl bg-[#E6F7F8] border border-[#0B7F8A]/20 p-3 text-sm text-ink">
          Shows beneficiaries approaching an age milestone (for example, turning 6 months or 3 years) so their nutrition scheme transitions smoothly on time.
        </div>
        {loading ? (
          <p className="text-muted">Loading...</p>
        ) : items.length === 0 ? (
          <div className="p-4 bg-white border border-[#E5E7EB] rounded-lg text-muted">
            No upcoming age-band transitions within 30 days.
          </div>
        ) : (
          items.map((it) => (
            <div key={it.pseudonym_id} className="p-4 bg-white border border-[#E5E7EB] rounded-lg flex items-center justify-between gap-2">
              <div>
                <p className="font-bold">{it.pseudonym_id}</p>
                <p className="text-sm text-muted">
                  Age {it.age_months} months · Moving from {it.current_band === "6m-3y" ? "Take-Home Ration (6m–3y)" : it.current_band} to{" "}
                  {it.upcoming_band === "3-6y" ? "Preschool & Hot Meals (3–6y)" : it.upcoming_band}
                </p>
              </div>
              <span className="shrink-0 rounded-full bg-[#E6F7F8] text-[#0B7F8A] px-3 py-1 text-sm font-bold">
                {it.days_to_transition >= 0 ? `In ${it.days_to_transition}d` : `${Math.abs(it.days_to_transition)}d ago`}
              </span>
            </div>
          ))
        )}
      </main>
    </div>
  );
}

export function TenurePage() {
  const x = useWords();
  const { navigate } = useStitch();
  const [items, setItems] = useState<TenureRecordItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void phase3Client
      .getTenureList()
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto w-full max-w-[480px] font-outfit text-a-body-md text-ink flex flex-col bg-[#F7F5F2] min-h-screen">
      <header className="bg-brand sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]">
        <div className="h-16 px-4 flex items-center gap-2">
          <button
            type="button"
            className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary"
            aria-label={x("Go back")}
            onClick={() => navigate("/beneficiaries")}
          >
            <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
          </button>
          <h1 className="truncate text-xl font-bold leading-tight text-white">
            {x("Service End / Tenure")}
          </h1>
        </div>
      </header>
      <main className="flex flex-col flex-1 px-4 py-4 gap-3">
        <div className="rounded-xl bg-[#E6F7F8] border border-[#0B7F8A]/20 p-3 text-sm text-ink">
          Lists closed records for children who turned 6 years old (exited ICDS) or beneficiaries who migrated out, while keeping past growth records safe.
        </div>
        {loading ? (
          <p className="text-muted">Loading...</p>
        ) : items.length === 0 ? (
          <div className="p-4 bg-white border border-[#E5E7EB] rounded-lg text-muted">
            No aged-out or migrated-out beneficiaries in this centre.
          </div>
        ) : (
          items.map((it) => (
            <div key={it.pseudonym_id} className="p-4 bg-white border border-[#E5E7EB] rounded-lg flex items-center justify-between gap-2">
              <div>
                <p className="font-bold">{it.pseudonym_id}</p>
                <p className="text-sm text-muted">
                  {it.beneficiary_type} · {it.age_months}m · {it.status}
                </p>
              </div>
              <span className="rounded-full bg-gray-100 text-ink px-3 py-1 text-sm font-bold">
                {it.reason}
              </span>
            </div>
          ))
        )}
      </main>
    </div>
  );
}
