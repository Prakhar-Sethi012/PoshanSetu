import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import { phase3Client } from "../api/phase3Client";
import type { ActiveOtpItem } from "../api/phase3Types";
import { useWords } from "../core/ui/stitch";

function formatOtpCode(code: string): string {
  const digits = code.replace(/\s+/g, "");
  return digits.length === 6 ? `${digits.slice(0, 3)} ${digits.slice(3)}` : digits;
}

function formatCountdown(expiresAtIso: string, nowMs: number): string | null {
  const diffSec = Math.floor((new Date(expiresAtIso).getTime() - nowMs) / 1000);
  if (diffSec <= 0) return null;
  const mins = Math.floor(diffSec / 60);
  const secs = diffSec % 60;
  return `${mins}m ${String(secs).padStart(2, "0")}s`;
}

function otpPurposeText(purpose: string): string {
  if (purpose === "DPDP_CONSENT") {
    return "Read this code to your Anganwadi Worker or enter it below to confirm DPDP Consent";
  }
  if (purpose === "HANDOVER_CONFIRM") {
    return "Read this code to your Anganwadi Worker to confirm Ration Handover";
  }
  return "Read this verification code to your Anganwadi Worker";
}

export function ActiveOtpCard() {
  const x = useWords();
  const [otps, setOtps] = useState<ActiveOtpItem[]>([]);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [refreshing, setRefreshing] = useState(false);

  const loadOtps = useCallback(async (manual = false) => {
    if (manual) setRefreshing(true);
    try {
      if (apiClient.getMode() === "live" && !apiClient.getAccessToken()) {
        setOtps([]);
        return;
      }
      const list = await phase3Client.getActiveOtps();
      setOtps(Array.isArray(list) ? list : []);
      setNowMs(Date.now());
    } catch {
      // Silently ignore polling network failures so offline/mock views stay smooth.
    } finally {
      if (manual) setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadOtps(false);
    const poll = window.setInterval(() => void loadOtps(false), 5000);
    const onChanged = () => void loadOtps(false);
    window.addEventListener("poshan:active-otp-changed", onChanged);
    return () => {
      window.clearInterval(poll);
      window.removeEventListener("poshan:active-otp-changed", onChanged);
    };
  }, [loadOtps]);

  const active = otps.filter((item) => new Date(item.expires_at).getTime() > nowMs);

  useEffect(() => {
    if (active.length === 0) return;
    const tick = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(tick);
  }, [active.length]);

  if (active.length === 0) return null;

  return (
    <section aria-label={x("Verification Code")} className="flex flex-col gap-2">
      {active.map((otp) => {
        const countdown = formatCountdown(otp.expires_at, nowMs);
        if (!countdown) return null;
        return (
          <article
            key={`${otp.purpose}-${otp.code}-${otp.expires_at}`}
            role="status"
            className="flex flex-col gap-2 rounded-[14px] border-2 border-[#0B7F8A] bg-[#E6F5F6] p-4 shadow-sm"
          >
            <header className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 text-[12px] font-bold uppercase tracking-wide text-[#004F56]">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  verified_user
                </span>
                {x("Verification Code")}
              </span>
              <button
                type="button"
                aria-label={x("Refresh verification code")}
                onClick={() => void loadOtps(true)}
                className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-white text-[#0B7F8A] hover:bg-[#F6F7F9]"
              >
                <span
                  className={`material-symbols-outlined text-[18px] ${refreshing ? "animate-spin" : ""}`}
                  aria-hidden="true"
                >
                  refresh
                </span>
              </button>
            </header>
            <div className="rounded-[10px] bg-white px-4 py-3 text-center">
              <span className="font-mono text-[32px] font-extrabold tracking-[0.18em] text-[#004F56] tabular-nums">
                {formatOtpCode(otp.code)}
              </span>
            </div>
            <p className="text-[13px] font-semibold leading-5 text-[#191C1E]">
              {x(otpPurposeText(otp.purpose))}
            </p>
            <footer className="flex flex-wrap items-center justify-between gap-2 text-[12px] font-semibold text-[#5C5F60]">
              <span>{otp.requested_by}</span>
              <span className="text-[#004F56] tabular-nums">
                {x("Expires in")} {countdown}
              </span>
            </footer>
          </article>
        );
      })}
    </section>
  );
}
