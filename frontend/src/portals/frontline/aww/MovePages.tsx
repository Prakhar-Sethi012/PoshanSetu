import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { DemoBadge } from "../../../core/ui/layout";
import { useStitch } from "../../../core/ui/stitch";

export function MigrationPage() {
  const [params] = useSearchParams();
  return params.get("tab") === "out" ? <MigratedOut /> : <MigrateIn />;
}

function MigrateIn() {
  const { soon, navigate, toast } = useStitch();
  const [id, setId] = useState("");
  return (
    <div className="mx-auto w-full max-w-[480px] bg-surface font-noto text-a-body-md text-on-surface flex flex-col min-h-screen !bg-[#F7F5F2]">
      <header className="sticky top-0 w-full z-50 bg-primary/95 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(14, 154, 167)" }}>
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label="Go back" onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-on-primary truncate">
              Beneficiaries
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface" style={{ backgroundColor: "rgb(247, 245, 242)" }}>
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full gap-4 py-4">
          <div className="bg-surface-container-low p-1 rounded-xl flex items-center gap-1 shadow-sm" aria-label="Migration direction">
            <button type="button" className="flex-1 min-h-[48px] rounded-lg bg-primary text-on-primary font-noto text-a-label-lg flex items-center justify-center transition-all shadow-sm" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)" }} aria-pressed="true">
              Migrate In
            </button>
            <button type="button" className="flex-1 min-h-[48px] rounded-lg bg-surface-container-lowest text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center transition-all" onClick={() => navigate("/migration?tab=out", { replace: true })}>
              Migrated Out
            </button>
          </div>
          <div className="flex flex-col gap-4">
            <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-4" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
              <div className="flex flex-col gap-2">
                <label htmlFor="beneficiary-id-input" className="font-noto text-a-label-lg text-on-surface">
                  ID Number or Registered Mobile *
                </label>
                <input id="beneficiary-id-input" className="w-full min-h-[48px] rounded-lg bg-surface-container-low px-4 font-noto text-a-body-md text-on-surface placeholder:text-outline focus:outline-none focus:bg-surface-container transition-colors" inputMode="numeric" placeholder="Enter Aadhaar, ABHA, or 10-digit mobile" type="text" value={id} onChange={(event) => setId(event.target.value)} />
              </div>
              <button type="button" className="w-full min-h-[48px] rounded-lg bg-primary text-on-primary font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm active:scale-[0.99] transition-transform" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)" }} onClick={() => (id.trim() ? soon() : toast("Please enter an Aadhaar, ABHA, or 10-digit mobile number."))}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified_user</span>
                <span>
                  Verify via OTP
                </span>
              </button>
            </div>
            <div className="bg-tertiary-fixed/60 text-on-tertiary-fixed rounded-xl p-4 flex items-start gap-2">
              <span className="material-symbols-outlined text-tertiary text-[20px] shrink-0 mt-0.5" aria-hidden="true">info</span>
              <p className="font-noto text-a-body-md text-on-tertiary-fixed">
                Verified profiles update into your active beneficiary list within 12 hours.
              </p>
            </div>
            <div className="flex items-center justify-between pt-1">
              <h2 className="font-outfit text-a-headline-sm text-on-surface">
                Incoming migrated profiles
              </h2>
              <span className="font-noto text-a-label-md text-primary bg-primary-fixed/40 px-2 py-1 rounded-full">
                3 profiles
              </span>
            </div>
            <div className="flex flex-col gap-2">
              <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center justify-between gap-2" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                    S
                  </div>
                  <div className="flex flex-col min-w-0">
                    <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                      Sunita Ramesh Madavi
                    </span>
                    <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                      From: AWC-GDC-004
                    </span>
                  </div>
                </div>
                <span className="shrink-0 rounded-full bg-secondary-container text-on-secondary-container px-2 py-1 font-noto text-a-label-sm">
                  Migrated Successfully
                </span>
              </div>
              <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center justify-between gap-2" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-10 h-10 rounded-full bg-primary-fixed text-on-primary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                    K
                  </div>
                  <div className="flex flex-col min-w-0">
                    <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                      Kavita Mohan Gawande
                    </span>
                    <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                      From: AWC-GDC-009
                    </span>
                  </div>
                </div>
                <span className="shrink-0 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant px-2 py-1 font-noto text-a-label-sm">
                  In Progress
                </span>
              </div>
              <div className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center justify-between gap-2" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
                <div className="flex items-center gap-2 min-w-0">
                  <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                    A
                  </div>
                  <div className="flex flex-col min-w-0">
                    <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                      Aarti Suresh Kumre
                    </span>
                    <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                      From: AWC-GDC-002
                    </span>
                  </div>
                </div>
                <span className="shrink-0 rounded-full bg-secondary-container text-on-secondary-container px-2 py-1 font-noto text-a-label-sm">
                  Migrated Successfully
                </span>
              </div>
            </div>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(255, 255, 255)", borderTopWidth: "1px", borderTopStyle: "solid", borderTopColor: "rgb(229, 231, 235)", boxShadow: "none" }}>
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm">
              Home
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors text-primary font-bold" style={{ color: "rgb(11, 127, 138)" }}>
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-noto text-a-label-sm">
              Beneficiaries
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-noto text-a-label-sm">
              Daily Track
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-noto text-a-label-sm">
              Profile
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

function MigratedOut() {
  const { soon, notSaved, navigate } = useStitch();
  const [who, setWho] = useState("");
  const [reason, setReason] = useState(0);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-surface font-noto text-a-body-md text-on-surface flex flex-col min-h-screen !bg-[#F7F5F2]">
      <header className="sticky top-0 w-full z-50 bg-primary/95 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(14, 154, 167)" }}>
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label="Go back" onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-on-primary truncate">
              Beneficiaries
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full gap-4 py-4">
          <div className="grid grid-cols-2 gap-2 p-1 bg-surface-container-low rounded-xl shadow-sm" aria-label="Migration Direction">
            <button type="button" className="min-h-[48px] rounded-lg bg-surface-container-lowest text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center gap-1 transition-all active:scale-[0.98]" onClick={() => navigate("/migration", { replace: true })}>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">login</span>
              <span>
                Migrate In
              </span>
            </button>
            <button type="button" className="min-h-[48px] rounded-lg bg-primary text-on-primary font-noto text-a-label-lg flex items-center justify-center gap-1 shadow-sm transition-all active:scale-[0.98]" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)", borderRadius: "8px" }} aria-pressed="true">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">logout</span>
              <span>
                Migrated Out
              </span>
            </button>
          </div>
          <div className="flex items-start gap-2 p-4 rounded-xl bg-secondary-container text-on-secondary-container shadow-sm">
            <span className="material-symbols-outlined text-[20px] shrink-0 mt-0.5" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">info</span>
            <p className="font-noto text-a-body-md">
              Migrated-out beneficiaries are removed from daily THR/HCM targets while preserving historical growth records.
            </p>
          </div>
          <form className="flex flex-col gap-4 p-4 rounded-xl bg-surface-container-lowest text-on-surface shadow-sm" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }} onSubmit={(event) => { event.preventDefault(); if (who.trim()) notSaved(); }}>
            <div className="flex flex-col gap-1">
              <label htmlFor="beneficiary-input" className="font-noto text-a-label-lg text-on-surface">
                {"Select active beneficiary"}{" "}
                <span className="text-tertiary">
                  *
                </span>
              </label>
              <div className="relative flex items-center">
                <span className="material-symbols-outlined text-[20px] text-on-surface-variant absolute left-3 pointer-events-none" aria-hidden="true">search</span>
                <input id="beneficiary-input" className="w-full min-h-[48px] pl-10 pr-10 rounded-lg bg-surface-container-low text-on-surface placeholder:text-on-surface-variant font-noto text-a-body-md focus:outline-none focus:bg-surface-container transition-colors" autoComplete="off" placeholder="Search or select beneficiary..." type="text" required value={who} onChange={(event) => setWho(event.target.value)} />
                <span className="material-symbols-outlined text-[20px] text-on-surface-variant absolute right-3 pointer-events-none" aria-hidden="true">expand_more</span>
              </div>
            </div>
            <div className="flex flex-col gap-1">
              <span className="font-noto text-a-label-lg text-on-surface">
                {"Migration reason"}{" "}
                <span className="text-tertiary">
                  *
                </span>
              </span>
              <div className="grid grid-cols-2 gap-2" aria-label="Migration reason">
                <button type="button" className={reason === 0 ? "min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-noto text-a-label-md flex items-center justify-center text-center shadow-sm transition-all active:scale-[0.98]" : "min-h-[48px] px-2 rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-md flex items-center justify-center text-center transition-all active:scale-[0.98]"} aria-checked="true" aria-pressed={reason === 0} onClick={() => setReason(0)}>
                  Temporary Relocation
                </button>
                <button type="button" className={reason === 1 ? "min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-noto text-a-label-md flex items-center justify-center text-center shadow-sm transition-all active:scale-[0.98]" : "min-h-[48px] px-2 rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-md flex items-center justify-center text-center transition-all active:scale-[0.98]"} aria-checked="false" aria-pressed={reason === 1} onClick={() => setReason(1)}>
                  Permanent Move
                </button>
              </div>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="destination-input" className="font-noto text-a-label-lg text-on-surface">
                {"Destination AWC / Village"}{" "}
                <span className="font-noto text-a-body-md text-on-surface-variant">
                  (optional)
                </span>
              </label>
              <input id="destination-input" className="w-full min-h-[48px] px-4 rounded-lg bg-surface-container-low text-on-surface placeholder:text-on-surface-variant font-noto text-a-body-md focus:outline-none focus:bg-surface-container transition-colors" placeholder="e.g. AWC-GDC-007 or village name" type="text" />
            </div>
            <button type="submit" className="w-full min-h-[52px] mt-1 rounded-lg bg-primary text-on-primary font-noto text-a-label-lg flex items-center justify-center gap-2 shadow-sm hover:bg-primary-container transition-all active:scale-[0.98]" style={{ backgroundColor: "rgb(11, 127, 138)", color: "rgb(255, 255, 255)", borderRadius: "8px" }} onClick={soon}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">how_to_reg</span>
              <span>
                Mark as Migrated Out
              </span>
            </button>
          </form>
          <div className="flex items-center justify-between pt-1">
            <h2 className="font-outfit text-a-headline-sm text-on-surface">
              Migrated out log
            </h2>
            <span className="px-2.5 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
              2 Records
            </span>
          </div>
          <div className="flex flex-col gap-2">
            <div className="flex items-center justify-between gap-2 p-4 rounded-xl bg-surface-container-lowest text-on-surface shadow-sm" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-outfit text-a-headline-sm flex items-center justify-center shrink-0">
                  R
                </div>
                <div className="flex flex-col min-w-0">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Rohan Tukaram Patil
                  </span>
                  <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                    Child 6M–3Y • 18 Nov 2024
                  </span>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-error-container text-on-error-container font-noto text-a-label-sm shrink-0">
                Migrated Out
              </span>
            </div>
            <div className="flex items-center justify-between gap-2 p-4 rounded-xl bg-surface-container-lowest text-on-surface shadow-sm" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container font-outfit text-a-headline-sm flex items-center justify-center shrink-0">
                  M
                </div>
                <div className="flex flex-col min-w-0">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Meena Rajesh Alam
                  </span>
                  <span className="font-noto text-a-body-md text-on-surface-variant truncate">
                    Pregnant Woman • 12 Nov 2024
                  </span>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-error-container text-on-error-container font-noto text-a-label-sm shrink-0">
                Migrated Out
              </span>
            </div>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(255, 255, 255)", borderTopWidth: "1px", borderTopStyle: "solid", borderTopColor: "rgb(229, 231, 235)" }}>
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm">
              Home
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors text-primary font-bold" style={{ color: "rgb(11, 127, 138)" }}>
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-noto text-a-label-sm">
              Beneficiaries
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-noto text-a-label-sm">
              Daily Track
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-noto text-a-label-sm">
              Profile
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function MoveToLactatingPage() {
  const { notSaved, navigate } = useStitch();
  const [outcome, setOutcome] = useState(0);
  const [gender, setGender] = useState(0);
  return (
    <div className="mx-auto w-full max-w-[480px] font-noto text-a-body-md text-on-surface flex flex-col bg-[#F7F5F2] font-outfit min-h-screen">
      <header className="sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)] bg-[#0E9AA7]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label="Go back" onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-on-primary truncate">
              Beneficiaries
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full gap-4 py-4">
          <section className="p-4 flex items-start gap-3 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
            <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-tertiary flex items-center justify-center font-outfit text-a-headline-sm shrink-0">
              S
            </div>
            <div className="flex flex-col min-w-0 flex-1">
              <h2 className="font-outfit text-a-headline-sm text-on-surface truncate">
                Sunita Ramesh Madavi
              </h2>
              <p className="font-noto text-a-body-md text-on-surface-variant mt-0.5">
                LMP: 14 Mar 2026 • Month 8
              </p>
              <div className="mt-2">
                <span className="inline-flex items-center gap-1 bg-secondary-container text-on-secondary-container rounded-full px-3 py-1 font-noto text-a-label-sm">
                  <span className="material-symbols-outlined text-[14px]" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">verified</span>
                  {" "}{"Eligible (7m+ Verified)"}
                </span>
              </div>
            </div>
          </section>
          <section className="p-4 flex flex-col gap-4 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
            <div className="flex flex-col gap-2">
              <label className="font-noto text-a-label-lg text-on-surface">
                Delivery Outcome *
              </label>
              <div className="grid grid-cols-3 gap-2" aria-label="Delivery Outcome">
                <button type="button" className={outcome === 0 ? "min-h-[48px] px-2 py-2 rounded-lg text-on-primary font-noto text-a-label-md flex items-center justify-center text-center leading-tight transition-colors bg-[#0B7F8A]" : "min-h-[48px] px-2 py-2 rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-md flex items-center justify-center text-center leading-tight transition-colors"} aria-pressed={outcome === 0} onClick={() => setOutcome(0)}>
                  Live Birth
                </button>
                <button type="button" className={outcome === 1 ? "min-h-[48px] px-2 py-2 rounded-lg text-on-primary font-noto text-a-label-md flex items-center justify-center text-center leading-tight transition-colors bg-[#0B7F8A]" : "min-h-[48px] px-2 py-2 rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-md flex items-center justify-center text-center leading-tight transition-colors"} aria-pressed={outcome === 1} onClick={() => setOutcome(1)}>
                  {"Miscarriage / Abortion (<20w)"}
                </button>
                <button type="button" className={outcome === 2 ? "min-h-[48px] px-2 py-2 rounded-lg text-on-primary font-noto text-a-label-md flex items-center justify-center text-center leading-tight transition-colors bg-[#0B7F8A]" : "min-h-[48px] px-2 py-2 rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-md flex items-center justify-center text-center leading-tight transition-colors"} aria-pressed={outcome === 2} onClick={() => setOutcome(2)}>
                  {"Still Birth (>20w)"}
                </button>
              </div>
            </div>
            <div className="flex flex-col gap-2">
              <label htmlFor="delivery-date" className="font-noto text-a-label-lg text-on-surface">
                Delivery Date *
              </label>
              <div className="min-h-[48px] bg-surface-container-low rounded-lg px-3 flex items-center justify-between gap-2">
                <input id="delivery-date" className="w-full bg-transparent text-on-surface placeholder:text-on-surface-variant font-noto text-a-body-lg focus:outline-none" inputMode="numeric" placeholder="DD/MM/YYYY" type="text" />
                <span className="material-symbols-outlined text-on-surface-variant text-[20px] shrink-0" aria-hidden="true">calendar_today</span>
              </div>
            </div>
          </section>
          <section className={"overflow-hidden flex flex-col transition-opacity duration-200 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg " + (outcome === 0 ? "" : "opacity-50 pointer-events-none")}>
            <div className="bg-secondary-container text-on-secondary-container px-4 py-3 flex items-center gap-2">
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">child_care</span>
              <span className="font-noto text-a-label-lg">
                Mandatory Infant Details
              </span>
            </div>
            <div className="p-4 flex flex-col gap-4">
              <div className="flex flex-col gap-2">
                <label className="font-noto text-a-label-lg text-on-surface">
                  Infant Gender *
                </label>
                <div className="grid grid-cols-2 gap-2" aria-label="Infant Gender">
                  <button type="button" className={gender === 0 ? "min-h-[48px] rounded-lg text-on-primary font-noto text-a-label-lg flex items-center justify-center gap-1.5 transition-colors bg-[#0B7F8A]" : "min-h-[48px] rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center gap-1.5 transition-colors"} aria-pressed={gender === 0} onClick={() => setGender(0)}>
                    <span className="material-symbols-outlined text-[18px]" aria-hidden="true">female</span>
                    {" "}{"Girl"}
                  </button>
                  <button type="button" className={gender === 1 ? "min-h-[48px] rounded-lg text-on-primary font-noto text-a-label-lg flex items-center justify-center gap-1.5 transition-colors bg-[#0B7F8A]" : "min-h-[48px] rounded-lg bg-surface-container-low text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center gap-1.5 transition-colors"} aria-pressed={gender === 1} onClick={() => setGender(1)}>
                    <span className="material-symbols-outlined text-[18px]" aria-hidden="true">male</span>
                    {" "}{"Boy"}
                  </button>
                </div>
              </div>
              <div className="flex flex-col gap-2">
                <label htmlFor="birth-weight" className="font-noto text-a-label-lg text-on-surface">
                  Birth Weight (kg) *
                </label>
                <div className="min-h-[48px] bg-surface-container-low rounded-lg px-3 flex items-center justify-between gap-2">
                  <input id="birth-weight" className="w-full bg-transparent text-on-surface placeholder:text-on-surface-variant font-noto text-a-body-lg focus:outline-none" min="0" placeholder="Enter weight" step="0.01" type="number" />
                  <span className="font-noto text-a-label-md text-on-surface-variant bg-surface-container px-2 py-1 rounded">
                    kg
                  </span>
                </div>
              </div>
              <div className="flex flex-col gap-2">
                <label htmlFor="birth-length" className="font-noto text-a-label-lg text-on-surface">
                  Birth Height / Length (cm) *
                </label>
                <div className="min-h-[48px] bg-surface-container-low rounded-lg px-3 flex items-center justify-between gap-2">
                  <input id="birth-length" className="w-full bg-transparent text-on-surface placeholder:text-on-surface-variant font-noto text-a-body-lg focus:outline-none" min="0" placeholder="Enter length" step="0.1" type="number" />
                  <span className="font-noto text-a-label-md text-on-surface-variant bg-surface-container px-2 py-1 rounded">
                    cm
                  </span>
                </div>
              </div>
            </div>
          </section>
          <div className="bg-error-container text-on-error-container rounded-xl p-3.5 flex items-start gap-3">
            <span className="material-symbols-outlined text-[20px] shrink-0 mt-0.5" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">error</span>
            <p className="font-noto text-a-body-md">
              If Miscarriage or Still Birth is selected, profile closes pregnancy tracking and moves to Inactive Log.
            </p>
          </div>
          <button type="button" className="w-full min-h-[52px] text-on-primary font-noto text-a-label-lg flex items-center justify-center gap-2 active:scale-[0.99] transition-transform bg-[#0B7F8A] rounded-lg" onClick={notSaved}>
            <span>
              {"Confirm & Shift to Lactating Mother"}
            </span>
            <span className="material-symbols-outlined text-[20px]" aria-hidden="true">arrow_forward</span>
          </button>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)]">
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm">
              Home
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors font-bold text-[#0B7F8A]">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-noto text-a-label-sm">
              Beneficiaries
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-noto text-a-label-sm">
              Daily Track
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-noto text-a-label-sm">
              Profile
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function CategoryChangesPage() {
  const { navigate } = useStitch();
  const [tab, setTab] = useState(0);
  return (
    <div className="mx-auto w-full max-w-[480px] font-noto text-a-body-md text-on-surface flex flex-col bg-[#F7F5F2] font-outfit min-h-screen">
      <header className="sticky top-0 w-full z-50 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)] bg-[#0E9AA7]">
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label="Go back" onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-on-primary truncate">
              Beneficiaries
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-[#F7F5F2]">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full gap-4 pt-2">
          <div className="grid grid-cols-2 gap-1 p-1 bg-surface-container rounded-xl" aria-label="Category change views">
            <button type="button" className={tab === 0 ? "flex-1 min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-noto text-a-label-lg flex items-center justify-center text-center transition-all shadow-sm" : "flex-1 min-h-[48px] px-2 rounded-lg bg-surface-container-lowest text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center text-center transition-all"} role="tab" aria-selected={tab === 0} onClick={() => setTab(0)}>
              Upcoming (Next 30 Days)
            </button>
            <button type="button" className={tab === 1 ? "flex-1 min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-noto text-a-label-lg flex items-center justify-center text-center transition-all shadow-sm" : "flex-1 min-h-[48px] px-2 rounded-lg bg-surface-container-lowest text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center text-center transition-all"} role="tab" aria-selected={tab === 1} onClick={() => setTab(1)}>
              Auto-Migrated Log
            </button>
          </div>
          <div className="flex items-start gap-2 p-4 rounded-xl bg-tertiary-fixed text-on-tertiary-fixed-variant shadow-sm">
            <span className="material-symbols-outlined text-[20px] shrink-0 mt-0.5" style={{ fontVariationSettings: "'FILL' 1" }} aria-hidden="true">info</span>
            <p className="font-noto text-a-body-md">
              Children automatically shift brackets (0–6M → 6M–3Y → 3–6Y) on their Date of Birth.
            </p>
          </div>
          {tab === 0 && (
          <div className="flex flex-col gap-2">
            <div className="bg-surface-container-lowest p-4 flex items-center justify-between gap-2 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                  K
                </div>
                <div className="flex flex-col min-w-0 gap-1">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Kiran A. Madavi
                  </span>
                  <span className="font-noto text-a-label-md text-on-surface-variant">
                    DOB: 18 Dec 2023
                  </span>
                  <div className="flex items-center">
                    <span className="inline-flex items-center px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                      0–6M → 6M–3Y
                    </span>
                  </div>
                </div>
              </div>
              <span className="shrink-0 px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm">
                In 6 days
              </span>
            </div>
            <div className="bg-surface-container-lowest p-4 flex items-center justify-between gap-2 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                  P
                </div>
                <div className="flex flex-col min-w-0 gap-1">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Pooja D. Kumre
                  </span>
                  <span className="font-noto text-a-label-md text-on-surface-variant">
                    DOB: 24 Dec 2021
                  </span>
                  <div className="flex items-center">
                    <span className="inline-flex items-center px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                      6M–3Y → 3–6Y
                    </span>
                  </div>
                </div>
              </div>
              <span className="shrink-0 px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm">
                In 12 days
              </span>
            </div>
            <div className="bg-surface-container-lowest p-4 flex items-center justify-between gap-2 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                  A
                </div>
                <div className="flex flex-col min-w-0 gap-1">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Aarav M. Gawande
                  </span>
                  <span className="font-noto text-a-label-md text-on-surface-variant">
                    DOB: 02 Jan 2024
                  </span>
                  <div className="flex items-center">
                    <span className="inline-flex items-center px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                      0–6M → 6M–3Y
                    </span>
                  </div>
                </div>
              </div>
              <span className="shrink-0 px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm">
                In 21 days
              </span>
            </div>
            <div className="bg-surface-container-lowest p-4 flex items-center justify-between gap-2 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                  R
                </div>
                <div className="flex flex-col min-w-0 gap-1">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Riya K. Patil
                  </span>
                  <span className="font-noto text-a-label-md text-on-surface-variant">
                    DOB: 08 Jan 2022
                  </span>
                  <div className="flex items-center">
                    <span className="inline-flex items-center px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                      6M–3Y → 3–6Y
                    </span>
                  </div>
                </div>
              </div>
              <span className="shrink-0 px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm">
                In 27 days
              </span>
            </div>
          </div>
          )}
          {tab === 1 && (
          <div className="flex flex-col gap-2">
            <div className="bg-surface-container-lowest p-4 flex items-center justify-between gap-2 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                  S
                </div>
                <div className="flex flex-col min-w-0 gap-1">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Soham V. Meshram
                  </span>
                  <span className="font-noto text-a-label-md text-on-surface-variant">
                    Migrated: 09 Dec 2024
                  </span>
                  <div className="flex items-center">
                    <span className="inline-flex items-center px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                      0–6M → 6M–3Y
                    </span>
                  </div>
                </div>
              </div>
              <span className="shrink-0 px-2 py-1 rounded-full bg-secondary-container text-on-secondary-container font-noto text-a-label-sm">
                Completed
              </span>
            </div>
            <div className="bg-surface-container-lowest p-4 flex items-center justify-between gap-2 bg-[#FFFFFF] border border-[#E5E7EB] rounded-lg">
              <div className="flex items-center gap-2 min-w-0">
                <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center shrink-0 font-outfit text-a-headline-sm">
                  N
                </div>
                <div className="flex flex-col min-w-0 gap-1">
                  <span className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Neha R. Alam
                  </span>
                  <span className="font-noto text-a-label-md text-on-surface-variant">
                    Migrated: 03 Dec 2024
                  </span>
                  <div className="flex items-center">
                    <span className="inline-flex items-center px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                      6M–3Y → 3–6Y
                    </span>
                  </div>
                </div>
              </div>
              <span className="shrink-0 px-2 py-1 rounded-full bg-secondary-container text-on-secondary-container font-noto text-a-label-sm">
                Completed
              </span>
            </div>
          </div>
          )}
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)] bg-[#FFFFFF] border-t border-[#E5E7EB]">
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm">
              Home
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors font-bold text-[#0B7F8A]">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-noto text-a-label-sm">
              Beneficiaries
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-noto text-a-label-sm">
              Daily Track
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-noto text-a-label-sm">
              Profile
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function TenurePage() {
  const { navigate, toast } = useStitch();
  const [tab, setTab] = useState(0);
  return (
    <div className="mx-auto w-full max-w-[480px] bg-surface font-noto text-a-body-md text-on-surface flex flex-col min-h-screen !bg-[#F7F5F2]">
      <header className="sticky top-0 w-full z-50 bg-primary/95 backdrop-blur-xl pt-safe shadow-[0_1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(14, 154, 167)" }}>
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <button type="button" className="w-12 h-12 flex items-center justify-center rounded-full text-on-primary hover:bg-primary-container/40 transition-colors" aria-label="Go back" onClick={() => navigate("/beneficiaries")}>
              <span className="material-symbols-outlined" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="font-outfit text-a-headline-sm text-on-primary truncate">
              Beneficiaries
            </h1>
          </div>
          <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center">
            <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface" style={{ backgroundColor: "rgb(247, 245, 242)" }}>
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full gap-4 pb-6">
          <div className="bg-surface-container-low p-1 rounded-xl flex items-center gap-1 shadow-sm" aria-label="Tenure and Inactive Views">
            <button type="button" className={tab === 0 ? "flex-1 min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-noto text-a-label-lg flex items-center justify-center text-center transition-all shadow-sm" : "flex-1 min-h-[48px] px-2 rounded-lg bg-surface-container-lowest text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center text-center transition-all"} role="tab" aria-selected={tab === 0} onClick={() => setTab(0)}>
              <span className="truncate">
                Upcoming Inactive (30d)
              </span>
            </button>
            <button type="button" className={tab === 1 ? "flex-1 min-h-[48px] px-2 rounded-lg bg-[#0B7F8A] text-on-primary font-noto text-a-label-lg flex items-center justify-center text-center transition-all shadow-sm" : "flex-1 min-h-[48px] px-2 rounded-lg bg-surface-container-lowest text-on-surface-variant font-noto text-a-label-lg flex items-center justify-center text-center transition-all"} role="tab" aria-selected={tab === 1} onClick={() => setTab(1)}>
              <span className="truncate">
                Inactive Log
              </span>
            </button>
          </div>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-2" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center">
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">rule</span>
                </div>
                <h2 className="font-outfit text-a-headline-sm text-on-surface">
                  Tenure Rules
                </h2>
              </div>
              <span className="px-2 py-1 rounded-full bg-surface-container-low text-on-surface-variant font-noto text-a-label-sm">
                Auto-managed
              </span>
            </div>
            <div className="grid grid-cols-1 gap-1 pt-1">
              <div className="flex items-center justify-between bg-surface-container-low/60 rounded-lg px-2 py-2">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="w-2.5 h-2.5 rounded-full bg-tertiary shrink-0" />
                  <span className="font-noto text-a-body-md-medium text-on-surface truncate">
                    Pregnant Women
                  </span>
                </div>
                <span className="px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm shrink-0">
                  10 months
                </span>
              </div>
              <div className="flex items-center justify-between bg-surface-container-low/60 rounded-lg px-2 py-2">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="w-2.5 h-2.5 rounded-full bg-primary shrink-0" />
                  <span className="font-noto text-a-body-md-medium text-on-surface truncate">
                    Lactating Mothers
                  </span>
                </div>
                <span className="px-2 py-1 rounded-full bg-secondary-container text-on-secondary-container font-noto text-a-label-sm shrink-0">
                  Infant reaches 6M
                </span>
              </div>
              <div className="flex items-center justify-between bg-surface-container-low/60 rounded-lg px-2 py-2">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="w-2.5 h-2.5 rounded-full bg-primary-container shrink-0" />
                  <span className="font-noto text-a-body-md-medium text-on-surface truncate">
                    Children
                  </span>
                </div>
                <span className="px-2 py-1 rounded-full bg-primary-fixed text-on-primary-fixed-variant font-noto text-a-label-sm shrink-0">
                  Turns 6 years
                </span>
              </div>
              <div className="flex items-center justify-between bg-surface-container-low/60 rounded-lg px-2 py-2">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="w-2.5 h-2.5 rounded-full bg-tertiary-container shrink-0" />
                  <span className="font-noto text-a-body-md-medium text-on-surface truncate">
                    Adolescent Girls
                  </span>
                </div>
                <span className="px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm shrink-0">
                  Turns 18 years
                </span>
              </div>
            </div>
          </section>
          {tab === 0 && (
          <section className="flex flex-col gap-2">
            <div className="flex items-center justify-between px-1">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase">
                Upcoming Transitions (2)
              </span>
              <span className="font-noto text-a-label-sm text-primary">
                Next 30 days
              </span>
            </div>
            <article className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center gap-4 active:scale-[0.99] transition-transform cursor-pointer" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }} onClick={() => toast(`Lata Mohan Kumre — Tenure Completion. Lactating Mother • Infant: 5m 22d`)}>
              <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center font-outfit text-a-headline-sm shrink-0">
                L
              </div>
              <div className="flex-1 min-w-0 flex flex-col gap-1">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Lata Mohan Kumre
                  </h3>
                  <span className="material-symbols-outlined text-on-surface-variant text-[18px] shrink-0" aria-hidden="true">chevron_right</span>
                </div>
                <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                  Lactating Mother • Infant: 5m 22d
                </p>
                <div className="pt-1">
                  <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">schedule</span>
                    {" "}{"Tenure Completion"}
                  </span>
                </div>
              </div>
            </article>
            <article className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center gap-4 active:scale-[0.99] transition-transform cursor-pointer" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }} onClick={() => toast(`Meera S. Gawande — Tenure Completion. Child 3–6Y • Turns 6y on 14 Dec`)}>
              <div className="w-10 h-10 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant flex items-center justify-center font-outfit text-a-headline-sm shrink-0">
                M
              </div>
              <div className="flex-1 min-w-0 flex flex-col gap-1">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Meera S. Gawande
                  </h3>
                  <span className="material-symbols-outlined text-on-surface-variant text-[18px] shrink-0" aria-hidden="true">chevron_right</span>
                </div>
                <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                  Child 3–6Y • Turns 6y on 14 Dec
                </p>
                <div className="pt-1">
                  <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-surface-container text-on-surface-variant font-noto text-a-label-sm">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">schedule</span>
                    {" "}{"Tenure Completion"}
                  </span>
                </div>
              </div>
            </article>
          </section>
          )}
          {tab === 1 && (
          <section className="flex flex-col gap-2">
            <div className="flex items-center justify-between px-1">
              <span className="font-outfit text-a-section-indicator text-on-surface-variant uppercase">
                Recent Inactive Log (2)
              </span>
              <span className="font-noto text-a-label-sm text-on-surface-variant">
                Archived
              </span>
            </div>
            <article className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center gap-4 active:scale-[0.99] transition-transform cursor-pointer" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }} onClick={() => toast(`Savita Rajesh Alam — Miscarriage. Pregnant Woman • 18 Nov 2024`)}>
              <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center font-outfit text-a-headline-sm shrink-0">
                S
              </div>
              <div className="flex-1 min-w-0 flex flex-col gap-1">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Savita Rajesh Alam
                  </h3>
                  <span className="material-symbols-outlined text-on-surface-variant text-[18px] shrink-0" aria-hidden="true">chevron_right</span>
                </div>
                <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                  Pregnant Woman • 18 Nov 2024
                </p>
                <div className="pt-1">
                  <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-error-container text-on-error-container font-noto text-a-label-sm">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">heart_broken</span>
                    {" "}{"Miscarriage"}
                  </span>
                </div>
              </div>
            </article>
            <article className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex items-center gap-4 active:scale-[0.99] transition-transform cursor-pointer" style={{ backgroundColor: "rgb(255, 255, 255)", border: "1px solid rgb(229, 231, 235)", borderRadius: "8px", boxShadow: "none" }} onClick={() => toast(`Priya T. Patil — Deactivated by Admin. Adolescent Girl • 10 Nov 2024`)}>
              <div className="w-10 h-10 rounded-full bg-secondary-container text-on-secondary-container flex items-center justify-center font-outfit text-a-headline-sm shrink-0">
                P
              </div>
              <div className="flex-1 min-w-0 flex flex-col gap-1">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-noto text-a-body-lg-medium text-on-surface truncate">
                    Priya T. Patil
                  </h3>
                  <span className="material-symbols-outlined text-on-surface-variant text-[18px] shrink-0" aria-hidden="true">chevron_right</span>
                </div>
                <p className="font-noto text-a-body-md text-on-surface-variant truncate">
                  Adolescent Girl • 10 Nov 2024
                </p>
                <div className="pt-1">
                  <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-tertiary-fixed text-on-tertiary-fixed-variant font-noto text-a-label-sm">
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">admin_panel_settings</span>
                    {" "}{"Deactivated by Admin"}
                  </span>
                </div>
              </div>
            </article>
          </section>
          )}
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest/90 backdrop-blur-xl shadow-[0_-1px_8px_rgba(0,0,0,0.04)]" style={{ backgroundColor: "rgb(255, 255, 255)", borderTopWidth: "1px", borderTopStyle: "solid", borderTopColor: "rgb(229, 231, 235)", boxShadow: "none" }}>
        <div className="flex justify-around items-center h-16 px-2">
          <Link to="/home" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">home</span>
            <span className="font-noto text-a-label-sm">
              Home
            </span>
          </Link>
          <Link to="/beneficiaries" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 transition-colors text-primary font-bold" style={{ color: "rgb(11, 127, 138)" }}>
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">group</span>
            <span className="font-noto text-a-label-sm">
              Beneficiaries
            </span>
          </Link>
          <Link to="/daily-track" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">fact_check</span>
            <span className="font-noto text-a-label-sm">
              Daily Track
            </span>
          </Link>
          <Link to="/profile" className="flex flex-col items-center justify-center gap-1 min-w-[48px] min-h-[48px] px-2 text-on-surface-variant hover:text-on-surface transition-colors">
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">person</span>
            <span className="font-noto text-a-label-sm">
              Profile
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}
