import { useState, type ReactNode, type SyntheticEvent } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import { LANGUAGES } from "../../i18n/languages";
import { useSettings } from "../settings/SettingsContext";
import { useToast } from "./Toast";

/** Helpers for pages copied from the Stitch designs; their words are shown as designed, in English. */
export function useStitch() {
  const { t } = useTranslation("common");
  const toast = useToast();
  const navigate = useNavigate();
  return {
    toast,
    navigate,
    soon: () => toast(t("ui.coming_soon")),
    notSaved: () => toast(t("add.not_saved")),
  };
}

/** Keeps the designed pill and puts the real language list on top of it. */
export function LanguagePill({ className, children }: { className: string; children: ReactNode }) {
  const { t } = useTranslation("common");
  const { language, update } = useSettings();
  const toast = useToast();
  return (
    <span className={`relative ${className}`}>
      {children}
      <select
        aria-label={t("language")}
        className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
        value={language}
        onChange={(event) => {
          const chosen = LANGUAGES.find((item) => item.code === event.target.value);
          update({ language: event.target.value });
          if (chosen && chosen.code !== "en") {
            toast(t("ui.lang_fallback", { language: chosen.native, lng: "en" }));
          }
        }}
      >
        {LANGUAGES.map((item) => (
          <option key={item.code} value={item.code} className="bg-white text-black">
            {item.native}
          </option>
        ))}
      </select>
    </span>
  );
}

/** Opens the camera; the photo stays on the phone and only its name is shown. */
export function PhotoButton({ className, children }: { className: string; children: ReactNode }) {
  const [name, setName] = useState("");
  return (
    <label className={`relative cursor-pointer ${className}`}>
      {name ? <span className="max-w-[10rem] truncate">{name}</span> : children}
      <input
        type="file"
        accept="image/*"
        capture="environment"
        className="sr-only"
        onChange={(event) => setName(event.target.files?.[0]?.name ?? "")}
      />
    </label>
  );
}

export function hideBroken(event: SyntheticEvent<HTMLImageElement>) {
  event.currentTarget.style.visibility = "hidden";
}
