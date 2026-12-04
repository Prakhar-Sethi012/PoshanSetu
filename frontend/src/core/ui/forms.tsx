import { useId, type InputHTMLAttributes, type ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { Icon, type IconName } from "./Icon";
import { FieldError } from "./layout";

interface TextFieldProps extends InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string | null;
  hint?: string;
}

export function TextField({ label, error, hint, ...input }: TextFieldProps) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="mb-2 block font-semibold">
        {label}
      </label>
      <input
        id={id}
        className="field disabled:opacity-50"
        autoComplete="off"
        aria-invalid={Boolean(error)}
        aria-describedby={`${id}-error`}
        {...input}
      />
      {hint && <p className="mt-1 text-sm text-muted">{hint}</p>}
      <FieldError id={`${id}-error`}>{error}</FieldError>
    </div>
  );
}

interface ChoicesProps<T extends string> {
  label: string;
  value: T | null;
  options: Array<{ value: T; label: string }>;
  onChange: (value: T) => void;
  error?: string | null;
}

const COLUMNS: Record<number, string> = { 2: "grid-cols-2", 3: "grid-cols-3", 4: "grid-cols-4" };

/** Big side-by-side buttons where exactly one can be chosen. */
export function Choices<T extends string>({ label, value, options, onChange, error }: ChoicesProps<T>) {
  const id = useId();
  return (
    <div role="group" aria-labelledby={id}>
      <p id={id} className="mb-2 font-semibold">
        {label}
      </p>
      <div className={`grid gap-2 ${COLUMNS[options.length] ?? "grid-cols-2"}`}>
        {options.map((option) => (
          <button
            key={option.value}
            type="button"
            aria-pressed={value === option.value}
            className={`min-h-[52px] rounded-xl border-2 px-1 font-semibold ${
              value === option.value ? "border-brand-dark bg-brand-dark text-white" : "border-line bg-card"
            }`}
            onClick={() => onChange(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
      <FieldError id={`${id}-error`}>{error}</FieldError>
    </div>
  );
}

interface ChecksProps {
  label: string;
  options: Array<{ value: string; label: string }>;
  values: string[];
  onChange: (values: string[]) => void;
}

export function Checks({ label, options, values, onChange }: ChecksProps) {
  return (
    <fieldset>
      <legend className="mb-2 font-semibold">{label}</legend>
      <div className="flex flex-col gap-2">
        {options.map((option) => (
          <CheckRow
            key={option.value}
            label={option.label}
            checked={values.includes(option.value)}
            onChange={(checked) =>
              onChange(
                checked ? [...values, option.value] : values.filter((item) => item !== option.value),
              )
            }
          />
        ))}
      </div>
    </fieldset>
  );
}

export function CheckRow({
  label,
  checked,
  onChange,
}: {
  label: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex min-h-[52px] items-center gap-3 rounded-xl border border-line px-3">
      <input
        type="checkbox"
        className="h-6 w-6 accent-[var(--brand-dark)]"
        checked={checked}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="font-semibold">{label}</span>
    </label>
  );
}

export type Tone = "ok" | "warn" | "danger" | "grey";

const TONES: Record<Tone, string> = {
  ok: "bg-ok-soft text-ok",
  warn: "bg-warn-soft text-warn",
  danger: "bg-red-100 text-red-800",
  grey: "bg-line text-ink",
};

export function Tag({ tone, children }: { tone: Tone; children: ReactNode }) {
  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-sm font-bold ${TONES[tone]}`}>
      {children}
    </span>
  );
}

export function Notice({ tone, icon, children }: { tone: Tone; icon: IconName; children: ReactNode }) {
  return (
    <div className={`flex items-start gap-3 rounded-2xl p-4 font-semibold ${TONES[tone]} ${tone === "ok" ? "anim-pop" : ""}`}>
      <Icon name={icon} />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}

export function PersonCard({
  name,
  sub,
  right,
  tag,
}: {
  name: string;
  sub?: ReactNode;
  right?: ReactNode;
  tag?: ReactNode;
}) {
  return (
    <section className="card flex items-center gap-3 p-4">
      <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-soft text-lg font-bold">
        {name.slice(0, 1).toUpperCase()}
      </span>
      <span className="min-w-0 flex-1">
        <span className="block break-words text-lg font-bold leading-tight">
          {name} {tag}
        </span>
        {sub && <span className="block text-sm text-muted">{sub}</span>}
      </span>
      {right}
    </section>
  );
}

export function Row({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="flex min-h-[52px] items-center justify-between gap-3 border-b border-line py-1 last:border-0">
      <span className="text-muted">{label}</span>
      <span className="text-right font-semibold">{value ?? "—"}</span>
    </div>
  );
}

/** Confirmation for anything that cannot be undone. */
export function AskBox({
  text,
  yes,
  busy,
  onYes,
  onNo,
}: {
  text: string;
  yes: string;
  busy?: boolean;
  onYes: () => void;
  onNo: () => void;
}) {
  const { t } = useTranslation("common");
  return (
    <div role="alertdialog" aria-label={text} className="card flex flex-col gap-3 p-4">
      <p className="text-lg font-bold">{text}</p>
      <div className="grid grid-cols-2 gap-3">
        <button type="button" className="btn-outline" onClick={onNo}>
          {t("ui.cancel")}
        </button>
        <button
          type="button"
          autoFocus
          disabled={busy}
          className="min-h-[48px] rounded-xl bg-red-700 px-4 font-bold text-white disabled:opacity-50"
          onClick={onYes}
        >
          {yes}
        </button>
      </div>
    </div>
  );
}

/** One chance to read a number; null when empty, NaN when outside the limits the server accepts. */
export function readNumber(text: string, min: number, max: number): number | null {
  const clean = text.trim().replace(",", ".");
  if (!clean) return null;
  const value = Number(clean);
  return Number.isFinite(value) && value >= min && value <= max ? value : Number.NaN;
}
