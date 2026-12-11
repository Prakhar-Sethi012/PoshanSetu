import { useEffect, useRef, useState, type FormEvent } from "react";
import { useSearchParams } from "react-router-dom";
import { apiClient } from "../../../api/client";
import { phase3Client } from "../../../api/phase3Client";
import type { FraudAlertItem, GrievanceTicketResponse } from "../../../api/phase3Types";
import type { CaseListResponse, CaseWorklistItem } from "../../../api/types";
import {
  computeCdpoIncentives,
  createCdpoAwc,
  createCdpoStaff,
  createCdpoWatchAction,
  decideCdpoIncentive,
  listCdpoAwcs,
  listCdpoIncentives,
  listCdpoStaff,
  listCdpoSyncLogs,
  listCdpoVisitLogs,
  listCdpoWatchActions,
  resetCdpoStaffMpin,
  updateCdpoAwc,
  updateCdpoStaff,
  getCdpoWatchList,
} from "../../../api/phase4Client";
import type {
  AwcCreateInput,
  AwcDirectoryItem,
  AwcUpdateInput,
  CdpoStaffCreateInput,
  CdpoStaffItem,
  CdpoStaffUpdateInput,
  CdpoSyncLogsResponse,
  CdpoVisitLogItem,
  CdpoWatchAction,
  CdpoWatchActionCreate,
  CdpoWatchActionType,
  CdpoWatchListItem,
  IncentiveApprovalItem,
} from "../../../api/phase4Types";
import { BottomNav, Header, LanguageSelect } from "../../../core/ui/layout";
import { useTranslation } from "react-i18next";
import { writeJson, readJson } from "../../../core/storage";
import { hideBroken, PhotoButton, useStitch, useWords } from "../../../core/ui/stitch";

const SUPERVISOR_PHONE = "+919876500021";

/** A new one-time PIN for a worker or supervisor. */
function newPin(): string {
  return String(1000 + Math.floor(Math.random() * 9000));
}

/** Dials a number on the phone. */
function callPhone(phone: string) {
  window.location.href = `tel:${phone}`;
}

export function FieldVisitPage() {
  const x = useWords();
  const { t } = useTranslation("common");
  const { toast } = useStitch();
  const [started, setStarted] = useState(false);
  const [remarks, setRemarks] = useState("");
  const [saved, setSaved] = useState(false);
  const play = () => {
    if (!remarks.trim()) return toast(t("cdpo.no_remarks"));
    if (!("speechSynthesis" in window)) return toast(t("family.mic_none"));
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(remarks));
  };
  const saveVisit = () => {
    const list = readJson<Array<{ at: string; remarks: string }>>("ps:shared:cdpo-visits", []);
    if (!writeJson("ps:shared:cdpo-visits", [{ at: new Date().toISOString(), remarks: remarks.trim() }, ...list].slice(0, 50))) {
      return toast(t("storage", { ns: "errors" }));
    }
    setSaved(true);
    toast(t("cdpo.visit_saved"));
  };
  const [done, setDone] = useState([true, true, true, false, true, true]);
  return (
    <div className="font-outfit mx-auto w-full max-w-[480px] bg-surface text-ink antialiased flex flex-col min-h-screen">
      <Header title={x("Field supervision")} backTo="/home" action={<LanguageSelect />} />
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex flex-col w-full mx-auto gap-4 pb-6">
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-3 text-ink border border-[#E5E7EB]">
            <div className="flex items-start justify-between gap-2">
              <div className="flex flex-col min-w-0">
                <div className="flex items-center gap-1">
                  <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <span className="material-symbols-outlined text-primary text-[20px]" aria-hidden="true">location_city</span>
                  </div>
                  <h2 className="text-lg font-outfit text-ink truncate">
                    {x("AWC Navegaon-02")}
                  </h2>
                </div>
                <p className="text-sm font-outfit text-muted mt-1">
                  {x("Worker:")}{" "}
                  <span className="font-semibold text-ink">
                    {x("Sunita M.")}
                  </span>
                  {" "}{x("• Sector 4")}
                </p>
              </div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-sm font-outfit flex-shrink-0 font-semibold">
                <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                {" "}{x("Assigned")}
              </span>
            </div>
            <div className="flex items-center gap-1 bg-surface-container-low px-3 py-2.5 rounded-lg text-ink">
              <span className="material-symbols-outlined text-[18px] text-primary flex-shrink-0" aria-hidden="true">check_circle</span>
              <p className="text-sm font-outfit tracking-tight truncate text-ink">
                {x("GPS location saved")}{" "}
                <span className="text-muted font-normal">
                  {x("(accurate to 3m)")}
                </span>
              </p>
            </div>
            <button type="button" className={started ? "w-full min-h-[48px] bg-surface-container text-primary font-outfit text-base rounded-lg shadow-sm flex items-center justify-center gap-1 active:scale-[0.98] transition-all font-semibold" : "w-full min-h-[48px] bg-primary active:bg-primary-container text-on-primary font-outfit text-base rounded-lg shadow-sm flex items-center justify-center gap-1 active:scale-[0.98] transition-all font-semibold"} aria-pressed={started} onClick={() => setStarted(true)}><span className="material-symbols-outlined text-[20px]" aria-hidden="true">{started ? "check" : "play_circle"}</span><span>{started ? x("Visit Started") : x("Start visit")}</span></button>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-3 border border-[#E5E7EB]">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <h3 className="text-lg font-outfit text-ink" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Visit checklist")}
                </h3>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-primary/10 text-primary text-sm font-outfit">{done.filter(Boolean).length} / {done.length} {x("done")}</span>
            </div>
            <div className="flex flex-col gap-2 pt-1">
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[0]} onChange={(event) => setDone(done.map((value, index) => (index === 0 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Drinking water")}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-sm font-outfit flex-shrink-0">
                  {x("Working")}
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[1]} onChange={(event) => setDone(done.map((value, index) => (index === 1 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Clean toilet")}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-sm font-outfit flex-shrink-0">
                  {x("Working")}
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[2]} onChange={(event) => setDone(done.map((value, index) => (index === 2 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Kitchen & food")}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-surface-container text-primary text-sm font-outfit flex-shrink-0 font-semibold">
                  {x("Cooking meal today")}
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-error-container/20 cursor-pointer active:bg-error-container/30 transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-error flex-shrink-0 cursor-pointer" type="checkbox" checked={done[3]} onChange={(event) => setDone(done.map((value, index) => (index === 3 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-base font-outfit text-error truncate">
                      {x("Electricity & lights")}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-error-container text-on-error-container text-sm font-outfit flex-shrink-0">
                  {x("Fault reported")}
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[4]} onChange={(event) => setDone(done.map((value, index) => (index === 4 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Weighing scale working")}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-surface-container text-primary text-sm font-outfit flex-shrink-0 font-semibold">
                  {x("Checked today")}
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[5]} onChange={(event) => setDone(done.map((value, index) => (index === 5 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Children present")}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-sm font-outfit flex-shrink-0 font-semibold">
                  {x("24 of 28 children")}
                </span>
              </label>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-3 border border-[#E5E7EB]">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <h3 className="text-lg font-outfit text-ink" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Photos & voice note")}
                </h3>
                <p className="text-sm font-outfit text-muted">
                  {x("Saved with time and location")}
                </p>
              </div>
              <span className="material-symbols-outlined text-primary text-[20px]" aria-hidden="true">verified</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div className="flex flex-col gap-1.5">
                <div className="relative w-full aspect-square rounded-lg bg-surface-container overflow-hidden group">
                  <img className="w-full h-full object-cover" alt="" src="https://lh3.googleusercontent.com/aida-public/AB6AXuCHITMd7KsX21xEsOdUe1h_lwFYDfmY63tEDJOGI7b-D9pTuKBx5RsJjJOZTE268aa5COdaCS94f9P-kByYLCxMrgjw2rq4lAGRjPCRT99kK7U4PVOogrfS3v8ZhFlJzCFouKs8Ty8pftQdwhvkLCrCa_PLYbf4SIefGl0IPXkOs9WiGZx5cauqt8sxY50onxfUtK-DHkLQLHjEIbUkB-DHmmHzuFDGzq5_VnK4a7XV" onError={hideBroken} />
                  <div className="absolute inset-0 bg-gradient-to-t from-inverse-surface/80 via-transparent to-transparent flex flex-col justify-end p-2">
                    <span className="inline-flex items-center gap-1 text-sm text-inverse-on-surface font-semibold">
                      <span className="material-symbols-outlined text-sm" aria-hidden="true">location_on</span>
                      {" "}{x("Saved")}
                    </span>
                  </div>
                </div>
                <span className="text-sm font-outfit text-muted text-center truncate">
                  {x("Center building")}
                </span>
              </div>
              <div className="flex flex-col gap-1.5">
                <div className="relative w-full aspect-square rounded-lg bg-surface-container overflow-hidden group">
                  <img className="w-full h-full object-cover" alt="" src="https://lh3.googleusercontent.com/aida-public/AB6AXuC-Fafnem08JNl6tX7qiIDkJwPZgsKYD52zJMyq4mi7UY-596nzPBKoOYZBwiBHHk38j2pWwJ1EEyWJNfcncPFdbN7wWnNRwe6fjV8hL86tQ4n8eBnppbidTWJuDScNSsZ1umvQBHz8pQfxDEHiASBlBtpZMxzec06UYV1F--VWDpey0jM1h-DHvd_5SGbJH8JNoZGnD5RW27zTWphcNmHg2JAnobhz5yiPAG54dl9j" onError={hideBroken} />
                  <div className="absolute inset-0 bg-gradient-to-t from-inverse-surface/80 via-transparent to-transparent flex flex-col justify-end p-2">
                    <span className="inline-flex items-center gap-1 text-sm text-inverse-on-surface font-semibold">
                      <span className="material-symbols-outlined text-sm" aria-hidden="true">restaurant</span>
                      {" "}{x("Saved")}
                    </span>
                  </div>
                </div>
                <span className="text-sm font-outfit text-muted text-center truncate">
                  {x("Meal cooked")}
                </span>
              </div>
            </div>
            <PhotoButton className="w-full min-h-[48px] rounded-lg bg-surface-container text-primary font-outfit text-base active:bg-surface-container-high transition-all flex items-center justify-center gap-2"><span className="material-symbols-outlined text-[20px]" aria-hidden="true">add_a_photo</span><span>{x("Take Geo Tagged Photo")}</span></PhotoButton>
            <div className="flex flex-col gap-1 pt-1">
              <span className="text-sm font-outfit text-muted uppercase tracking-wider" style={{ color: "rgb(14, 154, 167)" }}>
                {x("Voice note & remarks")}
              </span>
              <div className="flex items-center gap-2 p-2.5 rounded-lg bg-surface-container-low">
                <button type="button" className="w-10 h-10 rounded-full bg-primary text-on-primary flex items-center justify-center flex-shrink-0 active:scale-95 transition-transform" aria-label={x("Play audio remarks")} onClick={play}>
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">play_arrow</span>
                </button>
                <div className="flex flex-col min-w-0 flex-1">
                  <div className="flex items-center justify-between">
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Voice note")}
                    </span>
                    <span className="text-sm font-outfit text-muted font-mono">
                      0:42s
                    </span>
                  </div>
                  <div className="flex items-center gap-1 h-3 mt-1">
                    <span className="w-1 h-2 rounded bg-primary" />
                    <span className="w-1 h-3 rounded bg-primary" />
                    <span className="w-1 h-1 rounded bg-primary" />
                    <span className="w-1 h-2.5 rounded bg-primary" />
                    <span className="w-1 h-3 rounded bg-primary" />
                    <span className="w-1 h-2 rounded bg-outline-variant" />
                    <span className="w-1 h-1.5 rounded bg-outline-variant" />
                    <span className="w-1 h-2.5 rounded bg-outline-variant" />
                    <span className="w-1 h-1 rounded bg-outline-variant" />
                    <span className="w-1 h-2 rounded bg-outline-variant" />
                  </div>
                </div>
              </div>
              <textarea className="w-full text-base font-outfit p-3 rounded-lg bg-surface-container-low text-ink placeholder:text-muted/60 focus:outline-none focus:bg-surface-container transition-colors resize-none" placeholder={x("Add any notes or observations here...")} rows={2} aria-label={x("Voice note & remarks")} value={remarks} onChange={(event) => {
                setRemarks(event.target.value);
                setSaved(false);
              }} />
            </div>
            <button type="button" className="w-full min-h-[48px] bg-primary active:bg-primary-container text-on-primary font-outfit text-base rounded-lg shadow-sm flex items-center justify-center gap-2 active:scale-[0.98] transition-all mt-1" disabled={saved} onClick={saveVisit}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">check_circle</span>
              <span>
                {saved ? t("cdpo.saved") : x("Save visit report")}
              </span>
            </button>
          </section>
        </div>
      </main>
      <BottomNav />
    </div>
  );
}

export function LegacyWatchPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast, navigate } = useStitch();
  const [noticed, setNoticed] = useState(false);
  const [approved, setApproved] = useState(false);
  const [tab, setTab] = useState(0);
  const [filter, setFilter] = useState(0);
  return (
    <div className="font-outfit mx-auto w-full max-w-[480px] flex min-h-screen flex-col bg-[#F6F7F9] text-[#1E293B]">
      <div className="bg-brand">
        <Header title={x("Monitoring & escalations")} backTo="/home" action={<LanguageSelect />} />
        <div className="bg-brand px-4 py-1.5 flex items-center justify-between text-sm text-teal-100 border-t border-teal-600/40">
          <div className="flex items-center gap-1.5 font-medium">
            <span className="w-2 h-2 rounded-full bg-[#22C55E]" />
            <span>
              {x("Live SLA Watch • Auto-Escalation Active")}
            </span>
          </div>
          <span className="text-teal-200">
            {x("6 Pending")}
          </span>
        </div>
      </div>
      <main className="px-4 pt-3 space-y-4 flex-1 pb-4">
        <div className="bg-gray-200/80 p-1 rounded-xl flex items-center">
          <button type="button" className={tab === 0 ? "flex-1 bg-white text-[#0E9AA7] font-bold text-sm py-2 rounded-lg shadow-sm touch-btn" : "flex-1 text-muted font-semibold text-sm py-2 rounded-lg touch-btn hover:text-ink"} aria-pressed={tab === 0} onClick={() => setTab(0)}>
            {x("Escalation Inbox (6)")}
          </button>
          <button type="button" className={tab === 1 ? "flex-1 bg-white text-[#0E9AA7] font-bold text-sm py-2 rounded-lg shadow-sm touch-btn" : "flex-1 text-muted font-semibold text-sm py-2 rounded-lg touch-btn hover:text-ink"} aria-pressed={tab === 1} onClick={() => setTab(1)}>
            {x("Weekly Audit Summary")}
          </button>
        </div>
        {tab === 0 && (
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 hide-scrollbar">
          <button type="button" className={filter === 0 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-ink text-sm font-medium whitespace-nowrap"} aria-pressed={filter === 0} onClick={() => setFilter(0)}>
            {x("All (6)")}
          </button>
          <button type="button" className={filter === 1 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-rose-50 border border-rose-200 text-rose-700 text-sm font-bold whitespace-nowrap"} aria-pressed={filter === 1} onClick={() => setFilter(1)}>
            {x("SLA At-Risk (2)")}
          </button>
          <button type="button" className={filter === 2 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-red-50 border border-red-300 text-red-800 text-sm font-bold whitespace-nowrap"} aria-pressed={filter === 2} onClick={() => setFilter(2)}>
            {x("Breached (1)")}
          </button>
          <button type="button" className={filter === 3 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-ink text-sm font-medium whitespace-nowrap"} aria-pressed={filter === 3} onClick={() => setFilter(3)}>
            {x("SAM / Growth (2)")}
          </button>
          <button type="button" className={filter === 4 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-ink text-sm font-medium whitespace-nowrap"} aria-pressed={filter === 4} onClick={() => setFilter(4)}>
            {x("SNP / e-KYC (1)")}
          </button>
        </div>
        )}
        {tab === 0 && (
        <div className="space-y-3">
          {[0, 1, 3].includes(filter) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-ink font-mono">
                    {x("Case #PS-4092")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 text-sm font-bold">
                    {x("SAM Critical")}
                  </span>
                </div>
                <div className="text-sm text-muted mt-0.5">
                  {x("Sector 4 • AWC Gadchiroli-01")}
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 font-bold text-sm flex items-center gap-1 shrink-0">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
                {" "}{x("2h 10m left")}
              </span>
            </div>
            <div className="text-sm text-ink bg-slate-50 p-2.5 rounded-lg border border-slate-100">
              <div className="font-medium">
                {x("Child: Beneficiary #BF-8812 (Age: 2Y 4M)")}
              </div>
              <div className="text-sm text-muted mt-0.5">
                {x("Weight: 8.1 kg (-3 SD). NRC admission slip generated by AWW Sunita. MO confirmation pending.")}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0B7F8A] text-white text-sm font-bold rounded-lg px-3" onClick={() => navigate("/inbox")}>
                {x("Route to NRC / MO")}
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-ink text-sm font-semibold rounded-lg px-3" onClick={() => callPhone(SUPERVISOR_PHONE)}>
                {x("Call Supervisor")}
              </button>
            </div>
          </div>
          )}
          {[0, 2].includes(filter) && (
          <div className="bg-white rounded-xl border-2 border-red-200 p-3.5 space-y-3 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-ink font-mono">
                    {x("Case #PS-4088")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-red-100 text-red-700 text-sm font-bold">
                    {x("AWC Closed")}
                  </span>
                </div>
                <div className="text-sm text-muted mt-0.5">
                  {x("Sector 2 • AWC Dhanora Road-04")}
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-red-100 text-red-800 font-bold text-sm shrink-0">
                {x("BREACHED (3d)")}
              </span>
            </div>
            <div className="text-sm text-ink bg-red-50/50 p-2.5 rounded-lg border border-red-100">
              <div className="font-medium">
                {x("Continuous Closure Alert: 3 Consecutive Days")}
              </div>
              <div className="text-sm text-muted mt-0.5">
                {x("No Hot Cooked Meal logged for 28 preschool children. Vacant center mapping issue.")}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0B7F8A] text-white text-sm font-bold rounded-lg px-3" onClick={() => navigate("/staff")}>
                {x("Assign Relief Worker")}
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-ink text-sm font-semibold rounded-lg px-3 disabled:opacity-60" disabled={noticed} onClick={() => {
                setNoticed(true);
                toast(t("cdpo.notice_sent"));
              }}>
                {noticed ? t("cdpo.notice_done") : x("Issue Notice")}
              </button>
            </div>
          </div>
          )}
          {[0, 1, 4].includes(filter) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-ink font-mono">
                    {x("Case #PS-4075")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-sm font-bold">
                    {x("THR Biometric")}
                  </span>
                </div>
                <div className="text-sm text-muted mt-0.5">
                  {x("Sector 1 • AWC Porla-02")}
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-slate-100 text-ink font-bold text-sm shrink-0">
                {x("18h left")}
              </span>
            </div>
            <div className="text-sm text-ink bg-slate-50 p-2.5 rounded-lg border border-slate-100">
              <div className="font-medium">
                {x("Ration Take-Home: 14 Packets Pending OTP / FRS")}
              </div>
              <div className="text-sm text-muted mt-0.5">
                {x("Offline ration distribution slip uploaded. Manual supervisor override requested.")}
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0B7F8A] text-white text-sm font-bold rounded-lg px-3 disabled:opacity-60" disabled={approved} onClick={() => {
                setApproved(true);
                toast(t("cdpo.override_done"));
              }}>
                {approved ? t("cdpo.approved") : x("Approve Override")}
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-ink text-sm font-semibold rounded-lg px-3" onClick={() => navigate("/ration-report")}>
                {x("Inspect Register")}
              </button>
            </div>
          </div>
          )}
        </div>
        )}
        <div className="bg-white rounded-xl border border-gray-200 p-4 space-y-3 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
          <div className="flex items-center justify-between">
            <div className="sec-heading">
              <span className="sec-bar" />
              {x("WEEKLY AUDIT SUMMARY")}
            </div>
            <span className="text-sm font-semibold text-muted">
              {x("Week 47 • Block Avg")}
            </span>
          </div>
          <div className="space-y-2.5">
            <div className="flex items-center justify-between text-sm py-1.5 border-b border-gray-100">
              <span className="text-ink font-medium">
                {x("AWC Opening & HCM (3-6Y)")}
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-sm">
                {x("95.6% On Track")}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm py-1.5 border-b border-gray-100">
              <span className="text-ink font-medium">
                {x("THR & FRS Aadhaar Verification")}
              </span>
              <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 font-bold text-sm">
                {x("82.4% Verified")}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm py-1.5 border-b border-gray-100">
              <span className="text-ink font-medium">
                {x("SAM/MAM & Stunting Weight Measure")}
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-sm">
                {x("98.3% Completed")}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm py-1.5">
              <span className="text-ink font-medium">
                {x("Home Visits (ANC / PNC / Low Birth)")}
              </span>
              <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-bold text-sm">
                {x("82.1% SLA Watch")}
              </span>
            </div>
          </div>
        </div>
      </main>
      <BottomNav />
    </div>
  );
}

export function LegacyIncentivesPage() {
  const x = useWords();
  const { t } = useTranslation("common");
  const { toast } = useStitch();
  const [approved, setApproved] = useState(false);
  const [picked, setPicked] = useState([true, true, false]);
  const [modes, setModes] = useState([true, true, false]);
  const [paused, setPaused] = useState(false);
  return (
    <div className="font-outfit mx-auto w-full max-w-[480px] bg-surface text-ink antialiased flex flex-col min-h-screen">
      <Header title={x("Incentives, CAP & Safety")} backTo="/home" action={<LanguageSelect />} />
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex flex-col w-full pb-6 space-y-4">
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm border border-[#E5E7EB]">
            <div className="flex items-center gap-1 mb-3">
              <span className="w-1.5 h-4 bg-primary rounded-full" />
              <h2 className="text-base font-outfit text-ink uppercase tracking-wider">
                {x("AWW PERFORMANCE INCENTIVES (PLI) • AUG CYCLE")}
              </h2>
            </div>
            <div className="bg-secondary-container/20 rounded-lg p-3 mb-4 flex items-start gap-2">
              <span className="material-symbols-outlined text-primary text-[20px] flex-shrink-0 mt-0.5" aria-hidden="true">policy</span>
              <p className="text-sm font-outfit text-muted leading-relaxed">
                {x("≥80% Growth Measured & ≥60% Home Visits completed for full ₹500/month incentive.")}
              </p>
            </div>
            <div className="space-y-3">
              <div className="p-3 rounded-lg bg-surface-container-low transition-all">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1 mb-1">
                      <span className="text-base font-outfit text-ink truncate">
                        {x("Sunita M. Meshram")}
                      </span>
                      <span className="text-sm font-outfit text-muted shrink-0">
                        {x("(Gadchiroli-01)")}
                      </span>
                    </div>
                    <p className="text-sm font-outfit text-muted">
                      {x("Growth")}{" "}
                      <span className="font-semibold text-ink">
                        98%
                      </span>
                      {" "}{x("• Visits")}{" "}
                      <span className="font-semibold text-ink">
                        88%
                      </span>
                      {" "}{"(42/48)"}
                    </p>
                    <div className="mt-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-sm font-outfit bg-secondary-fixed text-on-secondary-fixed">
                        {x("Eligible (₹500)")}
                      </span>
                    </div>
                  </div>
                  <label className="min-w-[48px] min-h-[48px] flex items-center justify-center cursor-pointer -mr-2">
                    <input className="sr-only peer" type="checkbox" aria-label={x("Sunita M. Meshram")} checked={picked[0]} onChange={(event) => setPicked(picked.map((value, index) => (index === 0 ? event.target.checked : value)))} />
                    <div className="w-6 h-6 rounded bg-surface-container peer-checked:bg-primary flex items-center justify-center shadow-sm">
                      {picked[0] && (
                      <span className="material-symbols-outlined text-[18px] text-on-primary" aria-hidden="true">check</span>
                      )}
                    </div>
                  </label>
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-container-low transition-all">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1 mb-1">
                      <span className="text-base font-outfit text-ink truncate">
                        {x("Savita K. Atram")}
                      </span>
                      <span className="text-sm font-outfit text-muted shrink-0">
                        {x("(Navegaon-03)")}
                      </span>
                    </div>
                    <p className="text-sm font-outfit text-muted">
                      {x("Growth")}{" "}
                      <span className="font-semibold text-ink">
                        84%
                      </span>
                      {" "}{x("• Visits")}{" "}
                      <span className="font-semibold text-ink">
                        72%
                      </span>
                      {" "}{"(36/50)"}
                    </p>
                    <div className="mt-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-sm font-outfit bg-secondary-fixed text-on-secondary-fixed">
                        {x("Eligible (₹500)")}
                      </span>
                    </div>
                  </div>
                  <label className="min-w-[48px] min-h-[48px] flex items-center justify-center cursor-pointer -mr-2">
                    <input className="sr-only peer" type="checkbox" aria-label={x("Savita K. Atram")} checked={picked[1]} onChange={(event) => setPicked(picked.map((value, index) => (index === 1 ? event.target.checked : value)))} />
                    <div className="w-6 h-6 rounded bg-surface-container peer-checked:bg-primary flex items-center justify-center shadow-sm">
                      {picked[1] && (
                      <span className="material-symbols-outlined text-[18px] text-on-primary" aria-hidden="true">check</span>
                      )}
                    </div>
                  </label>
                </div>
              </div>
              <div className="p-3 rounded-lg bg-surface-container-low transition-all opacity-85">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1 mb-1">
                      <span className="text-base font-outfit text-ink truncate">
                        {x("Meena G. Kumre")}
                      </span>
                      <span className="text-sm font-outfit text-muted shrink-0">
                        {x("(Dhanora-02)")}
                      </span>
                    </div>
                    <p className="text-sm font-outfit text-muted">
                      {x("Growth")}{" "}
                      <span className="font-semibold text-error">
                        71%
                      </span>
                      {" "}{x("(Below 80%) • Visits 64%")}
                    </p>
                    <div className="mt-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-sm font-outfit bg-error-container text-on-error-container">
                        {x("Below Target (Pending)")}
                      </span>
                    </div>
                  </div>
                  <label className="min-w-[48px] min-h-[48px] flex items-center justify-center cursor-pointer -mr-2">
                    <input className="sr-only peer" type="checkbox" aria-label={x("Meena G. Kumre")} checked={picked[2]} onChange={(event) => setPicked(picked.map((value, index) => (index === 2 ? event.target.checked : value)))} />
                    <div className="w-6 h-6 rounded bg-surface-container flex items-center justify-center peer-checked:bg-primary shadow-sm">
                      {picked[2] && (
                      <span className="material-symbols-outlined text-[18px] text-on-primary" aria-hidden="true">check</span>
                      )}
                    </div>
                  </label>
                </div>
              </div>
            </div>
            <div className="mt-4 pt-2">
              <button type="button" className="w-full min-h-[48px] bg-primary active:bg-primary-container text-on-primary rounded-lg text-base font-outfit flex items-center justify-center gap-2 shadow-md transition-all active:scale-[0.98]" disabled={approved || !picked.some(Boolean)} onClick={() => {
                setApproved(true);
                toast(t("cdpo.incentives_done", { count: picked.filter(Boolean).length }));
              }}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified</span>
                <span>{approved ? t("cdpo.approved") : `${x("Approve Selected Incentives")} (${picked.filter(Boolean).length}/3)`}</span>
              </button>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm border border-[#E5E7EB]">
            <div className="flex items-center gap-1 mb-3">
              <span className="w-1.5 h-4 bg-[#006195] rounded-full" />
              <h2 className="text-base font-outfit text-ink uppercase tracking-wider">
                {x("CAP & INTER-DEPARTMENTAL CONVERGENCE")}
              </h2>
            </div>
            <div className="space-y-2">
              <div className="p-3 rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="text-base font-outfit text-ink">
                    {x("RCH / U-WIN Portal")}
                  </div>
                  <div className="text-sm font-outfit text-muted truncate">
                    {x("Health Linkage • 91.4% ANC/PNC Synced")}
                  </div>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-sm font-outfit bg-secondary-fixed text-on-secondary-fixed shrink-0">
                  {x("Active Synced")}
                </span>
              </div>
              <div className="p-3 rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="text-base font-outfit text-ink">
                    {x("AYUSH CAP Targets")}
                  </div>
                  <div className="text-sm font-outfit text-muted truncate">
                    {x("Poshan Vatika Kitchen Gardens")}
                  </div>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-sm font-outfit bg-secondary-fixed text-on-secondary-fixed shrink-0">
                  {x("104 AWCs")}
                </span>
              </div>
              <div className="p-3 rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="text-base font-outfit text-ink">
                    {x("Gram Panchayat VHSND")}
                  </div>
                  <div className="text-sm font-outfit text-muted truncate">
                    {x("94 sessions completed this month")}
                  </div>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-sm font-outfit bg-secondary-fixed text-on-secondary-fixed shrink-0">
                  98.2%
                </span>
              </div>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm border border-[#E5E7EB]">
            <div className="flex items-center gap-1 mb-3">
              <span className="w-1.5 h-4 bg-error rounded-full" />
              <h2 className="text-base font-outfit text-ink uppercase tracking-wider">
                {x("PILOT SAFETY & FALLBACK CONTROLS")}
              </h2>
            </div>
            <div className="space-y-1">
              <div className="min-h-[56px] py-1 flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0 pr-1">
                  <div className="text-base font-outfit text-ink">
                    {x("Express Lane Shadow Mode")}
                  </div>
                  <div className="text-sm font-outfit text-muted line-clamp-2">
                    {x("Urgent NRC cases immediate triage without waiting for batch sync")}
                  </div>
                </div>
                <button type="button" className={"w-12 h-7 rounded-full relative p-0.5 shrink-0 transition-colors " + (modes[0] ? "bg-primary" : "bg-surface-variant")} aria-label={x("Toggle Express Lane")} role="switch" aria-checked={modes[0]} onClick={() => setModes(modes.map((value, index) => (index === 0 ? !value : value)))}>
                  <span className={"block w-6 h-6 rounded-full bg-surface-container-lowest shadow-sm transition-transform " + (modes[0] ? "translate-x-5" : "translate-x-0")} />
                </button>
              </div>
              <div className="h-px bg-surface-container-high w-full" />
              <div className="min-h-[56px] py-1 flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0 pr-1">
                  <div className="text-base font-outfit text-ink">
                    {x("Batch-Triage Mode")}
                  </div>
                  <div className="text-sm font-outfit text-muted line-clamp-2">
                    {x("Groups low-priority e-KYC anomalies into single daily review")}
                  </div>
                </div>
                <button type="button" className={"w-12 h-7 rounded-full relative p-0.5 shrink-0 transition-colors " + (modes[1] ? "bg-primary" : "bg-surface-variant")} aria-label={x("Toggle Batch Triage")} role="switch" aria-checked={modes[1]} onClick={() => setModes(modes.map((value, index) => (index === 1 ? !value : value)))}>
                  <span className={"block w-6 h-6 rounded-full bg-surface-container-lowest shadow-sm transition-transform " + (modes[1] ? "translate-x-5" : "translate-x-0")} />
                </button>
              </div>
              <div className="h-px bg-surface-container-high w-full" />
              <div className="min-h-[56px] py-1 flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0 pr-1">
                  <div className="text-base font-outfit text-ink">
                    {x("Strict Ingestion Check")}
                  </div>
                  <div className="text-sm font-outfit text-muted line-clamp-2">
                    {x("Blocks upload batch if >5% Aadhaar/FRS mismatch occurs")}
                  </div>
                </div>
                <button type="button" className={"w-12 h-7 rounded-full relative p-0.5 shrink-0 transition-colors " + (modes[2] ? "bg-primary" : "bg-surface-variant")} aria-label={x("Toggle Strict Check")} role="switch" aria-checked={modes[2]} onClick={() => setModes(modes.map((value, index) => (index === 2 ? !value : value)))}>
                  <span className={"block w-6 h-6 rounded-full bg-surface-container-lowest shadow-sm transition-transform " + (modes[2] ? "translate-x-5" : "translate-x-0")} />
                </button>
              </div>
            </div>
            <div className="mt-4 pt-1">
              <button type="button" className={"w-full min-h-[48px] rounded-lg text-base font-outfit flex items-center justify-center gap-2 transition-all active:scale-[0.98] " + (paused ? "bg-error text-on-error" : "bg-error-container text-on-error-container")} aria-pressed={paused} onClick={() => setPaused(!paused)}><span className="material-symbols-outlined text-[20px]" aria-hidden="true">{paused ? "play_circle" : "pause_circle"}</span><span>{paused ? x("Resume Pilot Auto-Routing") : x("Pause Pilot Auto-Routing")}</span></button>
            </div>
          </section>
        </div>
      </main>
      <BottomNav />
    </div>
  );
}

export function LegacyVisitLogsPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast } = useStitch();
  const [sent, setSent] = useState(false);
  const [notes, setNotes] = useState(false);
  return (
    <div className="font-outfit mx-auto w-full max-w-[480px] bg-surface text-ink antialiased flex flex-col min-h-screen">
      <Header title={x("Sync & visit logs")} backTo="/home" action={<LanguageSelect />} />
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex flex-col w-full space-y-4">
          <div className="flex flex-col rounded-xl shadow-sm p-4 bg-surface-container-lowest border border-outline-variant/30 text-ink">
            <div className="flex items-start justify-between gap-1">
              <div className="flex items-center gap-1">
                <div className="w-10 h-10 rounded-xl bg-secondary-container/40 flex items-center justify-center text-primary">
                  <span className="material-symbols-outlined text-2xl" aria-hidden="true">save</span>
                </div>
                <div className="flex flex-col">
                  <h2 className="text-lg font-outfit text-primary font-bold leading-snug" style={{ color: "#0E9AA7" }}>
                    {x("Saved on this phone")}
                  </h2>
                  <p className="text-sm font-outfit text-muted">
                    {x("All data stays safe until you send")}
                  </p>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-secondary-container/50 text-on-secondary-container border border-outline-variant/40 text-sm font-outfit font-semibold">
                {x("Offline Mode")}
              </span>
            </div>
            <div className="mt-3 flex items-center justify-between bg-surface-container-low rounded-lg px-3 py-3 border border-outline-variant/20">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-500 animate-pulse" />
                <span className="text-sm font-outfit text-ink font-semibold">
                  {x("4 reports waiting to send")}
                </span>
              </div>
              <span className="material-symbols-outlined text-muted text-[20px]" aria-hidden="true">pending_actions</span>
            </div>
            <div className="mt-3 space-y-1">
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex items-center gap-1 min-w-0 pr-2">
                  <span className="material-symbols-outlined text-primary text-[20px] shrink-0" aria-hidden="true">assignment</span>
                  <span className="text-base font-outfit text-ink truncate font-medium">
                    {x("Center Navegaon-02 Inspection")}
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-surface-container-high text-muted text-sm font-outfit font-medium">
                  {x("Waiting")}
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex items-center gap-1 min-w-0 pr-2">
                  <span className="material-symbols-outlined text-primary text-[20px] shrink-0" aria-hidden="true">monitor_weight</span>
                  <span className="text-base font-outfit text-ink truncate font-medium">
                    {x("Gadchiroli-01 Weighing Log")}
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-surface-container-high text-muted text-sm font-outfit font-medium">
                  {x("Waiting")}
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex items-center gap-1 min-w-0 pr-2">
                  <span className="material-symbols-outlined text-primary text-[20px] shrink-0" aria-hidden="true">child_care</span>
                  <span className="text-base font-outfit text-ink truncate font-medium">
                    {x("Child Health Check #4092")}
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-sm font-outfit font-bold">
                  {x("Ready")}
                </span>
              </div>
            </div>
            <button type="button" className="mt-3 w-full min-h-[48px] px-3 rounded-lg active:scale-[0.98] font-outfit text-base flex items-center justify-center gap-1 shadow-sm transition-all text-white font-bold disabled:opacity-60" style={{ backgroundColor: "#0E9AA7" }} disabled={sent} onClick={() => {
              setSent(true);
              toast(t("cdpo.reports_sent"));
            }}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">cloud_upload</span>
              <span>
                {sent ? t("cdpo.reports_done") : x("Send saved reports now")}
              </span>
            </button>
          </div>
          <div className="flex flex-col bg-surface-container-lowest rounded-xl shadow-sm p-4 border border-[#E5E7EB]">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <p className="text-sm font-outfit tracking-wider text-primary uppercase" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Monthly center visits")}
                </p>
                <h2 className="text-lg font-outfit text-ink mt-0.5" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Gadchiroli Sector 4")}
                </h2>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-sm font-outfit font-semibold">
                {x("Target: 20 Centers")}
              </span>
            </div>
            <div className="mt-3 p-2 rounded-lg bg-surface-container-low flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <span className="text-base font-outfit text-ink font-semibold">
                  {x("16 of 20 centers visited")}
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-sm font-outfit">
                  {x("On track")}
                </span>
              </div>
              <div className="w-full h-2.5 bg-surface-container-high rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: "80%", backgroundColor: "#0B7F8A" }} />
              </div>
              <p className="text-sm font-outfit text-muted flex items-center gap-1">
                <span className="material-symbols-outlined text-[16px] text-primary" aria-hidden="true">event</span>
                {x("9 days left in this month")}
              </p>
            </div>
            <div className="mt-3 flex flex-col space-y-1">
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex flex-col min-w-0 pr-2">
                  <span className="text-base font-outfit text-ink truncate">
                    {x("Anita G.")}
                  </span>
                  <span className="text-sm font-outfit text-muted">
                    {x("16 visits done (80%)")}
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-sm font-outfit">
                  {x("On track")}
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex flex-col min-w-0 pr-2">
                  <span className="text-base font-outfit text-ink truncate">
                    {x("Rekha M.")}
                  </span>
                  <span className="text-sm font-outfit text-muted">
                    {x("11 visits done (55%)")}
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-sm font-outfit">
                  {x("Needs 9 more")}
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex flex-col min-w-0 pr-2">
                  <span className="text-base font-outfit text-ink truncate">
                    {x("Sarita U.")}
                  </span>
                  <span className="text-sm font-outfit text-muted">
                    {x("18 visits done (90%)")}
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-sm font-outfit">
                  {x("On track")}
                </span>
              </div>
            </div>
            <button type="button" className="w-full text-left mt-3 flex items-center justify-between p-2 rounded-lg bg-surface-container text-primary hover:bg-surface-container-high transition-colors min-h-[48px]" aria-expanded={notes} onClick={() => setNotes(!notes)}>
              <div className="flex items-center gap-1">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">checklist</span>
                <span className="text-base font-outfit text-primary">
                  {x("View detailed visit notes")}
                </span>
              </div>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">chevron_right</span>
            </button>
            {notes && (
              <p className="mt-2 whitespace-pre-line rounded-lg bg-surface-container-low p-3 text-base text-ink">{t("cdpo.visit_notes")}</p>
            )}
          </div>
          <div className="flex flex-col bg-surface-container-lowest rounded-xl shadow-sm p-4 mb-2 border border-[#E5E7EB]">
            <div className="flex items-center justify-between mb-2">
              <div className="flex flex-col">
                <p className="text-sm font-outfit tracking-wider text-error uppercase" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Action Needed")}
                </p>
                <h2 className="text-lg font-outfit text-ink" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Quality & Notice Alerts")}
                </h2>
              </div>
              <span className="w-8 h-8 rounded-full bg-error-container text-on-error-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">notifications_active</span>
              </span>
            </div>
            <div className="flex flex-col space-y-2">
              <div className="flex flex-col p-2 rounded-lg bg-red-100/50 space-y-1">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="material-symbols-outlined text-error text-[18px] shrink-0" aria-hidden="true">scale</span>
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Weighing scale issue at AWC-101")}
                    </span>
                  </div>
                  <span className="shrink-0 px-2 py-0.5 rounded-full bg-red-100 text-red-800 text-sm font-outfit">
                    {x("Needs Repair")}
                  </span>
                </div>
                <p className="text-sm font-outfit text-muted pl-6">
                  {x("Readings vary unexpectedly. Please test calibration or request replacement.")}
                </p>
              </div>
              <div className="flex flex-col p-2 rounded-lg bg-amber-500/10 space-y-1">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="material-symbols-outlined text-amber-700 text-[18px] shrink-0" aria-hidden="true">receipt_long</span>
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Verify food delivery receipt")}
                    </span>
                  </div>
                  <span className="shrink-0 px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-sm font-outfit">
                    {x("Verify slip")}
                  </span>
                </div>
                <p className="text-sm font-outfit text-muted pl-6">
                  {x("14 Take-Home Ration packets need quick receipt sign-off.")}
                </p>
              </div>
              <div className="flex flex-col p-2 rounded-lg bg-red-100/50 space-y-1">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="material-symbols-outlined text-error text-[18px] shrink-0" aria-hidden="true">medical_services</span>
                    <span className="text-base font-outfit text-ink truncate">
                      {x("Doctor check needed for Case #4092")}
                    </span>
                  </div>
                  <span className="shrink-0 px-2 py-0.5 rounded-full bg-red-100 text-red-800 text-sm font-outfit">
                    {x("Urgent")}
                  </span>
                </div>
                <p className="text-sm font-outfit text-muted pl-6">
                  {x("Severe nutrition re-measurement pending supervisor countersign.")}
                </p>
              </div>
            </div>
            <div className="mt-3 pt-1 flex items-center justify-between text-sm font-outfit text-muted">
              <span className="flex items-center gap-1">
                <span className="material-symbols-outlined text-[16px] text-tertiary" aria-hidden="true">verified_user</span>
                {x("Child identities kept protected")}
              </span>
              <span className="font-outfit text-tertiary">
                {x("PoshanSetu Verified")}
              </span>
            </div>
          </div>
        </div>
      </main>
      <BottomNav />
    </div>
  );
}

export function OversightPage() {
  const { t } = useTranslation("common");
  const x = useWords();
  const { toast, navigate } = useStitch();
  const download = () => {
    const rows = [
      ["Month", new Date().toLocaleDateString("en-IN", { month: "long", year: "numeric" })],
      ["Centres", "25"],
      ["Supervision visits done", "18"],
      ["Children weighed", "92%"],
      ["Ration given on time", "88%"],
      ["Overall", "Good"],
    ];
    const blob = new Blob([rows.map((row) => row.join(",")).join("\n")], { type: "text/csv" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "monthly-summary.csv";
    link.click();
    URL.revokeObjectURL(link.href);
    toast(t("cdpo.downloaded"));
  };
  return (
    <div className="font-outfit mx-auto w-full max-w-[480px] bg-surface text-ink antialiased flex flex-col min-h-screen">
      <Header title={x("Oversight summary")} backTo="/home" action={<LanguageSelect />} />
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex flex-col w-full mx-auto gap-4 pb-6">
          <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 bg-teal-50 text-teal-800">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified_user</span>
              </div>
              <div className="flex flex-col min-w-0">
                <span className="text-sm font-bold text-ink">
                  {x("Private & Protected")}
                </span>
                <span className="text-sm text-muted truncate font-normal">
                  {x("Names kept safe • ICDS Maharashtra")}
                </span>
              </div>
            </div>
            <span className="bg-emerald-50 text-emerald-800 border border-emerald-100 px-2.5 py-1 rounded-full text-sm font-bold whitespace-nowrap flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-700" />
              {x("Active")}
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-sm text-muted font-medium">
                  {x("Urgent cases")}
                </span>
                <span className="p-1 rounded-lg bg-red-50 text-red-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">warning</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-bold text-ink">
                  6
                </span>
                <span className="bg-red-100 text-red-800 px-2 py-0.5 rounded-full text-sm font-bold">
                  {x("Needs action")}
                </span>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-sm text-muted font-medium">
                  {x("Overdue cases")}
                </span>
                <span className="p-1 rounded-lg bg-amber-50 text-amber-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">schedule</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-bold text-amber-700">
                  1
                </span>
                <span className="bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full text-sm font-bold">
                  {x("Over 48h")}
                </span>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-sm text-muted font-medium">
                  {x("Children needing care")}
                </span>
                <span className="p-1 rounded-lg bg-orange-50 text-orange-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">favorite</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-bold text-ink">
                  118
                </span>
                <span className="bg-red-50 text-red-700 px-2 py-0.5 rounded-full text-sm font-bold">
                  {x("24 severe")}
                </span>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-sm text-muted font-medium">
                  {x("Centers visited")}
                </span>
                <span className="p-1 rounded-lg bg-emerald-50 text-emerald-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">check_circle</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-2xl font-bold text-emerald-700">
                  92%
                </span>
                <span className="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full text-sm font-bold">
                  {x("On track")}
                </span>
              </div>
            </div>
          </div>
          <section className="flex flex-col gap-3 mt-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-4 rounded-full" style={{ backgroundColor: "#0E9AA7" }} />
                <h2 className="text-base font-bold text-ink uppercase tracking-wide" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Urgent cases to review")}
                </h2>
              </div>
              <span className="text-sm bg-red-100 text-red-800 px-2.5 py-0.5 rounded-full font-bold">
                {x("2 pending")}
              </span>
            </div>
            <div className="bg-white rounded-xl p-4 border border-[#E5E7EB] shadow-sm flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex flex-col">
                  <div className="flex items-center gap-2">
                    <span className="text-base font-bold text-ink" style={{ color: "rgb(14, 154, 167)" }}>
                      {x("Case #PS-4092")}
                    </span>
                    <span className="bg-teal-50 text-teal-800 text-sm px-2 py-0.5 rounded font-bold">
                      {x("Block A")}
                    </span>
                  </div>
                  <span className="text-sm text-muted mt-0.5">
                    {x("Center 01 • Age 2y 4m • Worker: M. Patil")}
                  </span>
                </div>
                <span className="bg-amber-100 text-amber-800 px-2.5 py-1 rounded-full text-sm font-bold flex items-center gap-1 flex-shrink-0">
                  <span className="material-symbols-outlined text-sm" aria-hidden="true">alarm</span>
                  {" "}{x("2h left")}
                </span>
              </div>
              <div className="bg-red-50 border border-red-100 rounded-lg p-3 flex items-start gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-red-600 flex-shrink-0 mt-0.5" aria-hidden="true">priority_high</span>
                <div className="flex flex-col">
                  <span className="text-sm font-bold text-red-700">
                    {x("Severe weight loss detected")}
                  </span>
                  <span className="text-sm text-red-800 leading-tight mt-0.5">
                    {x("Immediate medical care and specialized feeding recommended today.")}
                  </span>
                </div>
              </div>
              <button type="button" className="w-full min-h-[48px] rounded-lg text-white font-bold text-base flex items-center justify-center gap-2 active:scale-95 transition-all shadow-sm" style={{ backgroundColor: "rgb(14, 154, 167)" }} onClick={() => navigate("/inbox")}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">local_hospital</span>
                <span>
                  {x("Send to hospital")}
                </span>
              </button>
            </div>
            <div className="bg-white rounded-xl p-4 border border-[#E5E7EB] shadow-sm flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex flex-col">
                  <div className="flex items-center gap-2">
                    <span className="text-base font-bold text-ink" style={{ color: "rgb(14, 154, 167)" }}>
                      {x("Case #PS-4088")}
                    </span>
                    <span className="bg-teal-50 text-teal-800 text-sm px-2 py-0.5 rounded font-bold">
                      {x("Block B")}
                    </span>
                  </div>
                  <span className="text-sm text-muted mt-0.5">
                    {x("Dhanora Center • Closed for 3 days")}
                  </span>
                </div>
                <span className="bg-red-100 text-red-700 px-2.5 py-1 rounded-full text-sm font-bold flex items-center gap-1 flex-shrink-0">
                  <span className="material-symbols-outlined text-sm" aria-hidden="true">error</span>
                  {" "}{x("Overdue")}
                </span>
              </div>
              <div className="bg-amber-50 border border-amber-100 rounded-lg p-3 flex items-start gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-amber-700 flex-shrink-0 mt-0.5" aria-hidden="true">door_front</span>
                <div className="flex flex-col">
                  <span className="text-sm font-bold text-amber-800">
                    {x("Center temporarily closed")}
                  </span>
                  <span className="text-sm text-amber-900 leading-tight mt-0.5">
                    {x("Morning meals & weighing stopped. Relief worker needed immediately.")}
                  </span>
                </div>
              </div>
              <button type="button" className="w-full min-h-[48px] rounded-lg bg-gray-900 text-white font-bold text-base flex items-center justify-center gap-2 active:scale-95 transition-all shadow-sm" onClick={() => navigate("/staff")}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">person_add</span>
                <span>
                  {x("Assign relief worker")}
                </span>
              </button>
            </div>
          </section>
          <section className="flex flex-col gap-3 mt-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-4 bg-gray-600 rounded-full" style={{ backgroundColor: "rgb(14, 154, 167)" }} />
                <h2 className="text-base font-bold text-ink uppercase tracking-wide" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Area centers & stock")}
                </h2>
              </div>
              <span className="text-sm bg-gray-100 text-ink px-2.5 py-0.5 rounded-full font-bold">
                {x("Gadchiroli")}
              </span>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-base font-bold text-ink">
                    {x("Gadchiroli Block")}
                  </span>
                  <span className="text-sm text-muted ml-1.5">
                    {x("113 Centers")}
                  </span>
                </div>
                <span className="bg-emerald-100 text-emerald-800 px-2.5 py-0.5 rounded-full text-sm font-bold">
                  {x("Looks good")}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-muted">
                    {x("Children recovering")}
                  </span>
                  <span className="text-base font-bold text-ink mt-0.5">
                    {x("24 children")}
                  </span>
                </div>
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-muted">
                    {x("Supplies")}
                  </span>
                  <span className="text-base font-bold text-emerald-700 mt-0.5">
                    {x("Stock full")}
                  </span>
                </div>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-base font-bold text-ink">
                    {x("Dhanora Block")}
                  </span>
                  <span className="text-sm text-muted ml-1.5">
                    {x("86 Centers")}
                  </span>
                </div>
                <span className="bg-amber-100 text-amber-800 px-2.5 py-0.5 rounded-full text-sm font-bold">
                  {x("Check stock")}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-sm">
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-muted">
                    {x("Children recovering")}
                  </span>
                  <span className="text-base font-bold text-teal-700 mt-0.5">
                    {x("< 5 (Protected)")}
                  </span>
                </div>
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-muted">
                    {x("Supplies")}
                  </span>
                  <span className="text-base font-bold text-amber-800 mt-0.5">
                    {x("Iron syrup low")}
                  </span>
                </div>
              </div>
            </div>
          </section>
          <section className="flex flex-col gap-3 mt-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-4 bg-teal-600 rounded-full" style={{ backgroundColor: "rgb(14, 154, 167)" }} />
                <h2 className="text-base font-bold text-ink uppercase tracking-wide" style={{ color: "rgb(14, 154, 167)" }}>
                  {x("Supplies summary")}
                </h2>
              </div>
              <span className="text-sm text-muted font-medium">
                {x("This month")}
              </span>
            </div>
            <div className="bg-white rounded-xl p-4 border border-[#E5E7EB] shadow-sm flex flex-col gap-3">
              <div className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-teal-100 flex items-center justify-center text-teal-800 flex-shrink-0">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">lunch_dining</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-sm font-bold text-ink">
                      {x("Food packets (THR)")}
                    </span>
                    <span className="text-sm text-muted">
                      {x("In stock: 1,420 • Needed: 1,500")}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-sm font-bold text-teal-800">
                    {x("22 days left")}
                  </span>
                  <span className="block text-sm font-bold text-emerald-700">
                    {x("Good")}
                  </span>
                </div>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-amber-100 flex items-center justify-center text-amber-800 flex-shrink-0">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">medication</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-sm font-bold text-ink">
                      {x("Iron syrup bottles")}
                    </span>
                    <span className="text-sm text-muted">
                      {x("In stock: 45 • Needed: 120")}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-sm font-bold text-amber-800">
                    {x("4 days left")}
                  </span>
                  <span className="block text-sm font-bold text-amber-700">
                    {x("Reorder")}
                  </span>
                </div>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-blue-100 flex items-center justify-center text-blue-800 flex-shrink-0">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">health_and_safety</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-sm font-bold text-ink">
                      {x("RUTF recovery paste")}
                    </span>
                    <span className="text-sm text-muted">
                      {x("In stock: 380 • Needed: 400")}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-sm font-bold text-blue-800">
                    {x("18 days left")}
                  </span>
                  <span className="block text-sm font-bold text-emerald-700">
                    {x("Good")}
                  </span>
                </div>
              </div>
            </div>
            <button type="button" className="w-full min-h-[48px] rounded-lg border border-[#E5E7EB] bg-white text-ink font-bold text-base flex items-center justify-center gap-2 hover:bg-gray-50 active:scale-95 transition-all shadow-sm" onClick={download}>
              <span className="material-symbols-outlined text-[20px] text-teal-700" aria-hidden="true">download</span>
              <span>
                {x("Download monthly summary report")}
              </span>
            </button>
          </section>
        </div>
      </main>
      <BottomNav />
    </div>
  );
}

export function LegacyStaffPage() {
  const x = useWords();
  const { t } = useTranslation("common");
  const { toast } = useStitch();
  const [awcs, setAwcs] = useState(false);
  const resetPin = () => toast(t("cdpo.pin_sent", { pin: newPin() }));
  const form = useRef<HTMLDivElement>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState(0);
  const [code, setCode] = useState("");
  return (
    <div className="font-outfit mx-auto w-full max-w-[480px] flex min-h-screen flex-col bg-[#F6F7F9] text-[#1E293B]">
      <Header title={x("Credentials & AWC Mapping")} backTo="/home" action={<LanguageSelect />} />
      <div className="bg-brand px-4 py-1.5 flex items-center justify-between text-sm text-teal-100 border-t border-teal-600/40">
        <div className="flex items-center gap-1.5 font-medium">
          <span className="w-2 h-2 rounded-full bg-[#22C55E]" />
          <span>
            {x("Registry Synced: 10:15 AM")}
          </span>
        </div>
        <span className="text-teal-200">
          {x("National LGD Compatible")}
        </span>
      </div>
      <main className="p-4 space-y-4 flex-1 pb-4">
        <div className="space-y-2.5">
          <div className="relative">
            <input className="w-full bg-white border border-gray-300 rounded-lg pl-10 pr-4 touch-btn text-sm text-ink placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="text" placeholder={x("Search worker, 11-digit AWC code, mobile...")} aria-label={x("Search worker, 11-digit AWC code, mobile...")} value={search} onChange={(event) => setSearch(event.target.value)} />
            <svg className="w-4 h-4 text-muted absolute left-3 top-1/2 -translate-y-1/2" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 scrollbar-none">
            <button type="button" className={filter === 0 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-ink text-sm font-medium whitespace-nowrap"} aria-pressed={filter === 0} onClick={() => setFilter(0)}>
              {x("All (113)")}
            </button>
            <button type="button" className={filter === 1 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-ink text-sm font-medium whitespace-nowrap"} aria-pressed={filter === 1} onClick={() => setFilter(1)}>
              {x("Mukhya Sevika (6)")}
            </button>
            <button type="button" className={filter === 2 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-ink text-sm font-medium whitespace-nowrap"} aria-pressed={filter === 2} onClick={() => setFilter(2)}>
              {x("Coordinator (2)")}
            </button>
            <button type="button" className={filter === 3 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-sm font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-rose-50 border border-rose-200 text-rose-700 text-sm font-bold whitespace-nowrap"} aria-pressed={filter === 3} onClick={() => setFilter(3)}>
              {x("Vacant AWC (3)")}
            </button>
          </div>
        </div>
        <div className="space-y-3">
          <div className="sec-heading">
            <span className="sec-bar" />
            {x("ACTIVE AWC CREDENTIAL MAPPINGS")}
          </div>
          {[0].includes(filter) && "sunita m. meshram 27508040101 98765 43210".includes(search.trim().toLowerCase()) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-ink">
                    {x("Sunita M. Meshram")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-teal-50 text-[#0E9AA7] text-sm font-bold">
                    {x("AWW")}
                  </span>
                </div>
                <div className="text-sm text-muted font-mono mt-0.5">
                  {x("AWC Code: 27508040101")}
                </div>
                <div className="text-sm text-muted">
                  {x("Gadchiroli-01 • Sector 4")}
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-sm font-bold">
                {x("Active")}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm text-muted pt-2 border-t border-gray-100">
              <span>
                {x("Phone: +91 98765 43210")}
              </span>
              <span>
                {x("Last MPIN Login: Today 8:15 AM")}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-ink text-sm font-semibold rounded-lg px-3" onClick={() => form.current?.scrollIntoView({ block: "start" })}>
                {x("Assign AWC")}
              </button>
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-ink text-sm font-semibold rounded-lg px-3" onClick={resetPin}>
                {x("Reset Login")}
              </button>
            </div>
          </div>
          )}
          {[0, 3].includes(filter) && "awc vacant 27508040104".includes(search.trim().toLowerCase()) && (
          <div className="bg-white rounded-xl border-2 border-rose-200 p-3.5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-rose-700">
                    {x("AWC Vacant (No Worker Paired)")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 text-sm font-bold">
                    {x("VACANT")}
                  </span>
                </div>
                <div className="text-sm text-muted font-mono mt-0.5">
                  {x("AWC Code: 27508040104")}
                </div>
                <div className="text-sm text-muted">
                  {x("Dhanora Road-04 • Sector 2")}
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-sm font-bold">
                {x("SLA Watch")}
              </span>
            </div>
            <p className="text-sm text-muted bg-rose-50/60 p-2 rounded-lg border border-rose-100">
              {x("Worker on maternity relief since 12 Nov. Temporary charge mapped to Sector MS Anita G.")}
            </p>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0E9AA7] text-white text-sm font-bold rounded-lg px-3" onClick={() => form.current?.scrollIntoView({ block: "start" })}>
                {x("Assign AWC")}
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-ink text-sm font-semibold rounded-lg px-3" onClick={() => form.current?.scrollIntoView({ block: "start" })}>
                {x("Add Relief AWW")}
              </button>
            </div>
          </div>
          )}
          {[0, 1].includes(filter) && "anita r. gedam ms-gdc-04".includes(search.trim().toLowerCase()) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-sm font-bold text-ink">
                    {x("Anita R. Gedam")}
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-sm font-bold">
                    {x("Mukhya Sevika")}
                  </span>
                </div>
                <div className="text-sm text-muted mt-0.5">
                  {x("Assigned: Sector 4 (25 AWCs)")}
                </div>
                <div className="text-sm text-muted">
                  {x("ID: MS-GDC-04 • anita.gedam@icds.mh.gov")}
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-sm font-bold">
                {x("Active")}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm text-muted pt-2 border-t border-gray-100">
              <span>
                {x("Supervision Visits: 18 / 25 Done")}
              </span>
              <span>
                {x("Pending Approvals: 2")}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-ink text-sm font-semibold rounded-lg px-3" aria-expanded={awcs} onClick={() => setAwcs(!awcs)}>
                {x("View AWCs (25)")}
              </button>
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-ink text-sm font-semibold rounded-lg px-3" onClick={resetPin}>
                {x("Reset PIN")}
              </button>
            </div>
            {awcs && (
              <p className="rounded-lg bg-slate-50 p-2.5 text-sm text-ink">{t("cdpo.awc_list")}</p>
            )}
          </div>
          )}
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4 space-y-3.5" ref={form}>
          <div className="sec-heading mb-1">
            <span className="sec-bar" />
            {x("ADD OR UPDATE MAPPING")}
          </div>
          <div>
            <span className="block text-sm font-semibold text-ink mb-1">
              {x("Staff Role")}
            </span>
            <select className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-sm text-ink focus:outline-none focus:border-[#0E9AA7]" aria-label={x("Staff Role")}>
              <option>
                {x("Anganwadi Worker (AWW)")}
              </option>
              <option>
                {x("Anganwadi Helper (AWH)")}
              </option>
              <option>
                {x("Mukhya Sevika (Supervisor)")}
              </option>
              <option>
                {x("Block Poshan Coordinator")}
              </option>
            </select>
          </div>
          <div>
            <span className="block text-sm font-semibold text-ink mb-1">
              {x("11-Digit National LGD AWC Code")}
            </span>
            <input className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-sm text-ink font-mono placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="text" placeholder="e.g. 27508040105" aria-label={x("11-Digit National LGD AWC Code")} inputMode="numeric" maxLength={11} value={code} onChange={(event) => setCode(event.target.value)} />
            <span className="text-sm text-muted mt-0.5 block">
              {x("State (27) • Dist (508) • Project (04) • Village (01) • Center (05)")}
            </span>
          </div>
          <div>
            <span className="block text-sm font-semibold text-ink mb-1">
              {x("Worker Official Mobile Number")}
            </span>
            <input className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-sm text-ink placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="tel" placeholder={x("+91 98XXX XXXXX")} aria-label={x("Worker Official Mobile Number")} />
          </div>
          <div>
            <span className="block text-sm font-semibold text-ink mb-1">
              {x("Government Email ID (Optional)")}
            </span>
            <input className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-sm text-ink placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="email" placeholder={x("worker@icds.mh.gov.in")} aria-label={x("Government Email ID (Optional)")} />
          </div>
          <button type="button" className="w-full touch-btn bg-[#0B7F8A] hover:bg-[#0E9AA7] text-white text-sm font-bold rounded-lg shadow-sm" onClick={() => {
            if (!/^\d{11}$/.test(code)) return toast(x("Enter the 11-digit AWC code."));
            toast(t("cdpo.pin_sent", { pin: newPin() }));
            setCode("");
          }}>
            {x("Save & Issue One-Time PIN")}
          </button>
        </div>
      </main>
      <BottomNav />
    </div>
  );
}

const CDPO_ACTION_OPTIONS: Array<{
  value: CdpoWatchActionType;
  label: string;
  badge: string;
}> = [
  { value: "ISSUE_NOTICE", label: "Issue Corrective Notice", badge: "Corrective Notice" },
  { value: "ROUTE_TO_NRC_MO", label: "Nudge Supervisor / PHC", badge: "Nudge Supervisor / PHC" },
  { value: "ASSIGN_RELIEF_WORKER", label: "Schedule Centre Inspection", badge: "Centre Inspection" },
  { value: "APPROVE_RATION_OVERRIDE", label: "Flag Fraud / Ration Audit", badge: "Fraud / Ration Audit" },
  { value: "PAUSE_AUTO_ROUTING", label: "Log Governance Note", badge: "Governance Note" },
];

const RISK_TAG_LABELS: Record<string, string> = {
  LOW_SUPERVISION_SCORE: "Low Supervision Score",
  OPEN_FRAUD_ALERT: "Open Fraud Alert",
  OVERDUE_ESCALATED_CASE: "Overdue Escalated Case",
  OPEN_GRIEVANCE: "Open Grievance",
  HIGH_SAM_BURDEN: "High SAM Burden",
};

function formatEnumFallback(raw: string): string {
  return raw
    .split("_")
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(" ");
}

function formatRiskTag(tag: string): string {
  return RISK_TAG_LABELS[tag] ?? formatEnumFallback(tag);
}

function formatWatchActionType(actionType: string): string {
  return (
    CDPO_ACTION_OPTIONS.find((opt) => opt.value === actionType)?.badge ??
    formatEnumFallback(actionType)
  );
}

function requestError(error: unknown): string {
  return error instanceof Error ? error.message : "The request could not be completed.";
}

type RelatedIssueOption = {
  key: string;
  label: string;
  awc_id: string | null;
  case_id?: string;
  handover_id?: string;
  grievance_id?: string;
};

export function WatchPage() {
  const { toast } = useStitch();
  const [searchParams] = useSearchParams();
  const focusSection = searchParams.get("section");
  const [watchList, setWatchList] = useState<CdpoWatchListItem[]>([]);
  const [actions, setActions] = useState<CdpoWatchAction[]>([]);
  const [awcs, setAwcs] = useState<AwcDirectoryItem[]>([]);
  const [staff, setStaff] = useState<CdpoStaffItem[]>([]);
  const [cases, setCases] = useState<CaseWorklistItem[]>([]);
  const [fraudAlerts, setFraudAlerts] = useState<FraudAlertItem[]>([]);
  const [grievances, setGrievances] = useState<GrievanceTicketResponse[]>([]);
  const [resolvingTicketId, setResolvingTicketId] = useState<string | null>(null);
  const [grievanceResolveNote, setGrievanceResolveNote] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [lockedAwcId, setLockedAwcId] = useState<string | null>(null);
  const [selectedIssueKey, setSelectedIssueKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [form, setForm] = useState<CdpoWatchActionCreate>({
    action_type: "ISSUE_NOTICE",
    reason: "",
  });

  const refresh = async () => {
    setError("");
    try {
      const [list, actionRows, awcRows, staffRows, caseRes, fraudRows, grievanceRows] =
        await Promise.all([
          getCdpoWatchList(),
          listCdpoWatchActions({ days: 30 }),
          listCdpoAwcs().catch(() => [] as AwcDirectoryItem[]),
          listCdpoStaff({ active_only: true }).catch(() => [] as CdpoStaffItem[]),
          apiClient
            .get<CaseListResponse>("/api/v1/cases?limit=100")
            .catch(() => ({ items: [] }) as Pick<CaseListResponse, "items">),
          phase3Client.listFraudAlerts("OPEN").catch(() => [] as FraudAlertItem[]),
          phase3Client.listOversightGrievances().catch(() => [] as GrievanceTicketResponse[]),
        ]);
      setWatchList(list);
      setActions(actionRows);
      setAwcs(awcRows);
      setStaff(staffRows);
      setCases(caseRes.items ?? []);
      setFraudAlerts(fraudRows);
      setGrievances(grievanceRows);
    } catch (loadError) {
      setError(requestError(loadError));
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  const awcNameById = new Map(
    awcs.map((awc) => [awc.awc_id, awc.awc_name] as const),
  );
  for (const item of watchList) {
    if (!awcNameById.has(item.awc_id)) {
      awcNameById.set(item.awc_id, item.awc_name);
    }
  }

  const issueOptions: RelatedIssueOption[] = [
    ...cases
      .filter((c) => !c.status.startsWith("CLOSED_"))
      .map((c) => ({
        key: `case:${c.case_id}`,
        label: `Case ${c.case_id} · ${formatEnumFallback(c.tier1_primary_flag)} (${c.pseudonym_id})`,
        awc_id: c.awc_id,
        case_id: c.case_id,
      })),
    ...fraudAlerts
      .filter((a) => a.status === "OPEN")
      .map((a) => ({
        key: a.handover_id ? `handover:${a.handover_id}` : `alert:${a.alert_id}`,
        label: `Fraud Alert ${a.alert_id} · ${formatEnumFallback(a.indicator_code)}`,
        awc_id: a.awc_id,
        handover_id: a.handover_id ?? undefined,
      })),
    ...grievances
      .filter((g) => g.status !== "RESOLVED")
      .map((g) => ({
        key: `grievance:${g.ticket_id}`,
        label: `Grievance ${g.ticket_id} · ${formatEnumFallback(g.category)}`,
        awc_id: g.awc_id,
        grievance_id: g.ticket_id,
      })),
  ];

  const filteredIssues = form.awc_id
    ? issueOptions.filter((issue) => issue.awc_id === form.awc_id)
    : issueOptions;

  const selectedAwcSector = form.awc_id
    ? awcs.find((awc) => awc.awc_id === form.awc_id)?.sector_id
    : undefined;
  const matchingStaff = form.awc_id
    ? staff.filter(
        (person) =>
          person.awc_id === form.awc_id ||
          (selectedAwcSector && person.sector_id === selectedAwcSector) ||
          person.role === "SUPERVISOR",
      )
    : staff;

  const openModalForAwc = (awcId?: string) => {
    setError("");
    setSelectedIssueKey("");
    setLockedAwcId(awcId ?? null);
    setForm({
      action_type: "ISSUE_NOTICE",
      awc_id: awcId ?? awcs[0]?.awc_id ?? watchList[0]?.awc_id ?? "",
      reason: "",
    });
    setShowForm(true);
  };

  const submitAction = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (form.reason.trim().length < 5) {
      setError("Enter a reason with at least 5 characters.");
      return;
    }
    const chosenIssue = issueOptions.find((issue) => issue.key === selectedIssueKey);
    const trimmedReason = form.reason.trim();
    const finalReason =
      chosenIssue?.grievance_id && !trimmedReason.includes(chosenIssue.grievance_id)
        ? `[${chosenIssue.grievance_id}] ${trimmedReason}`
        : trimmedReason;
    setBusy(true);
    setError("");
    try {
      await createCdpoWatchAction({
        action_type: form.action_type,
        reason: finalReason,
        awc_id: form.awc_id?.trim() || undefined,
        case_id: chosenIssue?.case_id || form.case_id?.trim() || undefined,
        handover_id: chosenIssue?.handover_id || form.handover_id?.trim() || undefined,
        target_user_id: form.target_user_id?.trim() || undefined,
      });
      setForm({ action_type: "ISSUE_NOTICE", reason: "" });
      setSelectedIssueKey("");
      setShowForm(false);
      await refresh();
      toast("Watch action logged.");
    } catch (submitError) {
      setError(requestError(submitError));
    } finally {
      setBusy(false);
    }
  };

  const openGrievances = grievances.filter(
    (g) => g.status === "OPEN" || g.status === "IN_PROGRESS",
  );

  const resolveGrievance = async (ticketId: string) => {
    const trimmed = grievanceResolveNote.trim();
    if (trimmed.length < 3) {
      setError("Enter a resolution note with at least 3 characters.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await phase3Client.updateOversightGrievance(ticketId, {
        status: "RESOLVED",
        resolution_notes: trimmed,
      });
      setResolvingTicketId(null);
      setGrievanceResolveNote("");
      await refresh();
      toast("Grievance resolved.");
    } catch (resolveErr) {
      setError(requestError(resolveErr));
    } finally {
      setBusy(false);
    }
  };

  const grievancesSection = (
    <section className="space-y-3">
      <h2 className="font-bold">Open Grievances ({openGrievances.length})</h2>
      {openGrievances.length === 0 && (
        <p className="card p-4 text-sm text-muted">No open grievances in this block.</p>
      )}
      {openGrievances.map((g) => {
        const expanded = resolvingTicketId === g.ticket_id;
        return (
          <article key={g.ticket_id} className="card space-y-2 p-4">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <h3 className="text-sm font-bold text-ink">
                  {formatEnumFallback(g.category)} · {g.awc_id}
                </h3>
                <p className="text-xs text-muted">
                  {g.ticket_id} · {g.status}
                </p>
              </div>
              <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-900">
                {g.status}
              </span>
            </div>
            <p className="text-sm text-ink">{g.description}</p>
            {!expanded ? (
              <div className="flex gap-2">
                <button
                  type="button"
                  className="btn-outline flex-1 px-3 py-1.5 text-sm"
                  onClick={() => openModalForAwc(g.awc_id)}
                >
                  Take Action
                </button>
                <button
                  type="button"
                  className="btn-primary flex-1 px-3 py-1.5 text-sm"
                  onClick={() => {
                    setResolvingTicketId(g.ticket_id);
                    setGrievanceResolveNote("");
                  }}
                >
                  Resolve
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                <input
                  type="text"
                  className="field text-sm"
                  placeholder="Resolution note (min 3 chars)..."
                  value={grievanceResolveNote}
                  onChange={(e) => setGrievanceResolveNote(e.target.value)}
                />
                <div className="flex gap-2">
                  <button
                    type="button"
                    className="btn-outline flex-1 text-sm"
                    onClick={() => setResolvingTicketId(null)}
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    className="btn-primary flex-1 text-sm"
                    disabled={busy || grievanceResolveNote.trim().length < 3}
                    onClick={() => void resolveGrievance(g.ticket_id)}
                  >
                    Confirm Resolve
                  </button>
                </div>
              </div>
            )}
          </article>
        );
      })}
    </section>
  );

  return (
    <div className="font-outfit mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-[#F6F7F9] text-[#1E293B]">
      <Header title="Watch list & interventions" backTo="/home" action={<LanguageSelect />} />
      <main className="flex-1 space-y-4 p-4">
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        {focusSection === "grievances" && grievancesSection}
        <section className="space-y-3">
          <h2 className="font-bold">AWCs requiring intervention ({watchList.length})</h2>
          {watchList.length === 0 && <p className="card p-4 text-sm text-muted">No AWCs are currently flagged.</p>}
          {watchList.map((item) => (
            <article key={item.awc_id} className="card space-y-2.5 p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <h3 className="text-base font-bold text-ink">{item.awc_name}</h3>
                  <p className="text-xs text-muted">{item.awc_id}</p>
                </div>
                <button
                  type="button"
                  className="btn-outline shrink-0 px-3 py-1.5 text-sm"
                  onClick={() => openModalForAwc(item.awc_id)}
                >
                  Take Action
                </button>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {item.risk_tags.map((tag) => (
                  <span key={tag} className="rounded-full bg-amber-100 px-2.5 py-1 text-xs font-bold text-amber-900">
                    {formatRiskTag(tag)}
                  </span>
                ))}
              </div>
              {item.recent_watch_actions.map((action) => (
                <p key={action.action_id} className="border-t border-line pt-2 text-sm">
                  <span className="font-semibold">{formatWatchActionType(action.action_type)}:</span>{" "}
                  {action.reason}
                </p>
              ))}
            </article>
          ))}
        </section>
        {focusSection !== "grievances" && grievancesSection}
        <section className="space-y-3">
          <h2 className="font-bold">Recent action log ({actions.length})</h2>
          {actions.length === 0 && <p className="card p-4 text-sm text-muted">No recent watch actions recorded.</p>}
          {actions.map((action) => {
            const centreLabel = action.awc_id
              ? `${awcNameById.get(action.awc_id) ?? action.awc_id}`
              : "Block-wide";
            return (
              <article key={action.action_id} className="card space-y-1 p-3.5 text-sm">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-ink">{formatWatchActionType(action.action_type)}</span>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-700">
                    {centreLabel}
                  </span>
                </div>
                <p className="text-ink">{action.reason}</p>
                <p className="text-xs text-muted">
                  {action.awc_id ? `${action.awc_id} · ` : ""}
                  {new Date(action.created_at).toLocaleString()}
                </p>
              </article>
            );
          })}
        </section>
      </main>
      <BottomNav />
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 p-3 sm:items-center">
          <form onSubmit={(event) => void submitAction(event)} className="card w-full max-w-lg space-y-3 p-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-bold">Take Action</h2>
              <button type="button" className="btn-outline" onClick={() => setShowForm(false)}>Close</button>
            </div>
            <label className="block text-sm font-semibold">Action type
              <select
                className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                value={form.action_type}
                onChange={(event) => setForm({ ...form, action_type: event.currentTarget.value as CdpoWatchActionType })}
              >
                {CDPO_ACTION_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </label>
            {lockedAwcId ? (
              <div className="rounded-lg border border-line bg-surface px-3 py-2.5 text-sm">
                <span className="text-muted">Centre: </span>
                <span className="font-bold text-ink">
                  {lockedAwcId} — {awcNameById.get(lockedAwcId) ?? lockedAwcId}
                </span>
              </div>
            ) : (
              <label className="block text-sm font-semibold">Target AWC
                <select
                  className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                  value={form.awc_id ?? ""}
                  onChange={(event) => {
                    const nextAwcId = event.currentTarget.value;
                    setSelectedIssueKey("");
                    setForm({
                      ...form,
                      awc_id: nextAwcId,
                      case_id: undefined,
                      handover_id: undefined,
                      target_user_id: undefined,
                    });
                  }}
                >
                  <option value="">Block-wide (no specific centre)</option>
                  {awcs.map((awc) => (
                    <option key={awc.awc_id} value={awc.awc_id}>
                      {awc.awc_id} — {awc.awc_name}
                    </option>
                  ))}
                  {watchList
                    .filter((w) => !awcs.some((a) => a.awc_id === w.awc_id))
                    .map((w) => (
                      <option key={w.awc_id} value={w.awc_id}>
                        {w.awc_id} — {w.awc_name}
                      </option>
                    ))}
                </select>
              </label>
            )}
            <label className="block text-sm font-semibold">Related Issue / Case / Grievance (optional)
              <select
                className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                value={selectedIssueKey}
                onChange={(event) => setSelectedIssueKey(event.currentTarget.value)}
              >
                <option value="">None — Centre-level action</option>
                {filteredIssues.map((issue) => (
                  <option key={issue.key} value={issue.key}>
                    {issue.label}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-semibold">Notify / Target Staff (optional)
              <select
                className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                value={form.target_user_id ?? ""}
                onChange={(event) => setForm({ ...form, target_user_id: event.currentTarget.value || undefined })}
              >
                <option value="">None</option>
                {matchingStaff.map((person) => (
                  <option key={person.user_id} value={person.user_id}>
                    {person.full_name ?? person.user_id} · {person.role}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-semibold">Reason (minimum 5 characters)
              <textarea
                className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                rows={3}
                placeholder="Describe inspection finding, follow-up ask, or governance note…"
                value={form.reason}
                onChange={(event) => setForm({ ...form, reason: event.currentTarget.value })}
              />
            </label>
            {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
            <button type="submit" className="btn-primary w-full" disabled={busy}>
              {busy ? "Saving…" : "Submit action"}
            </button>
          </form>
        </div>
      )}
    </div>
  );
}

export function IncentivesPage() {
  const [searchParams] = useSearchParams();
  const statusFilter = searchParams.get("status") as IncentiveApprovalItem["status"] | null;
  const [month, setMonth] = useState(
    searchParams.get("month") || new Date().toISOString().slice(0, 7),
  );
  const [items, setItems] = useState<IncentiveApprovalItem[]>([]);
  const [holdNotes, setHoldNotes] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = async () => {
    setError("");
    try {
      setItems(await listCdpoIncentives({ month, ...(statusFilter ? { status: statusFilter } : {}) }));
    } catch (loadError) {
      setError(requestError(loadError));
    }
  };

  useEffect(() => {
    void refresh();
  }, [month, statusFilter]);

  const recompute = async () => {
    setBusy(true);
    setError("");
    try {
      await computeCdpoIncentives(month);
      await refresh();
    } catch (computeError) {
      setError(requestError(computeError));
    } finally {
      setBusy(false);
    }
  };

  const decide = async (item: IncentiveApprovalItem, status: "APPROVED" | "HELD") => {
    const notes = holdNotes[item.approval_id]?.trim() ?? "";
    if (status === "HELD" && !notes) {
      setError("A reason note is required to hold an incentive.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await decideCdpoIncentive(item.approval_id, { status, notes: notes || undefined });
      await refresh();
    } catch (decisionError) {
      setError(requestError(decisionError));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="font-outfit mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-surface text-ink">
      <Header title="Performance-linked incentives" backTo="/home" action={<LanguageSelect />} />
      <main className="flex-1 space-y-4 p-4">
        <section className="card flex flex-wrap items-end gap-3 p-4">
          <label className="flex-1 text-sm font-semibold">Cycle month
            <input type="month" className="mt-1 w-full rounded-lg border border-line bg-card p-3" value={month}
              onChange={(event) => setMonth(event.currentTarget.value)} />
          </label>
          <button type="button" className="btn-primary" disabled={busy} onClick={() => void recompute()}>
            Recompute Eligibility
          </button>
        </section>
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        <h2 className="font-bold">
          {statusFilter === "PENDING"
            ? `Pending PLI Incentives (${items.length})`
            : `Incentive Approvals (${items.length})`}
        </h2>
        {items.map((item) => (
          <article key={item.approval_id} className="card space-y-3 p-4">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="font-bold">{item.worker_name ?? item.worker_user_id}</h2>
                <p className="text-sm text-muted">{item.worker_role} · {item.awc_id}</p>
              </div>
              <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-bold">{item.status}</span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-sm">
              <p>Growth coverage: <strong>{item.growth_coverage_pct}%</strong></p>
              <p>Home visits: <strong>{item.home_visit_pct}%</strong></p>
              <p>Eligibility: <strong>{item.eligible ? "Eligible" : "Not eligible"}</strong></p>
              <p>Amount: <strong>₹{item.amount_inr}</strong></p>
            </div>
            {item.status === "PENDING" && (
              <>
                <label className="block text-sm font-semibold">Hold reason
                  <input className="mt-1 w-full rounded-lg border border-line bg-card p-3"
                    value={holdNotes[item.approval_id] ?? ""}
                    onChange={(event) => setHoldNotes({ ...holdNotes, [item.approval_id]: event.currentTarget.value })} />
                </label>
                <div className="grid grid-cols-2 gap-2">
                  <button type="button" className="btn-primary" disabled={busy} onClick={() => void decide(item, "APPROVED")}>Approve</button>
                  <button type="button" className="btn-outline" disabled={busy || !(holdNotes[item.approval_id] ?? "").trim()}
                    onClick={() => void decide(item, "HELD")}>Hold</button>
                </div>
              </>
            )}
          </article>
        ))}
        {items.length === 0 && !error && <p className="card p-4 text-sm text-muted">No incentive approvals for this cycle.</p>}
      </main>
      <BottomNav />
    </div>
  );
}

export function VisitLogsPage() {
  const [visits, setVisits] = useState<CdpoVisitLogItem[]>([]);
  const [sync, setSync] = useState<CdpoSyncLogsResponse | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    void Promise.all([listCdpoVisitLogs(), listCdpoSyncLogs({ limit: 50 })])
      .then(([visitRows, syncData]) => {
        setVisits(visitRows);
        setSync(syncData);
      })
      .catch((loadError: unknown) => setError(requestError(loadError)));
  }, []);

  return (
    <div className="font-outfit mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-surface text-ink">
      <Header title="Supervision visits & field sync" backTo="/home" action={<LanguageSelect />} />
      <main className="flex-1 space-y-4 p-4">
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        {sync && (
          <section className="card space-y-3 p-4">
            <h2 className="font-bold">Field sync health</h2>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div><strong className="block text-xl">{sync.total_events}</strong><span className="text-xs">Events</span></div>
              <div><strong className="block text-xl text-red-700">{sync.conflict_count}</strong><span className="text-xs">Conflicts</span></div>
              <div><strong className="block text-xl text-amber-700">{sync.retryable_count}</strong><span className="text-xs">Retryable</span></div>
            </div>
            <h3 className="font-semibold">Recent sync and conflict events</h3>
            {sync.recent_events.map((event, index) => (
              <article key={event.event_id ?? event.client_event_id ?? `${event.user_id ?? "sync"}-${index}`} className="border-t border-line pt-2 text-sm">
                <p className="font-semibold">{event.event_type ?? "Sync event"} · {event.status ?? event.result ?? "Received"}</p>
                <p>{event.awc_id ?? "AWC unavailable"}{event.error_code ? ` · ${event.error_code}` : ""}</p>
                <p className="text-muted">{event.created_at ?? event.received_at ?? ""}</p>
              </article>
            ))}
          </section>
        )}
        <section className="space-y-3">
          <h2 className="font-bold">Block supervision visits</h2>
          {visits.map((visit) => (
            <article key={visit.visit_id} className="card p-4">
              <p className="font-bold">{visit.awc_id} · {visit.inspector_name ?? visit.inspector_user_id}</p>
              <p className="text-sm">{visit.inspector_role} · {new Date(visit.visited_at).toLocaleString()}</p>
              <p className="text-sm">Score: {visit.score_pct}%</p>
            </article>
          ))}
          {visits.length === 0 && !error && <p className="card p-4 text-sm text-muted">No supervision visits found.</p>}
        </section>
      </main>
      <BottomNav />
    </div>
  );
}

export function StaffPage() {
  const { toast } = useStitch();
  const [searchParams] = useSearchParams();
  const activeTab = searchParams.get("tab");
  const [awcs, setAwcs] = useState<AwcDirectoryItem[]>([]);
  const [staff, setStaff] = useState<CdpoStaffItem[]>([]);
  const [showRegisterAwc, setShowRegisterAwc] = useState(false);
  const [showInactiveAwcs, setShowInactiveAwcs] = useState(false);
  const [showInactiveStaff, setShowInactiveStaff] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [awcForm, setAwcForm] = useState<AwcCreateInput>({
    awc_id: "",
    awc_name: "",
    village_lgd_code: "",
    sector_id: "",
  });
  const [staffForm, setStaffForm] = useState<CdpoStaffCreateInput>({
    user_id: "",
    role: "AWW",
    mobile: "",
    initial_mpin: "",
  });
  const [awcDrafts, setAwcDrafts] = useState<Record<string, { sector_id: string; phc_id: string }>>({});
  const [customAwcFields, setCustomAwcFields] = useState<Record<string, { sector?: boolean; phc?: boolean }>>({});
  const [staffDrafts, setStaffDrafts] = useState<Record<string, string>>({});
  const [pinDrafts, setPinDrafts] = useState<Record<string, string>>({});

  const refresh = async () => {
    setError("");
    try {
      const [awcRows, staffRows] = await Promise.all([
        listCdpoAwcs(),
        listCdpoStaff({ active_only: false }),
      ]);
      setAwcs(awcRows);
      setStaff(staffRows);
    } catch (loadError) {
      setError(requestError(loadError));
    }
  };

  useEffect(() => {
    void refresh();
  }, []);

  const sectorOptions = Array.from(
    new Set([
      "GDC-SEC-01",
      "GDC-SEC-02",
      "GDC-SEC-03",
      ...awcs.map((a) => a.sector_id).filter(Boolean),
    ]),
  ).sort();

  const phcOptions = Array.from(
    new Set([
      "PHC-GDC-01",
      "PHC-GDC-02",
      "PHC-GDC-03",
      ...awcs.map((a) => a.phc_id ?? "").filter(Boolean),
    ]),
  ).sort();

  const addAwc = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await createCdpoAwc(awcForm);
      setAwcForm({ awc_id: "", awc_name: "", village_lgd_code: "", sector_id: "" });
      setShowRegisterAwc(false);
      await refresh();
      toast("AWC registered.");
    } catch (submitError) {
      setError(requestError(submitError));
    } finally {
      setBusy(false);
    }
  };

  const addStaff = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!/^\d{4}$/.test(staffForm.initial_mpin)) {
      setError("Initial MPIN must contain exactly 4 digits.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await createCdpoStaff(staffForm);
      setStaffForm({ user_id: "", role: "AWW", mobile: "", initial_mpin: "" });
      await refresh();
      toast("Staff account created.");
    } catch (submitError) {
      setError(requestError(submitError));
    } finally {
      setBusy(false);
    }
  };

  const updateAwc = async (awc: AwcDirectoryItem, changes: AwcUpdateInput, message: string) => {
    setBusy(true);
    setError("");
    try {
      await updateCdpoAwc(awc.awc_id, changes);
      setAwcDrafts((prev) => {
        const next = { ...prev };
        delete next[awc.awc_id];
        return next;
      });
      setCustomAwcFields((prev) => {
        const next = { ...prev };
        delete next[awc.awc_id];
        return next;
      });
      await refresh();
      toast(message);
    } catch (updateError) {
      setError(requestError(updateError));
    } finally {
      setBusy(false);
    }
  };

  const updateStaff = async (person: CdpoStaffItem, changes: CdpoStaffUpdateInput, message: string) => {
    setBusy(true);
    setError("");
    try {
      await updateCdpoStaff(person.user_id, changes);
      await refresh();
      toast(message);
    } catch (updateError) {
      setError(requestError(updateError));
    } finally {
      setBusy(false);
    }
  };

  const resetPin = async (person: CdpoStaffItem) => {
    const pin = pinDrafts[person.user_id] ?? "";
    if (!/^\d{4}$/.test(pin)) {
      setError("New MPIN must contain exactly 4 digits.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await resetCdpoStaffMpin(person.user_id, pin);
      setPinDrafts({ ...pinDrafts, [person.user_id]: "" });
      toast("Staff MPIN reset.");
    } catch (resetError) {
      setError(requestError(resetError));
    } finally {
      setBusy(false);
    }
  };

  const activeAwcs = awcs.filter((a) => a.is_active);
  const inactiveAwcCount = awcs.length - activeAwcs.length;
  const visibleAwcs = showInactiveAwcs ? awcs : activeAwcs;
  const activeStaff = staff.filter((s) => s.is_active);
  const inactiveStaffCount = staff.length - activeStaff.length;
  const visibleStaff = showInactiveStaff ? staff : activeStaff;

  const awcSection = (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-base font-bold">AWC directory ({activeAwcs.length})</h2>
        <div className="flex items-center gap-2">
          {inactiveAwcCount > 0 && (
            <button
              type="button"
              className="btn-outline px-3 py-1.5 text-xs"
              onClick={() => setShowInactiveAwcs((v) => !v)}
            >
              {showInactiveAwcs ? "Hide inactive" : `Show inactive (${inactiveAwcCount})`}
            </button>
          )}
          <button
            type="button"
            className="btn-primary px-3 py-2 text-sm"
            aria-expanded={showRegisterAwc}
            onClick={() => setShowRegisterAwc((open) => !open)}
          >
            {showRegisterAwc ? "Close form" : "+ Register New AWC"}
          </button>
        </div>
      </div>
      {showRegisterAwc && (
        <form onSubmit={(event) => void addAwc(event)} className="card space-y-3 p-4">
          <h3 className="font-bold">Register AWC</h3>
          <input required aria-label="AWC ID" placeholder="AWC ID" className="w-full rounded-lg border border-line bg-card p-3" value={awcForm.awc_id} onChange={(event) => setAwcForm({ ...awcForm, awc_id: event.currentTarget.value })} />
          <input required aria-label="AWC name" placeholder="AWC name" className="w-full rounded-lg border border-line bg-card p-3" value={awcForm.awc_name} onChange={(event) => setAwcForm({ ...awcForm, awc_name: event.currentTarget.value })} />
          <input required aria-label="Village LGD code" placeholder="Village LGD code" className="w-full rounded-lg border border-line bg-card p-3" value={awcForm.village_lgd_code} onChange={(event) => setAwcForm({ ...awcForm, village_lgd_code: event.currentTarget.value })} />
          <input required aria-label="Sector ID" placeholder="Sector ID" className="w-full rounded-lg border border-line bg-card p-3" value={awcForm.sector_id} onChange={(event) => setAwcForm({ ...awcForm, sector_id: event.currentTarget.value })} />
          <input aria-label="PHC ID" placeholder="PHC ID (optional)" className="w-full rounded-lg border border-line bg-card p-3" value={awcForm.phc_id ?? ""} onChange={(event) => setAwcForm({ ...awcForm, phc_id: event.currentTarget.value || null })} />
          <button className="btn-primary w-full" disabled={busy}>Add AWC</button>
        </form>
      )}
      <section className="space-y-3">
        {visibleAwcs.map((awc) => {
          const draft = awcDrafts[awc.awc_id] ?? { sector_id: awc.sector_id, phc_id: awc.phc_id ?? "" };
          const custom = customAwcFields[awc.awc_id] ?? {};
          const sectorInList = sectorOptions.includes(draft.sector_id);
          const phcInList = draft.phc_id === "" || phcOptions.includes(draft.phc_id);
          return (
            <article key={awc.awc_id} className="card space-y-2.5 p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="font-bold text-ink">{awc.awc_name}</p>
                  <p className="text-xs text-muted">{awc.awc_id} · Active staff: {awc.active_staff_count ?? 0}</p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                    awc.is_active
                      ? "bg-emerald-100 text-emerald-900"
                      : "bg-slate-200 text-slate-700"
                  }`}
                >
                  {awc.is_active ? "Active" : "Inactive"}
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <label className="block text-xs font-semibold text-muted">
                  Assigned Sector
                  {custom.sector || (!sectorInList && draft.sector_id) ? (
                    <input
                      aria-label={`${awc.awc_id} sector`}
                      className="mt-1 w-full rounded-lg border border-line bg-card p-2 text-sm text-ink"
                      value={draft.sector_id}
                      onChange={(event) =>
                        setAwcDrafts({
                          ...awcDrafts,
                          [awc.awc_id]: { ...draft, sector_id: event.currentTarget.value },
                        })
                      }
                    />
                  ) : (
                    <select
                      aria-label={`${awc.awc_id} sector`}
                      className="mt-1 w-full rounded-lg border border-line bg-card p-2 text-sm text-ink"
                      value={draft.sector_id}
                      onChange={(event) => {
                        const val = event.currentTarget.value;
                        if (val === "__custom__") {
                          setCustomAwcFields({ ...customAwcFields, [awc.awc_id]: { ...custom, sector: true } });
                          return;
                        }
                        setAwcDrafts({ ...awcDrafts, [awc.awc_id]: { ...draft, sector_id: val } });
                      }}
                    >
                      {sectorOptions.map((sec) => (
                        <option key={sec} value={sec}>{sec}</option>
                      ))}
                      <option value="__custom__">Edit custom sector…</option>
                    </select>
                  )}
                </label>
                <label className="block text-xs font-semibold text-muted">
                  Linked PHC
                  {custom.phc || (!phcInList && draft.phc_id) ? (
                    <input
                      aria-label={`${awc.awc_id} PHC`}
                      className="mt-1 w-full rounded-lg border border-line bg-card p-2 text-sm text-ink"
                      value={draft.phc_id}
                      onChange={(event) =>
                        setAwcDrafts({
                          ...awcDrafts,
                          [awc.awc_id]: { ...draft, phc_id: event.currentTarget.value },
                        })
                      }
                    />
                  ) : (
                    <select
                      aria-label={`${awc.awc_id} PHC`}
                      className="mt-1 w-full rounded-lg border border-line bg-card p-2 text-sm text-ink"
                      value={draft.phc_id}
                      onChange={(event) => {
                        const val = event.currentTarget.value;
                        if (val === "__custom__") {
                          setCustomAwcFields({ ...customAwcFields, [awc.awc_id]: { ...custom, phc: true } });
                          return;
                        }
                        setAwcDrafts({ ...awcDrafts, [awc.awc_id]: { ...draft, phc_id: val } });
                      }}
                    >
                      <option value="">Unassigned</option>
                      {phcOptions.map((phc) => (
                        <option key={phc} value={phc}>{phc}</option>
                      ))}
                      <option value="__custom__">Edit custom PHC…</option>
                    </select>
                  )}
                </label>
              </div>
              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  className="btn-outline"
                  disabled={busy}
                  onClick={() =>
                    void updateAwc(
                      awc,
                      { sector_id: draft.sector_id, phc_id: draft.phc_id || null },
                      `Assignment saved for ${awc.awc_name}.`,
                    )
                  }
                >
                  Save Assignment
                </button>
                <button
                  type="button"
                  className="btn-outline"
                  disabled={busy}
                  onClick={() =>
                    void updateAwc(
                      awc,
                      { is_active: !awc.is_active },
                      awc.is_active ? `${awc.awc_name} deactivated.` : `${awc.awc_name} reactivated.`,
                    )
                  }
                >
                  {awc.is_active ? "Deactivate" : "Reactivate"}
                </button>
              </div>
            </article>
          );
        })}
      </section>
    </>
  );

  const staffSection = (
    <>
      <form onSubmit={(event) => void addStaff(event)} className="card space-y-3 p-4">
        <h2 className="font-bold">Register staff member</h2>
        <input required aria-label="User ID" placeholder="User ID" className="w-full rounded-lg border border-line bg-card p-3" value={staffForm.user_id} onChange={(event) => setStaffForm({ ...staffForm, user_id: event.currentTarget.value })} />
        <input aria-label="Full name" placeholder="Full name" className="w-full rounded-lg border border-line bg-card p-3" value={staffForm.full_name ?? ""} onChange={(event) => setStaffForm({ ...staffForm, full_name: event.currentTarget.value || null })} />
        <input required aria-label="Mobile" placeholder="Mobile" className="w-full rounded-lg border border-line bg-card p-3" value={staffForm.mobile} onChange={(event) => setStaffForm({ ...staffForm, mobile: event.currentTarget.value })} />
        <select aria-label="Role" className="w-full rounded-lg border border-line bg-card p-3" value={staffForm.role} onChange={(event) => setStaffForm({ ...staffForm, role: event.currentTarget.value as CdpoStaffCreateInput["role"] })}>
          <option value="AWW">AWW</option><option value="ASHA">ASHA</option><option value="SUPERVISOR">SUPERVISOR</option>
        </select>
        <select aria-label="AWC assignment" className="w-full rounded-lg border border-line bg-card p-3" value={staffForm.awc_id ?? ""} onChange={(event) => setStaffForm({ ...staffForm, awc_id: event.currentTarget.value || null })}>
          <option value="">No AWC assigned</option>{awcs.map((awc) => <option key={awc.awc_id} value={awc.awc_id}>{awc.awc_name} · {awc.awc_id}</option>)}
        </select>
        <input required inputMode="numeric" maxLength={4} pattern="[0-9]{4}" aria-label="Initial 4-digit MPIN" placeholder="Initial 4-digit MPIN" className="w-full rounded-lg border border-line bg-card p-3" value={staffForm.initial_mpin} onChange={(event) => setStaffForm({ ...staffForm, initial_mpin: event.currentTarget.value })} />
        <button className="btn-primary w-full" disabled={busy}>Create staff account</button>
      </form>
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold">Staff directory ({activeStaff.length})</h2>
          {inactiveStaffCount > 0 && (
            <button
              type="button"
              className="btn-outline px-3 py-1.5 text-xs"
              onClick={() => setShowInactiveStaff((v) => !v)}
            >
              {showInactiveStaff ? "Hide inactive" : `Show inactive (${inactiveStaffCount})`}
            </button>
          )}
        </div>
        {visibleStaff.map((person) => (
          <article key={person.user_id} className="card space-y-2 p-4">
            <p className="font-bold">{person.full_name ?? person.user_id} · {person.role}</p>
            <p className="text-sm text-muted">{person.mobile ?? "No mobile"} · {person.is_active ? "Active" : "Inactive"}</p>
            <select aria-label={`${person.user_id} AWC mapping`} className="w-full rounded-lg border border-line bg-card p-3"
              value={staffDrafts[person.user_id] ?? person.awc_id ?? ""}
              onChange={(event) => setStaffDrafts({ ...staffDrafts, [person.user_id]: event.currentTarget.value })}>
              <option value="">No AWC assigned</option>{awcs.map((awc) => <option key={awc.awc_id} value={awc.awc_id}>{awc.awc_name} · {awc.awc_id}</option>)}
            </select>
            <div className="grid grid-cols-2 gap-2">
              <button type="button" className="btn-outline" disabled={busy} onClick={() => void updateStaff(person, { awc_id: staffDrafts[person.user_id] || null }, "Staff AWC updated.")}>Save AWC</button>
              <button type="button" className="btn-outline" disabled={busy} onClick={() => void updateStaff(person, { is_active: !person.is_active }, person.is_active ? "Staff deactivated." : "Staff reactivated.")}>{person.is_active ? "Deactivate" : "Reactivate"}</button>
            </div>
            <div className="flex gap-2">
              <input aria-label={`${person.user_id} new MPIN`} inputMode="numeric" maxLength={4} pattern="[0-9]{4}" placeholder="New 4-digit MPIN"
                className="min-w-0 flex-1 rounded-lg border border-line bg-card p-3" value={pinDrafts[person.user_id] ?? ""}
                onChange={(event) => setPinDrafts({ ...pinDrafts, [person.user_id]: event.currentTarget.value })} />
              <button type="button" className="btn-outline" disabled={busy} onClick={() => void resetPin(person)}>Reset MPIN</button>
            </div>
          </article>
        ))}
      </section>
    </>
  );

  return (
    <div className="font-outfit mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-[#F6F7F9] text-[#1E293B]">
      <Header title="AWC directory & staff administration" backTo="/home" action={<LanguageSelect />} />
      <main className="flex-1 space-y-4 p-4">
        {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}
        {activeTab === "staff" ? (
          <>
            {staffSection}
            {awcSection}
          </>
        ) : (
          <>
            {awcSection}
            {staffSection}
          </>
        )}
      </main>
      <BottomNav />
    </div>
  );
}
