import { useEffect, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { vibrateConfirm, vibrateHoldStep } from "./haptics";
import { Icon, type IconName } from "./Icon";

/** Press and hold for `ms`; letting go early cancels. Keyboard users hold Space or Enter. */
function useHold(ms: number, onDone: () => void, disabled: boolean) {
  const [progress, setProgress] = useState(0);
  const [popped, setPopped] = useState(false);
  const frame = useRef(0);
  const started = useRef(0);
  const lastPulse = useRef(0);
  const doneRef = useRef(onDone);
  doneRef.current = onDone;

  const stop = () => {
    window.clearInterval(frame.current);
    frame.current = 0;
    lastPulse.current = 0;
    navigator.vibrate?.(0);
    setProgress((value) => (value >= 1 ? value : 0));
  };

  const start = () => {
    if (disabled || frame.current) return;
    started.current = performance.now();
    lastPulse.current = 0;
    vibrateHoldStep(0);
    // A plain timer (not animation frames) keeps counting on every phone and browser.
    frame.current = window.setInterval(() => {
      const now = performance.now();
      const value = Math.min(1, (now - started.current) / ms);
      setProgress(value);
      if (value < 1) {
        const pulseInterval = 180 - value * 120;
        if (now - lastPulse.current >= pulseInterval) {
          lastPulse.current = now;
          vibrateHoldStep(value);
        }
        return;
      }
      window.clearInterval(frame.current);
      frame.current = 0;
      vibrateConfirm();
      setPopped(true);
      doneRef.current();
      window.setTimeout(() => {
        setPopped(false);
        setProgress(0);
      }, 450);
    }, 30);
  };

  useEffect(() => () => window.clearInterval(frame.current), []);

  const keyDown = (event: KeyboardEvent) => {
    if ((event.key === " " || event.key === "Enter") && !event.repeat) {
      event.preventDefault();
      start();
    }
  };
  const keyUp = (event: KeyboardEvent) => {
    if (event.key === " " || event.key === "Enter") stop();
  };

  return {
    progress,
    popped,
    handlers: {
      onPointerDown: start,
      onPointerUp: stop,
      onPointerLeave: stop,
      onPointerCancel: stop,
      onKeyDown: keyDown,
      onKeyUp: keyUp,
      onContextMenu: (event: { preventDefault: () => void }) => event.preventDefault(),
    },
  };
}

interface HoldButtonProps {
  label: string;
  onDone: () => void;
  icon?: IconName;
  chosen?: boolean;
  tone?: "brand" | "danger";
  disabled?: boolean;
  ms?: number;
}

/** A wide "hold to confirm" button: a bar fills while it is held. */
export function HoldButton({ label, onDone, icon, chosen = false, tone = "brand", disabled = false, ms = 1000 }: HoldButtonProps) {
  const { t } = useTranslation("common");
  const { progress, popped, handlers } = useHold(ms, onDone, disabled);
  const fill = tone === "danger" ? "bg-red-700" : "bg-brand-dark";
  return (
    <button
      type="button"
      data-haptic="hold"
      aria-pressed={chosen}
      aria-label={`${label}. ${t("hold.hint")}`}
      disabled={disabled}
      className={`relative min-h-[60px] select-none overflow-hidden rounded-xl border-2 px-2 font-semibold transition-transform duration-200 disabled:opacity-50 ${
        chosen ? `border-transparent ${fill} text-white` : "border-line bg-card text-ink"
      } ${popped ? "scale-[1.03]" : progress > 0 ? "scale-[0.98]" : ""}`}
      style={{ touchAction: "none", WebkitUserSelect: "none" }}
      {...handlers}
    >
      <span
        aria-hidden="true"
        className={`absolute inset-y-0 left-0 ${fill} opacity-90`}
        style={{ width: `${progress * 100}%`, transition: progress === 0 ? "width 250ms ease-out" : "none" }}
      />
      <span className={`relative flex flex-col items-center justify-center leading-tight ${progress > 0.5 ? "text-white" : ""}`}>
        <span className="flex items-center gap-2">
          {icon && <Icon name={icon} size={20} />}
          {label}
        </span>
        {!chosen && <span className="text-sm font-normal opacity-80">{t("hold.short")}</span>}
      </span>
    </button>
  );
}

/** A round "hold to confirm" button for lists: a ring fills while it is held. */
export function HoldCircle({
  label,
  onDone,
  icon,
  chosen,
  tone,
  disabled = false,
}: {
  label: string;
  onDone: () => void;
  icon: IconName;
  chosen: boolean;
  tone: "yes" | "no";
  disabled?: boolean;
}) {
  const { progress, popped, handlers } = useHold(450, onDone, disabled);
  const colour = tone === "yes" ? "bg-green-700" : "bg-red-700";
  const ring = tone === "yes" ? "#15803d" : "#b91c1c";
  return (
    <button
      type="button"
      aria-label={label}
      aria-pressed={chosen}
      disabled={disabled}
      className={`relative flex h-12 w-12 shrink-0 select-none items-center justify-center rounded-full border-2 transition-transform duration-200 disabled:opacity-40 ${
        chosen ? `border-transparent ${colour} text-white` : "border-ink text-muted"
      } ${popped ? "scale-110" : progress > 0 ? "scale-95" : ""}`}
      style={{ touchAction: "none" }}
      {...handlers}
    >
      {progress > 0 && (
        <svg aria-hidden="true" className="absolute -inset-1 -rotate-90" viewBox="0 0 56 56">
          <circle cx="28" cy="28" r="26" fill="none" stroke={ring} strokeWidth="4" strokeDasharray={163.4} strokeDashoffset={163.4 * (1 - progress)} strokeLinecap="round" />
        </svg>
      )}
      <Icon name={icon} />
    </button>
  );
}

export interface Photo {
  dataUrl: string;
  takenAt: string;
}

/** Shrinks a camera photo so it fits in phone storage. */
function shrink(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const image = new Image();
    image.onload = () => {
      const scale = Math.min(1, 480 / Math.max(image.width, image.height));
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(image.width * scale);
      canvas.height = Math.round(image.height * scale);
      canvas.getContext("2d")?.drawImage(image, 0, 0, canvas.width, canvas.height);
      URL.revokeObjectURL(url);
      resolve(canvas.toDataURL("image/jpeg", 0.7));
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error("photo"));
    };
    image.src = url;
  });
}

/** Takes a photo with the phone camera as proof; shows it with the time it was taken. */
export function PhotoProof({
  label,
  value,
  onChange,
  error,
  children,
  allowFile = false,
}: {
  label: string;
  value: Photo | null;
  onChange: (photo: Photo | null) => void;
  error?: string | null;
  children?: ReactNode;
  /** Also let the person pick a picture already on the phone (profile photo), not only the camera. */
  allowFile?: boolean;
}) {
  const { t } = useTranslation("common");
  const [busy, setBusy] = useState(false);
  const time = value
    ? new Date(value.takenAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : "";

  const take = async (file: File | undefined) => {
    if (!file) return;
    setBusy(true);
    try {
      onChange({ dataUrl: await shrink(file), takenAt: new Date().toISOString() });
    } catch {
      onChange(null);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-2">
      {value ? (
        <div className="flex items-center gap-3 rounded-xl border-2 border-ok bg-ok-soft p-2">
          <img src={value.dataUrl} alt={label} className="h-20 w-20 rounded-lg object-cover" />
          <span className="min-w-0 flex-1">
            <span className="flex items-center gap-1 font-bold text-ok">
              <Icon name="check" size={20} />
              {t("photo.taken")}
            </span>
            <span className="block text-sm text-muted">{t("photo.time", { time })}</span>
          </span>
          <label className="tap cursor-pointer font-semibold underline">
            {t("photo.retake")}
            <input
              type="file"
              accept="image/*"
              capture="environment"
              className="sr-only"
              onChange={(event) => void take(event.target.files?.[0])}
            />
          </label>
        </div>
      ) : (
        <label
          className={`flex min-h-[96px] cursor-pointer flex-col items-center justify-center gap-1 rounded-xl border-2 border-dashed p-3 text-center font-semibold ${
            error ? "border-danger text-danger" : "border-muted"
          }`}
        >
          <Icon name="camera" size={32} />
          {busy ? t("ui.loading") : label}
          {children}
          <input
            type="file"
            accept="image/*"
            capture="environment"
            className="sr-only"
            onChange={(event) => void take(event.target.files?.[0])}
          />
        </label>
      )}
      {allowFile && (
        <label className="btn-outline cursor-pointer">
          <Icon name="download" />
          {t("photo.choose_file")}
          <input type="file" accept="image/*" className="sr-only" onChange={(event) => void take(event.target.files?.[0])} />
        </label>
      )}
      {error && !value && (
        <p role="alert" className="font-semibold text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
