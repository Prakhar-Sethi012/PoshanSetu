import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { DemoBadge } from "../../../core/ui/layout";
import { hideBroken, LanguagePill, PhotoButton, useStitch } from "../../../core/ui/stitch";

export function FieldVisitPage() {
  const { soon, notSaved, navigate } = useStitch();
  const [started, setStarted] = useState(false);
  const [done, setDone] = useState([true, true, true, false, true, true]);
  return (
    <div className="font-jakarta mx-auto w-full max-w-[480px] bg-surface text-on-surface antialiased flex flex-col min-h-screen">
      <header className="sticky top-0 w-full z-50 pt-safe" style={{ backgroundColor: "rgb(14, 154, 167)" }}>
        <div className="h-16 px-4 flex items-center justify-between">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" className="w-10 h-10 flex items-center justify-center text-white rounded-full hover:bg-white/10 active:scale-95 transition-all" aria-label="Go Back" onClick={() => navigate("/home")}>
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="text-lg font-bold text-white tracking-tight truncate">
              Field supervision
            </h1>
          </div>
          <div className="flex items-center flex-shrink-0">
            <LanguagePill className="bg-white/20 border border-white/30 rounded-full px-3 py-1.5 flex items-center gap-1.5 text-xs font-medium text-white hover:bg-white/30 transition-colors">
                <svg className="w-3.5 h-3.5 fill-current flex-shrink-0" viewBox="0 0 24 24">
                  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z" />
                </svg>
                <span>
                  मराठी
                </span>

            </LanguagePill>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full mx-auto gap-4 pb-6">
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-3 text-on-surface">
            <div className="flex items-start justify-between gap-2">
              <div className="flex flex-col min-w-0">
                <div className="flex items-center gap-1">
                  <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
                    <span className="material-symbols-outlined text-primary text-[20px]" aria-hidden="true">location_city</span>
                  </div>
                  <h2 className="text-b-headline-sm font-jakarta text-on-surface truncate">
                    AWC Navegaon-02
                  </h2>
                </div>
                <p className="text-b-body-sm font-jakarta text-on-surface-variant mt-1">
                  {"Worker:"}{" "}
                  <span className="font-semibold text-on-surface">
                    Sunita M.
                  </span>
                  {" "}{"• Sector 4"}
                </p>
              </div>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-b-label-sm font-jakarta flex-shrink-0 font-semibold">
                <span className="w-1.5 h-1.5 rounded-full bg-primary animate-pulse" />
                {" "}{"Assigned"}
              </span>
            </div>
            <div className="flex items-center gap-1 bg-surface-container-low px-3 py-2.5 rounded-lg text-on-surface">
              <span className="material-symbols-outlined text-[18px] text-primary flex-shrink-0" aria-hidden="true">check_circle</span>
              <p className="text-b-label-md font-jakarta tracking-tight truncate text-on-surface">
                {"GPS location saved"}{" "}
                <span className="text-on-surface-variant font-normal">
                  (accurate to 3m)
                </span>
              </p>
            </div>
            <button type="button" className={started ? "w-full min-h-[48px] bg-surface-container text-primary font-jakarta text-b-label-lg rounded-lg shadow-sm flex items-center justify-center gap-1 active:scale-[0.98] transition-all font-semibold" : "w-full min-h-[48px] bg-primary active:bg-primary-container text-on-primary font-jakarta text-b-label-lg rounded-lg shadow-sm flex items-center justify-center gap-1 active:scale-[0.98] transition-all font-semibold"} aria-pressed={started} onClick={() => setStarted(true)}><span className="material-symbols-outlined text-[20px]" aria-hidden="true">{started ? "check" : "play_circle"}</span><span>{started ? "Visit Started" : "Start visit"}</span></button>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <h3 className="text-b-title-md font-jakarta text-on-surface" style={{ color: "rgb(14, 154, 167)" }}>
                  Visit checklist
                </h3>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-primary/10 text-primary text-b-label-sm font-jakarta">{done.filter(Boolean).length} / {done.length} {"done"}</span>
            </div>
            <div className="flex flex-col gap-2 pt-1">
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[0]} onChange={(event) => setDone(done.map((value, index) => (index === 0 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Drinking water
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-b-label-sm font-jakarta flex-shrink-0">
                  Working
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[1]} onChange={(event) => setDone(done.map((value, index) => (index === 1 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Clean toilet
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-b-label-sm font-jakarta flex-shrink-0">
                  Working
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[2]} onChange={(event) => setDone(done.map((value, index) => (index === 2 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      {"Kitchen & food"}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-surface-container text-primary text-b-label-sm font-jakarta flex-shrink-0 font-semibold">
                  Cooking meal today
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-error-container/20 cursor-pointer active:bg-error-container/30 transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-error flex-shrink-0 cursor-pointer" type="checkbox" checked={done[3]} onChange={(event) => setDone(done.map((value, index) => (index === 3 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-b-title-sm font-jakarta text-error truncate">
                      {"Electricity & lights"}
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-error-container text-on-error-container text-b-label-sm font-jakarta flex-shrink-0">
                  Fault reported
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[4]} onChange={(event) => setDone(done.map((value, index) => (index === 4 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Weighing scale working
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-surface-container text-primary text-b-label-sm font-jakarta flex-shrink-0 font-semibold">
                  Checked today
                </span>
              </label>
              <label className="flex items-center justify-between p-3 rounded-lg bg-surface-container-low cursor-pointer active:bg-surface-container transition-colors min-h-[48px]">
                <div className="flex items-center gap-2 min-w-0 pr-2">
                  <input className="w-5 h-5 rounded accent-primary text-on-primary flex-shrink-0 cursor-pointer" type="checkbox" checked={done[5]} onChange={(event) => setDone(done.map((value, index) => (index === 5 ? event.target.checked : value)))} />
                  <div className="flex flex-col min-w-0">
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Children present
                    </span>
                  </div>
                </div>
                <span className="px-2.5 py-1 rounded-full bg-secondary-container/40 text-on-secondary-container text-b-label-sm font-jakarta flex-shrink-0 font-semibold">
                  24 of 28 children
                </span>
              </label>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm flex flex-col gap-3">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <h3 className="text-b-title-md font-jakarta text-on-surface" style={{ color: "rgb(14, 154, 167)" }}>
                  {"Photos & voice note"}
                </h3>
                <p className="text-b-body-sm font-jakarta text-on-surface-variant">
                  Saved with time and location
                </p>
              </div>
              <span className="material-symbols-outlined text-primary text-[20px]" aria-hidden="true">verified</span>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div className="flex flex-col gap-1.5">
                <div className="relative w-full aspect-square rounded-lg bg-surface-container overflow-hidden group">
                  <img className="w-full h-full object-cover" alt="" src="https://lh3.googleusercontent.com/aida-public/AB6AXuCHITMd7KsX21xEsOdUe1h_lwFYDfmY63tEDJOGI7b-D9pTuKBx5RsJjJOZTE268aa5COdaCS94f9P-kByYLCxMrgjw2rq4lAGRjPCRT99kK7U4PVOogrfS3v8ZhFlJzCFouKs8Ty8pftQdwhvkLCrCa_PLYbf4SIefGl0IPXkOs9WiGZx5cauqt8sxY50onxfUtK-DHkLQLHjEIbUkB-DHmmHzuFDGzq5_VnK4a7XV" onError={hideBroken} />
                  <div className="absolute inset-0 bg-gradient-to-t from-inverse-surface/80 via-transparent to-transparent flex flex-col justify-end p-2">
                    <span className="inline-flex items-center gap-1 text-[10px] text-inverse-on-surface font-semibold">
                      <span className="material-symbols-outlined text-[12px]" aria-hidden="true">location_on</span>
                      {" "}{"Saved"}
                    </span>
                  </div>
                </div>
                <span className="text-b-label-sm font-jakarta text-on-surface-variant text-center truncate">
                  Center building
                </span>
              </div>
              <div className="flex flex-col gap-1.5">
                <div className="relative w-full aspect-square rounded-lg bg-surface-container overflow-hidden group">
                  <img className="w-full h-full object-cover" alt="" src="https://lh3.googleusercontent.com/aida-public/AB6AXuC-Fafnem08JNl6tX7qiIDkJwPZgsKYD52zJMyq4mi7UY-596nzPBKoOYZBwiBHHk38j2pWwJ1EEyWJNfcncPFdbN7wWnNRwe6fjV8hL86tQ4n8eBnppbidTWJuDScNSsZ1umvQBHz8pQfxDEHiASBlBtpZMxzec06UYV1F--VWDpey0jM1h-DHvd_5SGbJH8JNoZGnD5RW27zTWphcNmHg2JAnobhz5yiPAG54dl9j" onError={hideBroken} />
                  <div className="absolute inset-0 bg-gradient-to-t from-inverse-surface/80 via-transparent to-transparent flex flex-col justify-end p-2">
                    <span className="inline-flex items-center gap-1 text-[10px] text-inverse-on-surface font-semibold">
                      <span className="material-symbols-outlined text-[12px]" aria-hidden="true">restaurant</span>
                      {" "}{"Saved"}
                    </span>
                  </div>
                </div>
                <span className="text-b-label-sm font-jakarta text-on-surface-variant text-center truncate">
                  Meal cooked
                </span>
              </div>
            </div>
            <PhotoButton className="w-full min-h-[48px] rounded-lg bg-surface-container text-primary font-jakarta text-b-label-lg active:bg-surface-container-high transition-all flex items-center justify-center gap-2"><span className="material-symbols-outlined text-[20px]" aria-hidden="true">add_a_photo</span><span>Take Geo Tagged Photo</span></PhotoButton>
            <div className="flex flex-col gap-1 pt-1">
              <span className="text-b-label-sm font-jakarta text-on-surface-variant uppercase tracking-wider" style={{ color: "rgb(14, 154, 167)" }}>
                {"Voice note & remarks"}
              </span>
              <div className="flex items-center gap-2 p-2.5 rounded-lg bg-surface-container-low">
                <button type="button" className="w-10 h-10 rounded-full bg-primary text-on-primary flex items-center justify-center flex-shrink-0 active:scale-95 transition-transform" aria-label="Play audio remarks" onClick={soon}>
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">play_arrow</span>
                </button>
                <div className="flex flex-col min-w-0 flex-1">
                  <div className="flex items-center justify-between">
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Voice note
                    </span>
                    <span className="text-b-label-sm font-jakarta text-on-surface-variant font-mono">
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
              <textarea className="w-full text-b-body-md font-jakarta p-3 rounded-lg bg-surface-container-low text-on-surface placeholder:text-on-surface-variant/60 focus:outline-none focus:bg-surface-container transition-colors resize-none" placeholder="Add any notes or observations here..." rows={2} aria-label="Voice note & remarks" />
            </div>
            <button type="button" className="w-full min-h-[48px] bg-primary active:bg-primary-container text-on-primary font-jakarta text-b-label-lg rounded-lg shadow-sm flex items-center justify-center gap-2 active:scale-[0.98] transition-all mt-1" onClick={notSaved}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">check_circle</span>
              <span>
                Save visit report
              </span>
            </button>
          </section>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest shadow-[0_-2px_8px_rgba(0,0,0,0.04)]">
        <div className="flex items-center justify-around h-16 px-1">
          <Link to="/home" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">cottage</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Home
            </span>
          </Link>
          <Link to="/field-visit" className="flex flex-col items-center justify-center min-w-[72px] h-12 transition-colors text-primary font-bold">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">checklist_rtl</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Visits
            </span>
          </Link>
          <Link to="/visit-logs" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">sync_saved_locally</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              {"Sync & Alerts"}
            </span>
          </Link>
          <Link to="/summary" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">monitoring</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Oversight
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function WatchPage() {
  const { soon, navigate } = useStitch();
  const [tab, setTab] = useState(0);
  const [filter, setFilter] = useState(0);
  return (
    <div className="font-jakarta mx-auto w-full max-w-[480px] flex min-h-screen flex-col bg-[#F6F7F9] text-[#1E293B]">
      <div className="sticky top-0 z-40 bg-[#0E9AA7]">
        <header className="text-white px-4 pt-4 pb-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <button type="button" className="touch-btn flex items-center justify-center" aria-label="Back" onClick={() => navigate("/home")}>
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" strokeWidth="2.5" viewBox="0 0 24 24">
                  <path d="M10.5 19.5L3 12m0 0l7.5-7.5M3 12h18" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </button>
              <h1 className="text-lg font-bold text-white tracking-tight">
                {"Monitoring & escalations"}
              </h1>
            </div>
            <LanguagePill className="bg-white/20 border border-white/30 rounded-full px-3 py-1.5 flex items-center gap-1.5 text-xs font-medium text-white touch-btn">
                <svg className="w-3.5 h-3.5 text-white" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                  <circle cx="12" cy="12" r="10" />
                  <line x1="2" x2="22" y1="12" y2="12" />
                  <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" />
                </svg>
                <span>
                  मराठी
                </span>

            </LanguagePill>
          </div>
        </header>
        <div className="bg-[#0B7F8A] px-4 py-1.5 flex items-center justify-between text-[11px] text-teal-100 border-t border-teal-600/40">
          <div className="flex items-center gap-1.5 font-medium">
            <span className="w-2 h-2 rounded-full bg-[#22C55E]" />
            <span>
              Live SLA Watch • Auto-Escalation Active
            </span>
          </div>
          <span className="text-teal-200">
            6 Pending
          </span>
        </div>
      </div>
      <main className="px-4 pt-3 space-y-4 flex-1 pb-4">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="bg-gray-200/80 p-1 rounded-xl flex items-center">
          <button type="button" className={tab === 0 ? "flex-1 bg-white text-[#0E9AA7] font-bold text-xs py-2 rounded-lg shadow-sm touch-btn" : "flex-1 text-slate-600 font-semibold text-xs py-2 rounded-lg touch-btn hover:text-slate-900"} aria-pressed={tab === 0} onClick={() => setTab(0)}>
            Escalation Inbox (6)
          </button>
          <button type="button" className={tab === 1 ? "flex-1 bg-white text-[#0E9AA7] font-bold text-xs py-2 rounded-lg shadow-sm touch-btn" : "flex-1 text-slate-600 font-semibold text-xs py-2 rounded-lg touch-btn hover:text-slate-900"} aria-pressed={tab === 1} onClick={() => setTab(1)}>
            Weekly Audit Summary
          </button>
        </div>
        {tab === 0 && (
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 hide-scrollbar">
          <button type="button" className={filter === 0 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-slate-700 text-xs font-medium whitespace-nowrap"} aria-pressed={filter === 0} onClick={() => setFilter(0)}>
            All (6)
          </button>
          <button type="button" className={filter === 1 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-rose-50 border border-rose-200 text-rose-700 text-xs font-bold whitespace-nowrap"} aria-pressed={filter === 1} onClick={() => setFilter(1)}>
            SLA At-Risk (2)
          </button>
          <button type="button" className={filter === 2 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-red-50 border border-red-300 text-red-800 text-xs font-bold whitespace-nowrap"} aria-pressed={filter === 2} onClick={() => setFilter(2)}>
            Breached (1)
          </button>
          <button type="button" className={filter === 3 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-slate-700 text-xs font-medium whitespace-nowrap"} aria-pressed={filter === 3} onClick={() => setFilter(3)}>
            SAM / Growth (2)
          </button>
          <button type="button" className={filter === 4 ? "touch-btn h-9 px-3 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-slate-700 text-xs font-medium whitespace-nowrap"} aria-pressed={filter === 4} onClick={() => setFilter(4)}>
            SNP / e-KYC (1)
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
                  <span className="text-xs font-bold text-slate-800 font-mono">
                    Case #PS-4092
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-700 text-[10px] font-bold">
                    SAM Critical
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Sector 4 • AWC Gadchiroli-01
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 font-bold text-[10px] flex items-center gap-1 shrink-0">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-500" />
                {" "}{"2h 10m left"}
              </span>
            </div>
            <div className="text-xs text-slate-700 bg-slate-50 p-2.5 rounded-lg border border-slate-100">
              <div className="font-medium">
                Child: Beneficiary #BF-8812 (Age: 2Y 4M)
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                Weight: 8.1 kg (-3 SD). NRC admission slip generated by AWW Sunita. MO confirmation pending.
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0B7F8A] text-white text-xs font-bold rounded-lg px-3" onClick={() => navigate("/inbox")}>
                Route to NRC / MO
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={soon}>
                Call Supervisor
              </button>
            </div>
          </div>
          )}
          {[0, 2].includes(filter) && (
          <div className="bg-white rounded-xl border-2 border-red-200 p-3.5 space-y-3 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-slate-800 font-mono">
                    Case #PS-4088
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-red-100 text-red-700 text-[10px] font-bold">
                    AWC Closed
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Sector 2 • AWC Dhanora Road-04
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-red-100 text-red-800 font-bold text-[10px] shrink-0">
                BREACHED (3d)
              </span>
            </div>
            <div className="text-xs text-slate-700 bg-red-50/50 p-2.5 rounded-lg border border-red-100">
              <div className="font-medium">
                Continuous Closure Alert: 3 Consecutive Days
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                No Hot Cooked Meal logged for 28 preschool children. Vacant center mapping issue.
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0B7F8A] text-white text-xs font-bold rounded-lg px-3" onClick={() => navigate("/staff")}>
                Assign Relief Worker
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={soon}>
                Issue Notice
              </button>
            </div>
          </div>
          )}
          {[0, 1, 4].includes(filter) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-slate-800 font-mono">
                    Case #PS-4075
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-[10px] font-bold">
                    THR Biometric
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Sector 1 • AWC Porla-02
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 font-bold text-[10px] shrink-0">
                18h left
              </span>
            </div>
            <div className="text-xs text-slate-700 bg-slate-50 p-2.5 rounded-lg border border-slate-100">
              <div className="font-medium">
                Ration Take-Home: 14 Packets Pending OTP / FRS
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                Offline ration distribution slip uploaded. Manual supervisor override requested.
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0B7F8A] text-white text-xs font-bold rounded-lg px-3" onClick={soon}>
                Approve Override
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={() => navigate("/ration-report")}>
                Inspect Register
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
              WEEKLY AUDIT SUMMARY
            </div>
            <span className="text-[11px] font-semibold text-slate-500">
              Week 47 • Block Avg
            </span>
          </div>
          <div className="space-y-2.5">
            <div className="flex items-center justify-between text-xs py-1.5 border-b border-gray-100">
              <span className="text-slate-700 font-medium">
                {"AWC Opening & HCM (3-6Y)"}
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-[11px]">
                95.6% On Track
              </span>
            </div>
            <div className="flex items-center justify-between text-xs py-1.5 border-b border-gray-100">
              <span className="text-slate-700 font-medium">
                {"THR & FRS Aadhaar Verification"}
              </span>
              <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 font-bold text-[11px]">
                82.4% Verified
              </span>
            </div>
            <div className="flex items-center justify-between text-xs py-1.5 border-b border-gray-100">
              <span className="text-slate-700 font-medium">
                {"SAM/MAM & Stunting Weight Measure"}
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-100 text-emerald-800 font-bold text-[11px]">
                98.3% Completed
              </span>
            </div>
            <div className="flex items-center justify-between text-xs py-1.5">
              <span className="text-slate-700 font-medium">
                Home Visits (ANC / PNC / Low Birth)
              </span>
              <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 font-bold text-[11px]">
                82.1% SLA Watch
              </span>
            </div>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full bg-white border-t border-gray-200 h-[56px] flex items-center justify-around z-50">
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-slate-500 hover:text-slate-700 text-[10px] touch-btn" onClick={() => navigate("/home")}>
          <svg className="w-5 h-5 mb-0.5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>
            Home
          </span>
        </button>
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-[#0E9AA7] font-semibold text-[10px] touch-btn" onClick={() => navigate("/watch")}>
          <div className="relative">
            <svg className="w-5 h-5 mb-0.5" fill="currentColor" viewBox="0 0 20 20">
              <path clipRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" fillRule="evenodd" />
            </svg>
            <span className="absolute -top-1 -right-2 bg-rose-500 text-white text-[8px] font-bold px-1 rounded-full">
              6
            </span>
          </div>
          <span>
            Escalations
          </span>
        </button>
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-slate-500 hover:text-slate-700 text-[10px] touch-btn" onClick={() => navigate("/upload")}>
          <svg className="w-5 h-5 mb-0.5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>
            Ingestion
          </span>
        </button>
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-slate-500 hover:text-slate-700 text-[10px] touch-btn" onClick={() => navigate("/rewards")}>
          <svg className="w-5 h-5 mb-0.5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path d="M4 6h16M4 12h16M4 18h7" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          <span>
            More
          </span>
        </button>
      </nav>
    </div>
  );
}

export function IncentivesPage() {
  const { notSaved, navigate } = useStitch();
  const [picked, setPicked] = useState([true, true, false]);
  const [modes, setModes] = useState([true, true, false]);
  const [paused, setPaused] = useState(false);
  return (
    <div className="font-jakarta mx-auto w-full max-w-[480px] bg-surface text-on-surface antialiased flex flex-col min-h-screen">
      <header className="sticky top-0 w-full z-50 pt-safe bg-primary shadow-[0_1px_8px_rgba(0,0,0,0.06)]">
        <div className="h-16 px-4 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 min-w-0 flex-1">
            <div className="flex flex-col min-w-0 flex-1">
              <div className="flex items-center gap-1">
                <h1 className="text-b-title-md font-jakarta text-on-primary truncate tracking-tight">
                  Home Incentives
                </h1>
                <span className="relative flex h-2 w-2 flex-shrink-0">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary-fixed opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-secondary-fixed" />
                </span>
              </div>
              <p className="text-b-body-sm font-jakarta text-on-primary/80 truncate">
                पोषण सेतू • CDPO / DPO Oversight
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1 flex-shrink-0">
            <LanguagePill className="min-h-[48px] px-1 flex items-center justify-center">
                <div className="flex items-center rounded-full bg-on-primary/20 p-0.5 text-on-primary">
                  <span className="px-2 py-0.5 rounded-full bg-surface-container-lowest text-primary text-b-label-sm font-jakarta shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
                    EN
                  </span>
                  <span className="px-2 py-0.5 text-on-primary/90 text-b-label-sm font-jakarta">
                    MR
                  </span>
                </div>

            </LanguagePill>
            <button type="button" className="w-12 h-12 flex items-center justify-center text-on-primary rounded-full hover:bg-on-primary/10 active:scale-95 transition-all" aria-label="Sync Data" onClick={() => navigate("/visit-logs")}>
              <span className="material-symbols-outlined text-[22px]" aria-hidden="true">sync</span>
            </button>
            <div className="w-8 h-8 rounded-full bg-primary-container flex items-center justify-center flex-shrink-0 shadow-[0_1px_3px_rgba(0,0,0,0.05)]">
              <span className="material-symbols-outlined text-on-primary text-[18px]" aria-hidden="true">person</span>
            </div>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full pb-6 space-y-4">
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm">
            <div className="flex items-center gap-1 mb-3">
              <span className="w-1.5 h-4 bg-primary rounded-full" />
              <h2 className="text-b-title-sm font-jakarta text-on-surface uppercase tracking-wider">
                AWW PERFORMANCE INCENTIVES (PLI) • AUG CYCLE
              </h2>
            </div>
            <div className="bg-secondary-container/20 rounded-lg p-3 mb-4 flex items-start gap-2">
              <span className="material-symbols-outlined text-primary text-[20px] flex-shrink-0 mt-0.5" aria-hidden="true">policy</span>
              <p className="text-b-body-sm font-jakarta text-on-surface-variant leading-relaxed">
                {"≥80% Growth Measured & ≥60% Home Visits completed for full ₹500/month incentive."}
              </p>
            </div>
            <div className="space-y-3">
              <div className="p-3 rounded-lg bg-surface-container-low transition-all">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-1 mb-1">
                      <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                        Sunita M. Meshram
                      </span>
                      <span className="text-b-label-sm font-jakarta text-on-surface-variant shrink-0">
                        (Gadchiroli-01)
                      </span>
                    </div>
                    <p className="text-b-body-sm font-jakarta text-on-surface-variant">
                      {"Growth"}{" "}
                      <span className="font-semibold text-on-surface">
                        98%
                      </span>
                      {" "}{"• Visits"}{" "}
                      <span className="font-semibold text-on-surface">
                        88%
                      </span>
                      {" "}{"(42/48)"}
                    </p>
                    <div className="mt-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-b-label-sm font-jakarta bg-secondary-fixed text-on-secondary-fixed">
                        Eligible (₹500)
                      </span>
                    </div>
                  </div>
                  <label className="min-w-[48px] min-h-[48px] flex items-center justify-center cursor-pointer -mr-2">
                    <input className="sr-only peer" type="checkbox" aria-label="Sunita M. Meshram" checked={picked[0]} onChange={(event) => setPicked(picked.map((value, index) => (index === 0 ? event.target.checked : value)))} />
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
                      <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                        Savita K. Atram
                      </span>
                      <span className="text-b-label-sm font-jakarta text-on-surface-variant shrink-0">
                        (Navegaon-03)
                      </span>
                    </div>
                    <p className="text-b-body-sm font-jakarta text-on-surface-variant">
                      {"Growth"}{" "}
                      <span className="font-semibold text-on-surface">
                        84%
                      </span>
                      {" "}{"• Visits"}{" "}
                      <span className="font-semibold text-on-surface">
                        72%
                      </span>
                      {" "}{"(36/50)"}
                    </p>
                    <div className="mt-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-b-label-sm font-jakarta bg-secondary-fixed text-on-secondary-fixed">
                        Eligible (₹500)
                      </span>
                    </div>
                  </div>
                  <label className="min-w-[48px] min-h-[48px] flex items-center justify-center cursor-pointer -mr-2">
                    <input className="sr-only peer" type="checkbox" aria-label="Savita K. Atram" checked={picked[1]} onChange={(event) => setPicked(picked.map((value, index) => (index === 1 ? event.target.checked : value)))} />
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
                      <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                        Meena G. Kumre
                      </span>
                      <span className="text-b-label-sm font-jakarta text-on-surface-variant shrink-0">
                        (Dhanora-02)
                      </span>
                    </div>
                    <p className="text-b-body-sm font-jakarta text-on-surface-variant">
                      {"Growth"}{" "}
                      <span className="font-semibold text-error">
                        71%
                      </span>
                      {" "}{"(Below 80%) • Visits 64%"}
                    </p>
                    <div className="mt-2">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-b-label-sm font-jakarta bg-error-container text-on-error-container">
                        Below Target (Pending)
                      </span>
                    </div>
                  </div>
                  <label className="min-w-[48px] min-h-[48px] flex items-center justify-center cursor-pointer -mr-2">
                    <input className="sr-only peer" type="checkbox" aria-label="Meena G. Kumre" checked={picked[2]} onChange={(event) => setPicked(picked.map((value, index) => (index === 2 ? event.target.checked : value)))} />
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
              <button type="button" className="w-full min-h-[48px] bg-primary active:bg-primary-container text-on-primary rounded-lg text-b-label-lg font-jakarta flex items-center justify-center gap-2 shadow-md transition-all active:scale-[0.98]" disabled={!picked.some(Boolean)} onClick={notSaved}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified</span>
                <span>{"Approve Selected Incentives"} ({picked.filter(Boolean).length}/3)</span>
              </button>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm">
            <div className="flex items-center gap-1 mb-3">
              <span className="w-1.5 h-4 bg-[#006195] rounded-full" />
              <h2 className="text-b-title-sm font-jakarta text-on-surface uppercase tracking-wider">
                {"CAP & INTER-DEPARTMENTAL CONVERGENCE"}
              </h2>
            </div>
            <div className="space-y-2">
              <div className="p-3 rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="text-b-title-sm font-jakarta text-on-surface">
                    RCH / U-WIN Portal
                  </div>
                  <div className="text-b-body-sm font-jakarta text-on-surface-variant truncate">
                    Health Linkage • 91.4% ANC/PNC Synced
                  </div>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-b-label-sm font-jakarta bg-secondary-fixed text-on-secondary-fixed shrink-0">
                  Active Synced
                </span>
              </div>
              <div className="p-3 rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="text-b-title-sm font-jakarta text-on-surface">
                    AYUSH CAP Targets
                  </div>
                  <div className="text-b-body-sm font-jakarta text-on-surface-variant truncate">
                    Poshan Vatika Kitchen Gardens
                  </div>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-b-label-sm font-jakarta bg-secondary-fixed text-on-secondary-fixed shrink-0">
                  104 AWCs
                </span>
              </div>
              <div className="p-3 rounded-lg bg-surface-container-low flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0">
                  <div className="text-b-title-sm font-jakarta text-on-surface">
                    Gram Panchayat VHSND
                  </div>
                  <div className="text-b-body-sm font-jakarta text-on-surface-variant truncate">
                    94 sessions completed this month
                  </div>
                </div>
                <span className="inline-flex items-center px-2.5 py-1 rounded-full text-b-label-sm font-jakarta bg-secondary-fixed text-on-secondary-fixed shrink-0">
                  98.2%
                </span>
              </div>
            </div>
          </section>
          <section className="bg-surface-container-lowest rounded-xl p-4 shadow-sm">
            <div className="flex items-center gap-1 mb-3">
              <span className="w-1.5 h-4 bg-error rounded-full" />
              <h2 className="text-b-title-sm font-jakarta text-on-surface uppercase tracking-wider">
                {"PILOT SAFETY & FALLBACK CONTROLS"}
              </h2>
            </div>
            <div className="space-y-1">
              <div className="min-h-[56px] py-1 flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0 pr-1">
                  <div className="text-b-title-sm font-jakarta text-on-surface">
                    Express Lane Shadow Mode
                  </div>
                  <div className="text-b-body-sm font-jakarta text-on-surface-variant line-clamp-2">
                    Urgent NRC cases immediate triage without waiting for batch sync
                  </div>
                </div>
                <button type="button" className={"w-12 h-7 rounded-full relative p-0.5 shrink-0 transition-colors " + (modes[0] ? "bg-primary" : "bg-surface-variant")} aria-label="Toggle Express Lane" role="switch" aria-checked={modes[0]} onClick={() => setModes(modes.map((value, index) => (index === 0 ? !value : value)))}>
                  <span className={"block w-6 h-6 rounded-full bg-surface-container-lowest shadow-sm transition-transform " + (modes[0] ? "translate-x-5" : "translate-x-0")} />
                </button>
              </div>
              <div className="h-px bg-surface-container-high w-full" />
              <div className="min-h-[56px] py-1 flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0 pr-1">
                  <div className="text-b-title-sm font-jakarta text-on-surface">
                    Batch-Triage Mode
                  </div>
                  <div className="text-b-body-sm font-jakarta text-on-surface-variant line-clamp-2">
                    Groups low-priority e-KYC anomalies into single daily review
                  </div>
                </div>
                <button type="button" className={"w-12 h-7 rounded-full relative p-0.5 shrink-0 transition-colors " + (modes[1] ? "bg-primary" : "bg-surface-variant")} aria-label="Toggle Batch Triage" role="switch" aria-checked={modes[1]} onClick={() => setModes(modes.map((value, index) => (index === 1 ? !value : value)))}>
                  <span className={"block w-6 h-6 rounded-full bg-surface-container-lowest shadow-sm transition-transform " + (modes[1] ? "translate-x-5" : "translate-x-0")} />
                </button>
              </div>
              <div className="h-px bg-surface-container-high w-full" />
              <div className="min-h-[56px] py-1 flex items-center justify-between gap-2">
                <div className="flex-1 min-w-0 pr-1">
                  <div className="text-b-title-sm font-jakarta text-on-surface">
                    Strict Ingestion Check
                  </div>
                  <div className="text-b-body-sm font-jakarta text-on-surface-variant line-clamp-2">
                    {"Blocks upload batch if >5% Aadhaar/FRS mismatch occurs"}
                  </div>
                </div>
                <button type="button" className={"w-12 h-7 rounded-full relative p-0.5 shrink-0 transition-colors " + (modes[2] ? "bg-primary" : "bg-surface-variant")} aria-label="Toggle Strict Check" role="switch" aria-checked={modes[2]} onClick={() => setModes(modes.map((value, index) => (index === 2 ? !value : value)))}>
                  <span className={"block w-6 h-6 rounded-full bg-surface-container-lowest shadow-sm transition-transform " + (modes[2] ? "translate-x-5" : "translate-x-0")} />
                </button>
              </div>
            </div>
            <div className="mt-4 pt-1">
              <button type="button" className={"w-full min-h-[48px] rounded-lg text-b-label-lg font-jakarta flex items-center justify-center gap-2 transition-all active:scale-[0.98] " + (paused ? "bg-error text-on-error" : "bg-error-container text-on-error-container")} aria-pressed={paused} onClick={() => setPaused(!paused)}><span className="material-symbols-outlined text-[20px]" aria-hidden="true">{paused ? "play_circle" : "pause_circle"}</span><span>{paused ? "Resume Pilot Auto-Routing" : "Pause Pilot Auto-Routing"}</span></button>
            </div>
          </section>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest shadow-[0_-2px_8px_rgba(0,0,0,0.04)]">
        <div className="flex items-center justify-around h-16 px-1">
          <Link to="/home" className="flex flex-col items-center justify-center min-w-[72px] h-12 transition-colors text-primary font-bold">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">cottage</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Home
            </span>
          </Link>
          <Link to="/field-visit" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">checklist_rtl</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Visits
            </span>
          </Link>
          <Link to="/visit-logs" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">sync_saved_locally</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              {"Sync & Alerts"}
            </span>
          </Link>
          <Link to="/summary" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">monitoring</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Oversight
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function VisitLogsPage() {
  const { soon, navigate } = useStitch();
  return (
    <div className="font-jakarta mx-auto w-full max-w-[480px] bg-surface text-on-surface antialiased flex flex-col min-h-screen">
      <header className="sticky top-0 w-full z-50 pt-safe" style={{ backgroundColor: "#0E9AA7" }}>
        <div className="h-16 px-4 flex items-center justify-between" style={{ backgroundColor: "rgb(14, 154, 167)" }}>
          <div className="flex items-center gap-3 min-w-0">
            <button type="button" className="w-10 h-10 flex items-center justify-center text-white rounded-full hover:bg-white/10 active:scale-95 transition-all flex-shrink-0" aria-label="Go Back" onClick={() => navigate("/home")}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="text-lg font-bold text-white tracking-tight truncate">
              {"Sync & visit logs"}
            </h1>
          </div>
          <div className="flex items-center flex-shrink-0">
            <LanguagePill className="bg-white/20 hover:bg-white/30 border border-white/30 rounded-full px-3 py-1.5 flex items-center gap-1.5 text-xs font-medium text-white transition-colors">
                <span className="material-symbols-outlined text-[16px]" aria-hidden="true">language</span>
                <span>
                  मराठी
                </span>

            </LanguagePill>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full space-y-4">
          <div className="flex flex-col rounded-xl shadow-sm p-4 bg-surface-container-lowest border border-outline-variant/30 text-on-surface">
            <div className="flex items-start justify-between gap-1">
              <div className="flex items-center gap-1">
                <div className="w-10 h-10 rounded-xl bg-secondary-container/40 flex items-center justify-center text-primary">
                  <span className="material-symbols-outlined text-[24px]" aria-hidden="true">save</span>
                </div>
                <div className="flex flex-col">
                  <h2 className="text-b-title-md font-jakarta text-primary font-bold leading-snug" style={{ color: "#0E9AA7" }}>
                    Saved on this phone
                  </h2>
                  <p className="text-b-body-sm font-jakarta text-on-surface-variant">
                    All data stays safe until you send
                  </p>
                </div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-secondary-container/50 text-on-secondary-container border border-outline-variant/40 text-b-label-sm font-jakarta font-semibold">
                Offline Mode
              </span>
            </div>
            <div className="mt-3 flex items-center justify-between bg-surface-container-low rounded-lg px-3 py-3 border border-outline-variant/20">
              <div className="flex items-center gap-2">
                <span className="w-2.5 h-2.5 rounded-full bg-amber-500 animate-pulse" />
                <span className="text-b-label-md font-jakarta text-on-surface font-semibold">
                  4 reports waiting to send
                </span>
              </div>
              <span className="material-symbols-outlined text-on-surface-variant text-[20px]" aria-hidden="true">pending_actions</span>
            </div>
            <div className="mt-3 space-y-1">
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex items-center gap-1 min-w-0 pr-2">
                  <span className="material-symbols-outlined text-primary text-[20px] shrink-0" aria-hidden="true">assignment</span>
                  <span className="text-b-title-sm font-jakarta text-on-surface truncate font-medium">
                    Center Navegaon-02 Inspection
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-surface-container-high text-on-surface-variant text-b-label-sm font-jakarta font-medium">
                  Waiting
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex items-center gap-1 min-w-0 pr-2">
                  <span className="material-symbols-outlined text-primary text-[20px] shrink-0" aria-hidden="true">monitor_weight</span>
                  <span className="text-b-title-sm font-jakarta text-on-surface truncate font-medium">
                    Gadchiroli-01 Weighing Log
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-surface-container-high text-on-surface-variant text-b-label-sm font-jakarta font-medium">
                  Waiting
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex items-center gap-1 min-w-0 pr-2">
                  <span className="material-symbols-outlined text-primary text-[20px] shrink-0" aria-hidden="true">child_care</span>
                  <span className="text-b-title-sm font-jakarta text-on-surface truncate font-medium">
                    Child Health Check #4092
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-b-label-sm font-jakarta font-bold">
                  Ready
                </span>
              </div>
            </div>
            <button type="button" className="mt-3 w-full min-h-[48px] px-3 rounded-lg active:scale-[0.98] font-jakarta text-b-label-lg flex items-center justify-center gap-1 shadow-sm transition-all text-white font-bold" style={{ backgroundColor: "#0E9AA7" }} onClick={soon}>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">cloud_upload</span>
              <span>
                Send saved reports now
              </span>
            </button>
          </div>
          <div className="flex flex-col bg-surface-container-lowest rounded-xl shadow-sm p-4">
            <div className="flex items-center justify-between">
              <div className="flex flex-col">
                <p className="text-b-label-sm font-jakarta tracking-wider text-primary uppercase" style={{ color: "rgb(14, 154, 167)" }}>
                  Monthly center visits
                </p>
                <h2 className="text-b-title-md font-jakarta text-on-surface mt-0.5" style={{ color: "rgb(14, 154, 167)" }}>
                  Gadchiroli Sector 4
                </h2>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-b-label-sm font-jakarta font-semibold">
                Target: 20 Centers
              </span>
            </div>
            <div className="mt-3 p-2 rounded-lg bg-surface-container-low flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <span className="text-b-body-md font-jakarta text-on-surface font-semibold">
                  16 of 20 centers visited
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-b-label-sm font-jakarta">
                  On track
                </span>
              </div>
              <div className="w-full h-2.5 bg-surface-container-high rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: "80%", backgroundColor: "#0B7F8A" }} />
              </div>
              <p className="text-b-body-sm font-jakarta text-on-surface-variant flex items-center gap-1">
                <span className="material-symbols-outlined text-[16px] text-primary" aria-hidden="true">event</span>
                9 days left in this month
              </p>
            </div>
            <div className="mt-3 flex flex-col space-y-1">
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex flex-col min-w-0 pr-2">
                  <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                    Anita G.
                  </span>
                  <span className="text-b-body-sm font-jakarta text-on-surface-variant">
                    16 visits done (80%)
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-b-label-sm font-jakarta">
                  On track
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex flex-col min-w-0 pr-2">
                  <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                    Rekha M.
                  </span>
                  <span className="text-b-body-sm font-jakarta text-on-surface-variant">
                    11 visits done (55%)
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 text-b-label-sm font-jakarta">
                  Needs 9 more
                </span>
              </div>
              <div className="flex items-center justify-between p-2 rounded-lg bg-surface-container-low">
                <div className="flex flex-col min-w-0 pr-2">
                  <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                    Sarita U.
                  </span>
                  <span className="text-b-body-sm font-jakarta text-on-surface-variant">
                    18 visits done (90%)
                  </span>
                </div>
                <span className="shrink-0 px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 text-b-label-sm font-jakarta">
                  On track
                </span>
              </div>
            </div>
            <button type="button" className="w-full text-left mt-3 flex items-center justify-between p-2 rounded-lg bg-surface-container text-primary hover:bg-surface-container-high transition-colors min-h-[48px]" onClick={soon}>
              <div className="flex items-center gap-1">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">checklist</span>
                <span className="text-b-label-lg font-jakarta text-primary">
                  View detailed visit notes
                </span>
              </div>
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">chevron_right</span>
            </button>
          </div>
          <div className="flex flex-col bg-surface-container-lowest rounded-xl shadow-sm p-4 mb-2">
            <div className="flex items-center justify-between mb-2">
              <div className="flex flex-col">
                <p className="text-b-label-sm font-jakarta tracking-wider text-error uppercase" style={{ color: "rgb(14, 154, 167)" }}>
                  Action Needed
                </p>
                <h2 className="text-b-title-md font-jakarta text-on-surface" style={{ color: "rgb(14, 154, 167)" }}>
                  {"Quality & Notice Alerts"}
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
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Weighing scale issue at AWC-101
                    </span>
                  </div>
                  <span className="shrink-0 px-2 py-0.5 rounded-full bg-red-100 text-red-800 text-b-label-sm font-jakarta">
                    Needs Repair
                  </span>
                </div>
                <p className="text-b-body-sm font-jakarta text-on-surface-variant pl-6">
                  Readings vary unexpectedly. Please test calibration or request replacement.
                </p>
              </div>
              <div className="flex flex-col p-2 rounded-lg bg-amber-500/10 space-y-1">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="material-symbols-outlined text-amber-700 text-[18px] shrink-0" aria-hidden="true">receipt_long</span>
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Verify food delivery receipt
                    </span>
                  </div>
                  <span className="shrink-0 px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-b-label-sm font-jakarta">
                    Verify slip
                  </span>
                </div>
                <p className="text-b-body-sm font-jakarta text-on-surface-variant pl-6">
                  14 Take-Home Ration packets need quick receipt sign-off.
                </p>
              </div>
              <div className="flex flex-col p-2 rounded-lg bg-red-100/50 space-y-1">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="material-symbols-outlined text-error text-[18px] shrink-0" aria-hidden="true">medical_services</span>
                    <span className="text-b-title-sm font-jakarta text-on-surface truncate">
                      Doctor check needed for Case #4092
                    </span>
                  </div>
                  <span className="shrink-0 px-2 py-0.5 rounded-full bg-red-100 text-red-800 text-b-label-sm font-jakarta">
                    Urgent
                  </span>
                </div>
                <p className="text-b-body-sm font-jakarta text-on-surface-variant pl-6">
                  Severe nutrition re-measurement pending supervisor countersign.
                </p>
              </div>
            </div>
            <div className="mt-3 pt-1 flex items-center justify-between text-b-body-sm font-jakarta text-on-surface-variant">
              <span className="flex items-center gap-1">
                <span className="material-symbols-outlined text-[16px] text-tertiary" aria-hidden="true">verified_user</span>
                Child identities kept protected
              </span>
              <span className="font-jakarta text-tertiary">
                PoshanSetu Verified
              </span>
            </div>
          </div>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest shadow-[0_-2px_8px_rgba(0,0,0,0.04)]">
        <div className="flex items-center justify-around h-16 px-1">
          <Link to="/home" className="flex flex-col items-center justify-center min-w-[72px] min-h-[48px] text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">cottage</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Home
            </span>
          </Link>
          <Link to="/inbox" className="flex flex-col items-center justify-center min-w-[72px] min-h-[48px] text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">folder_shared</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Cases
            </span>
          </Link>
          <Link to="/stock" className="flex flex-col items-center justify-center min-w-[72px] min-h-[48px] text-on-surface-variant hover:text-primary transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">inventory_2</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Stock
            </span>
          </Link>
          <Link to="/field-visit" className="flex flex-col items-center justify-center min-w-[72px] min-h-[48px] transition-colors text-primary font-bold">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">checklist_rtl</span>
            <span className="text-b-label-sm font-jakarta mt-0.5">
              Visits
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function OversightPage() {
  const { soon, navigate } = useStitch();
  return (
    <div className="font-jakarta mx-auto w-full max-w-[480px] bg-surface text-on-surface antialiased flex flex-col min-h-screen">
      <header className="sticky top-0 w-full z-50 pt-safe bg-[#0E9AA7]">
        <div className="h-16 px-4 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 min-w-0">
            <button type="button" className="w-10 h-10 flex items-center justify-center text-white rounded-full hover:bg-white/10 active:scale-95 transition-all" aria-label="Go back" onClick={() => navigate("/home")}>
              <span className="material-symbols-outlined text-[24px]" aria-hidden="true">arrow_back</span>
            </button>
            <h1 className="text-lg font-bold text-white leading-tight truncate">
              Oversight summary
            </h1>
          </div>
          <div className="flex items-center flex-shrink-0">
            <LanguagePill className="bg-white/20 border border-white/30 rounded-full px-3 py-1.5 flex items-center gap-1.5 text-xs font-medium text-white hover:bg-white/30 transition-all">
                <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <circle cx="12" cy="12" r="10" strokeWidth="2" />
                  <path d="M2 12h20M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z" strokeWidth="2" />
                </svg>
                <span>
                  मराठी
                </span>

            </LanguagePill>
          </div>
        </div>
      </header>
      <main className="flex flex-col relative w-full flex-1 px-4 pt-0 pb-8 bg-surface">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="flex flex-col w-full mx-auto gap-4 pb-6">
          <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 bg-teal-50 text-teal-800">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified_user</span>
              </div>
              <div className="flex flex-col min-w-0">
                <span className="text-[13px] font-bold text-gray-900">
                  {"Private & Protected"}
                </span>
                <span className="text-[12px] text-gray-600 truncate font-normal">
                  Names kept safe • ICDS Maharashtra
                </span>
              </div>
            </div>
            <span className="bg-emerald-50 text-emerald-800 border border-emerald-100 px-2.5 py-1 rounded-full text-[11px] font-bold whitespace-nowrap flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-700" />
              Active
            </span>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-[13px] text-gray-600 font-medium">
                  Urgent cases
                </span>
                <span className="p-1 rounded-lg bg-red-50 text-red-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">warning</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-[24px] font-bold text-gray-900">
                  6
                </span>
                <span className="bg-red-100 text-red-800 px-2 py-0.5 rounded-full text-[11px] font-bold">
                  Needs action
                </span>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-[13px] text-gray-600 font-medium">
                  Overdue cases
                </span>
                <span className="p-1 rounded-lg bg-amber-50 text-amber-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">schedule</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-[24px] font-bold text-amber-700">
                  1
                </span>
                <span className="bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full text-[11px] font-bold">
                  Over 48h
                </span>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-[13px] text-gray-600 font-medium">
                  Children needing care
                </span>
                <span className="p-1 rounded-lg bg-orange-50 text-orange-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">favorite</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-[24px] font-bold text-gray-900">
                  118
                </span>
                <span className="bg-red-50 text-red-700 px-2 py-0.5 rounded-full text-[11px] font-bold">
                  24 severe
                </span>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col justify-between min-h-[100px]">
              <div className="flex items-start justify-between">
                <span className="text-[13px] text-gray-600 font-medium">
                  Centers visited
                </span>
                <span className="p-1 rounded-lg bg-emerald-50 text-emerald-700">
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">check_circle</span>
                </span>
              </div>
              <div className="mt-2 flex items-baseline justify-between">
                <span className="text-[24px] font-bold text-emerald-700">
                  92%
                </span>
                <span className="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full text-[11px] font-bold">
                  On track
                </span>
              </div>
            </div>
          </div>
          <section className="flex flex-col gap-3 mt-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-4 rounded-full" style={{ backgroundColor: "#0E9AA7" }} />
                <h2 className="text-[15px] font-bold text-gray-900 uppercase tracking-wide" style={{ color: "rgb(14, 154, 167)" }}>
                  Urgent cases to review
                </h2>
              </div>
              <span className="text-[12px] bg-red-100 text-red-800 px-2.5 py-0.5 rounded-full font-bold">
                2 pending
              </span>
            </div>
            <div className="bg-white rounded-xl p-4 border border-[#E5E7EB] shadow-sm flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex flex-col">
                  <div className="flex items-center gap-2">
                    <span className="text-[15px] font-bold text-gray-900" style={{ color: "rgb(14, 154, 167)" }}>
                      Case #PS-4092
                    </span>
                    <span className="bg-teal-50 text-teal-800 text-[11px] px-2 py-0.5 rounded font-bold">
                      Block A
                    </span>
                  </div>
                  <span className="text-[12px] text-gray-600 mt-0.5">
                    Center 01 • Age 2y 4m • Worker: M. Patil
                  </span>
                </div>
                <span className="bg-amber-100 text-amber-800 px-2.5 py-1 rounded-full text-[11px] font-bold flex items-center gap-1 flex-shrink-0">
                  <span className="material-symbols-outlined text-[13px]" aria-hidden="true">alarm</span>
                  {" "}{"2h left"}
                </span>
              </div>
              <div className="bg-red-50 border border-red-100 rounded-lg p-3 flex items-start gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-red-600 flex-shrink-0 mt-0.5" aria-hidden="true">priority_high</span>
                <div className="flex flex-col">
                  <span className="text-[12px] font-bold text-red-700">
                    Severe weight loss detected
                  </span>
                  <span className="text-[12px] text-red-800 leading-tight mt-0.5">
                    Immediate medical care and specialized feeding recommended today.
                  </span>
                </div>
              </div>
              <button type="button" className="w-full min-h-[48px] rounded-lg text-white font-bold text-[14px] flex items-center justify-center gap-2 active:scale-95 transition-all shadow-sm" style={{ backgroundColor: "rgb(14, 154, 167)" }} onClick={() => navigate("/inbox")}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">local_hospital</span>
                <span>
                  Send to hospital
                </span>
              </button>
            </div>
            <div className="bg-white rounded-xl p-4 border border-[#E5E7EB] shadow-sm flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <div className="flex flex-col">
                  <div className="flex items-center gap-2">
                    <span className="text-[15px] font-bold text-gray-900" style={{ color: "rgb(14, 154, 167)" }}>
                      Case #PS-4088
                    </span>
                    <span className="bg-teal-50 text-teal-800 text-[11px] px-2 py-0.5 rounded font-bold">
                      Block B
                    </span>
                  </div>
                  <span className="text-[12px] text-gray-600 mt-0.5">
                    Dhanora Center • Closed for 3 days
                  </span>
                </div>
                <span className="bg-red-100 text-red-700 px-2.5 py-1 rounded-full text-[11px] font-bold flex items-center gap-1 flex-shrink-0">
                  <span className="material-symbols-outlined text-[13px]" aria-hidden="true">error</span>
                  {" "}{"Overdue"}
                </span>
              </div>
              <div className="bg-amber-50 border border-amber-100 rounded-lg p-3 flex items-start gap-2.5">
                <span className="material-symbols-outlined text-[18px] text-amber-700 flex-shrink-0 mt-0.5" aria-hidden="true">door_front</span>
                <div className="flex flex-col">
                  <span className="text-[12px] font-bold text-amber-800">
                    Center temporarily closed
                  </span>
                  <span className="text-[12px] text-amber-900 leading-tight mt-0.5">
                    {"Morning meals & weighing stopped. Relief worker needed immediately."}
                  </span>
                </div>
              </div>
              <button type="button" className="w-full min-h-[48px] rounded-lg bg-gray-900 text-white font-bold text-[14px] flex items-center justify-center gap-2 active:scale-95 transition-all shadow-sm" onClick={() => navigate("/staff")}>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">person_add</span>
                <span>
                  Assign relief worker
                </span>
              </button>
            </div>
          </section>
          <section className="flex flex-col gap-3 mt-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-4 bg-gray-600 rounded-full" style={{ backgroundColor: "rgb(14, 154, 167)" }} />
                <h2 className="text-[15px] font-bold text-gray-900 uppercase tracking-wide" style={{ color: "rgb(14, 154, 167)" }}>
                  {"Area centers & stock"}
                </h2>
              </div>
              <span className="text-[12px] bg-gray-100 text-gray-700 px-2.5 py-0.5 rounded-full font-bold">
                Gadchiroli
              </span>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[14px] font-bold text-gray-900">
                    Gadchiroli Block
                  </span>
                  <span className="text-[12px] text-gray-600 ml-1.5">
                    113 Centers
                  </span>
                </div>
                <span className="bg-emerald-100 text-emerald-800 px-2.5 py-0.5 rounded-full text-[11px] font-bold">
                  Looks good
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-[12px]">
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-gray-600">
                    Children recovering
                  </span>
                  <span className="text-[14px] font-bold text-gray-900 mt-0.5">
                    24 children
                  </span>
                </div>
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-gray-600">
                    Supplies
                  </span>
                  <span className="text-[14px] font-bold text-emerald-700 mt-0.5">
                    Stock full
                  </span>
                </div>
              </div>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-[#E5E7EB] shadow-sm flex flex-col gap-2.5">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[14px] font-bold text-gray-900">
                    Dhanora Block
                  </span>
                  <span className="text-[12px] text-gray-600 ml-1.5">
                    86 Centers
                  </span>
                </div>
                <span className="bg-amber-100 text-amber-800 px-2.5 py-0.5 rounded-full text-[11px] font-bold">
                  Check stock
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-[12px]">
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-gray-600">
                    Children recovering
                  </span>
                  <span className="text-[14px] font-bold text-teal-700 mt-0.5">
                    {"< 5 (Protected)"}
                  </span>
                </div>
                <div className="bg-gray-50 rounded-lg p-2.5 flex flex-col">
                  <span className="text-gray-600">
                    Supplies
                  </span>
                  <span className="text-[14px] font-bold text-amber-800 mt-0.5">
                    Iron syrup low
                  </span>
                </div>
              </div>
            </div>
          </section>
          <section className="flex flex-col gap-3 mt-1">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-1.5 h-4 bg-teal-600 rounded-full" style={{ backgroundColor: "rgb(14, 154, 167)" }} />
                <h2 className="text-[15px] font-bold text-gray-900 uppercase tracking-wide" style={{ color: "rgb(14, 154, 167)" }}>
                  Supplies summary
                </h2>
              </div>
              <span className="text-[12px] text-gray-600 font-medium">
                This month
              </span>
            </div>
            <div className="bg-white rounded-xl p-4 border border-[#E5E7EB] shadow-sm flex flex-col gap-3">
              <div className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-teal-100 flex items-center justify-center text-teal-800 flex-shrink-0">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">lunch_dining</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[13px] font-bold text-gray-900">
                      Food packets (THR)
                    </span>
                    <span className="text-[12px] text-gray-600">
                      In stock: 1,420 • Needed: 1,500
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[13px] font-bold text-teal-800">
                    22 days left
                  </span>
                  <span className="block text-[11px] font-bold text-emerald-700">
                    Good
                  </span>
                </div>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-amber-100 flex items-center justify-center text-amber-800 flex-shrink-0">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">medication</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[13px] font-bold text-gray-900">
                      Iron syrup bottles
                    </span>
                    <span className="text-[12px] text-gray-600">
                      In stock: 45 • Needed: 120
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[13px] font-bold text-amber-800">
                    4 days left
                  </span>
                  <span className="block text-[11px] font-bold text-amber-700">
                    Reorder
                  </span>
                </div>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg bg-gray-50">
                <div className="flex items-center gap-3">
                  <div className="w-9 h-9 rounded-full bg-blue-100 flex items-center justify-center text-blue-800 flex-shrink-0">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">health_and_safety</span>
                  </div>
                  <div className="flex flex-col">
                    <span className="text-[13px] font-bold text-gray-900">
                      RUTF recovery paste
                    </span>
                    <span className="text-[12px] text-gray-600">
                      In stock: 380 • Needed: 400
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-[13px] font-bold text-blue-800">
                    18 days left
                  </span>
                  <span className="block text-[11px] font-bold text-emerald-700">
                    Good
                  </span>
                </div>
              </div>
            </div>
            <button type="button" className="w-full min-h-[48px] rounded-lg border border-[#E5E7EB] bg-white text-gray-800 font-bold text-[14px] flex items-center justify-center gap-2 hover:bg-gray-50 active:scale-95 transition-all shadow-sm" onClick={soon}>
              <span className="material-symbols-outlined text-[20px] text-teal-700" aria-hidden="true">download</span>
              <span>
                Download monthly summary report
              </span>
            </button>
          </section>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full z-50 pb-safe bg-surface-container-lowest shadow-[0_-2px_8px_rgba(0,0,0,0.04)]">
        <div className="flex items-center justify-around h-16 px-2 bg-white border-t border-[#E5E7EB]">
          <Link to="/home" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-gray-500 hover:text-teal-700 transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">home</span>
            <span className="text-[11px] font-medium mt-0.5">
              Home
            </span>
          </Link>
          <Link to="/inbox" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-gray-500 hover:text-teal-700 transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">assignment</span>
            <span className="text-[11px] font-medium mt-0.5">
              Cases
            </span>
          </Link>
          <Link to="/stock" className="flex flex-col items-center justify-center min-w-[72px] h-12 text-gray-500 hover:text-teal-700 transition-colors">
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">inventory_2</span>
            <span className="text-[11px] font-medium mt-0.5">
              Stock
            </span>
          </Link>
          <Link to="/summary" className="flex flex-col items-center justify-center min-w-[72px] h-12 font-bold transition-colors" style={{ color: "rgb(14, 154, 167)" }}>
            <span className="material-symbols-outlined text-[24px]" aria-hidden="true">monitoring</span>
            <span className="text-[11px] font-bold mt-0.5">
              Oversight
            </span>
          </Link>
        </div>
      </nav>
    </div>
  );
}

export function StaffPage() {
  const { soon, notSaved, navigate, toast } = useStitch();
  const form = useRef<HTMLDivElement>(null);
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState(0);
  const [code, setCode] = useState("");
  return (
    <div className="font-jakarta mx-auto w-full max-w-[480px] flex min-h-screen flex-col bg-[#F6F7F9] text-[#1E293B]">
      <header className="bg-[#0E9AA7] text-white px-4 pt-4 pb-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button type="button" className="w-9 h-9 rounded-full bg-white/10 flex items-center justify-center touch-btn" aria-label="Back" onClick={() => navigate("/home")}>
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
              </svg>
            </button>
            <div>
              <div className="text-[15px] font-bold tracking-tight">
                {"Credentials & AWC Mapping"}
              </div>
              <div className="text-[11px] text-teal-100 font-medium">
                Gadchiroli Block • 113 Centers
              </div>
            </div>
          </div>
          <LanguagePill className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/15 text-[11px] font-semibold text-white">
                <span className="w-1.5 h-1.5 rounded-full bg-[#22C55E]" />
              मराठी / EN
            </LanguagePill>
        </div>
      </header>
      <div className="bg-[#0B7F8A] px-4 py-1.5 flex items-center justify-between text-[11px] text-teal-100 border-t border-teal-600/40">
        <div className="flex items-center gap-1.5 font-medium">
          <span className="w-2 h-2 rounded-full bg-[#22C55E]" />
          <span>
            Registry Synced: 10:15 AM
          </span>
        </div>
        <span className="text-teal-200">
          National LGD Compatible
        </span>
      </div>
      <main className="p-4 space-y-4 flex-1 pb-4">
        <div className="flex w-full justify-end px-4 py-2"><DemoBadge /></div>
        <div className="space-y-2.5">
          <div className="relative">
            <input className="w-full bg-white border border-gray-300 rounded-lg pl-10 pr-4 touch-btn text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="text" placeholder="Search worker, 11-digit AWC code, mobile..." aria-label="Search worker, 11-digit AWC code, mobile..." value={search} onChange={(event) => setSearch(event.target.value)} />
            <svg className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <div className="flex items-center gap-1.5 overflow-x-auto pb-1 scrollbar-none">
            <button type="button" className={filter === 0 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-slate-700 text-xs font-medium whitespace-nowrap"} aria-pressed={filter === 0} onClick={() => setFilter(0)}>
              All (113)
            </button>
            <button type="button" className={filter === 1 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-slate-700 text-xs font-medium whitespace-nowrap"} aria-pressed={filter === 1} onClick={() => setFilter(1)}>
              Mukhya Sevika (6)
            </button>
            <button type="button" className={filter === 2 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-white border border-gray-300 text-slate-700 text-xs font-medium whitespace-nowrap"} aria-pressed={filter === 2} onClick={() => setFilter(2)}>
              Coordinator (2)
            </button>
            <button type="button" className={filter === 3 ? "touch-btn h-9 px-3.5 rounded-full bg-[#0E9AA7] text-white text-xs font-semibold whitespace-nowrap" : "touch-btn h-9 px-3 rounded-full bg-rose-50 border border-rose-200 text-rose-700 text-xs font-bold whitespace-nowrap"} aria-pressed={filter === 3} onClick={() => setFilter(3)}>
              Vacant AWC (3)
            </button>
          </div>
        </div>
        <div className="space-y-3">
          <div className="sec-heading">
            <span className="sec-bar" />
            ACTIVE AWC CREDENTIAL MAPPINGS
          </div>
          {[0].includes(filter) && "sunita m. meshram 27508040101 98765 43210".includes(search.trim().toLowerCase()) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-slate-800">
                    Sunita M. Meshram
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-teal-50 text-[#0E9AA7] text-[10px] font-bold">
                    AWW
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 font-mono mt-0.5">
                  AWC Code: 27508040101
                </div>
                <div className="text-[11px] text-slate-600">
                  Gadchiroli-01 • Sector 4
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                Active
              </span>
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-gray-100">
              <span>
                Phone: +91 98765 43210
              </span>
              <span>
                Last MPIN Login: Today 8:15 AM
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={() => form.current?.scrollIntoView({ block: "start" })}>
                Assign AWC
              </button>
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={soon}>
                Reset Login
              </button>
            </div>
          </div>
          )}
          {[0, 3].includes(filter) && "awc vacant 27508040104".includes(search.trim().toLowerCase()) && (
          <div className="bg-white rounded-xl border-2 border-rose-200 p-3.5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-rose-700">
                    AWC Vacant (No Worker Paired)
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-rose-100 text-rose-800 text-[10px] font-bold">
                    VACANT
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 font-mono mt-0.5">
                  AWC Code: 27508040104
                </div>
                <div className="text-[11px] text-slate-600">
                  Dhanora Road-04 • Sector 2
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 text-[10px] font-bold">
                SLA Watch
              </span>
            </div>
            <p className="text-[11px] text-slate-600 bg-rose-50/60 p-2 rounded-lg border border-rose-100">
              Worker on maternity relief since 12 Nov. Temporary charge mapped to Sector MS Anita G.
            </p>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-[#0E9AA7] text-white text-xs font-bold rounded-lg px-3" onClick={() => form.current?.scrollIntoView({ block: "start" })}>
                Assign AWC
              </button>
              <button type="button" className="touch-btn bg-slate-100 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={() => form.current?.scrollIntoView({ block: "start" })}>
                Add Relief AWW
              </button>
            </div>
          </div>
          )}
          {[0, 1].includes(filter) && "anita r. gedam ms-gdc-04".includes(search.trim().toLowerCase()) && (
          <div className="bg-white rounded-xl border border-gray-200 p-3.5 space-y-3">
            <div className="flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-slate-800">
                    Anita R. Gedam
                  </span>
                  <span className="px-2 py-0.5 rounded-full bg-blue-100 text-blue-800 text-[10px] font-bold">
                    Mukhya Sevika
                  </span>
                </div>
                <div className="text-[11px] text-slate-500 mt-0.5">
                  Assigned: Sector 4 (25 AWCs)
                </div>
                <div className="text-[11px] text-slate-600">
                  ID: MS-GDC-04 • anita.gedam@icds.mh.gov
                </div>
              </div>
              <span className="px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800 text-[10px] font-bold">
                Active
              </span>
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-500 pt-2 border-t border-gray-100">
              <span>
                Supervision Visits: 18 / 25 Done
              </span>
              <span>
                Pending Approvals: 2
              </span>
            </div>
            <div className="grid grid-cols-2 gap-2 pt-1">
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={soon}>
                View AWCs (25)
              </button>
              <button type="button" className="touch-btn bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold rounded-lg px-3" onClick={soon}>
                Reset PIN
              </button>
            </div>
          </div>
          )}
        </div>
        <div className="bg-white rounded-xl border border-gray-200 p-4 space-y-3.5" ref={form}>
          <div className="sec-heading mb-1">
            <span className="sec-bar" />
            ADD OR UPDATE MAPPING
          </div>
          <div>
            <span className="block text-[11px] font-semibold text-slate-700 mb-1">
              Staff Role
            </span>
            <select className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-xs text-slate-800 focus:outline-none focus:border-[#0E9AA7]" aria-label="Staff Role">
              <option>
                Anganwadi Worker (AWW)
              </option>
              <option>
                Anganwadi Helper (AWH)
              </option>
              <option>
                Mukhya Sevika (Supervisor)
              </option>
              <option>
                Block Poshan Coordinator
              </option>
            </select>
          </div>
          <div>
            <span className="block text-[11px] font-semibold text-slate-700 mb-1">
              11-Digit National LGD AWC Code
            </span>
            <input className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-xs text-slate-800 font-mono placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="text" placeholder="e.g. 27508040105" aria-label="11-Digit National LGD AWC Code" inputMode="numeric" maxLength={11} value={code} onChange={(event) => setCode(event.target.value)} />
            <span className="text-[10px] text-slate-500 mt-0.5 block">
              State (27) • Dist (508) • Project (04) • Village (01) • Center (05)
            </span>
          </div>
          <div>
            <span className="block text-[11px] font-semibold text-slate-700 mb-1">
              Worker Official Mobile Number
            </span>
            <input className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="tel" placeholder="+91 98XXX XXXXX" aria-label="Worker Official Mobile Number" />
          </div>
          <div>
            <span className="block text-[11px] font-semibold text-slate-700 mb-1">
              Government Email ID (Optional)
            </span>
            <input className="w-full bg-white border border-gray-300 rounded-lg px-3 touch-btn text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-[#0E9AA7]" type="email" placeholder="worker@icds.mh.gov.in" aria-label="Government Email ID (Optional)" />
          </div>
          <button type="button" className="w-full touch-btn bg-[#0B7F8A] hover:bg-[#0E9AA7] text-white text-xs font-bold rounded-lg shadow-sm" onClick={() => (/^\d{11}$/.test(code) ? notSaved() : toast("Enter the 11-digit AWC code."))}>
            {"Save & Issue One-Time PIN"}
          </button>
        </div>
      </main>
      <nav className="sticky bottom-0 w-full bg-white border-t border-gray-200 h-[56px] flex items-center justify-around z-50">
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-slate-500 hover:text-slate-700 text-[10px] touch-btn" onClick={() => navigate("/home")}>
          <svg className="w-5 h-5 mb-0.5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
          </svg>
          <span>
            Home
          </span>
        </button>
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-slate-500 hover:text-slate-700 text-[10px] touch-btn" onClick={() => navigate("/watch")}>
          <svg className="w-5 h-5 mb-0.5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <span>
            Escalations
          </span>
        </button>
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-[#0E9AA7] font-semibold text-[10px] touch-btn" onClick={() => navigate("/staff")}>
          <svg className="w-5 h-5 mb-0.5" fill="currentColor" viewBox="0 0 20 20">
            <path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z" />
            <path fillRule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z" clipRule="evenodd" />
          </svg>
          <span>
            Mapping
          </span>
        </button>
        <button type="button" className="flex flex-col items-center justify-center flex-1 h-full text-slate-500 hover:text-slate-700 text-[10px] touch-btn" onClick={() => navigate("/rewards")}>
          <svg className="w-5 h-5 mb-0.5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h7" />
          </svg>
          <span>
            More
          </span>
        </button>
      </nav>
    </div>
  );
}
