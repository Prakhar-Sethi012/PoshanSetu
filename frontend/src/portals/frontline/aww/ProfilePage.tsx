import { useEffect, useState } from "react";
import { useLocalName } from "../../../i18n/names";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router-dom";
import avatar from "../../../assets/art/avatar-worker.jpg";
import { apiClient } from "../../../api/client";
import type { Principal } from "../../../api/types";
import { homePathForRole, useAuth, usePrincipal } from "../../../core/auth/AuthContext";
import { readJson, scopedKey, writeJson } from "../../../core/storage";
import { TextField } from "../../../core/ui/forms";
import { Icon, type IconName } from "../../../core/ui/Icon";
import { Header, LanguageSelect, Main, Screen, SectionTitle } from "../../../core/ui/layout";
import { PhotoProof, type Photo } from "../../../core/ui/proof";
import { useToast } from "../../../core/ui/Toast";
import { isDemo } from "../../entry/DemoPage";
import { abhaProblem, nameProblem } from "./women";

interface Profile {
  name: string;
  mobile: string;
  address: string;
  abha: string;
  aadhaarLast4: string;
  photo: Photo | null;
}

type Owner = {
  role: string;
  user_id: string;
  full_name?: string | null;
  mobile_phone?: string | null;
  address?: string | null;
  abha_masked?: string | null;
};

function profileKey(owner: Owner) {
  return scopedKey(owner, "profile");
}

/** Names shown until the person edits their profile (the login gives only an ID). */
const NAMES: Record<string, string> = {
  AWW: "Sunanda Meshram",
  ASHA: "Lata Gedam",
  SUPERVISOR: "Priyanka Patil",
  PHC_MO: "Dr. Anil Kumre",
  CDPO: "Rajesh Wankhede",
  DPO: "Meera Deshmukh",
};

/** The worker's own details, kept on this phone. */
function readProfile(owner: Owner, address: string): Profile {
  const stored = readJson<Partial<Profile>>(profileKey(owner), {});
  const serverMobile = owner.mobile_phone?.replace(/\D/g, "").slice(-10) ?? "";
  const defaults: Profile = {
    name: owner.full_name || NAMES[owner.role] || owner.user_id,
    mobile: serverMobile || (apiClient.getMode() === "live" ? "" : "9876543210"),
    address: owner.address || address,
    abha: owner.abha_masked || "",
    aadhaarLast4: "4821",
    photo: null,
  };
  return {
    ...defaults,
    ...stored,
    // Prefer live authenticated user's mobile & name over any older default fallback.
    mobile:
      apiClient.getMode() === "live"
        ? serverMobile || defaults.mobile
        : serverMobile || stored.mobile || defaults.mobile,
    name: owner.full_name || stored.name || defaults.name,
  };
}

function showMobile(mobile: string) {
  return mobile ? `+91 ${mobile.slice(0, 5)} ${mobile.slice(5)}` : "—";
}

function showAbha(abha: string) {
  return abha ? abha.replace(/^(\d{2})(\d{4})(\d{4})(\d{4})$/, "$1-$2-$3-$4") : "—";
}

/** The work area is a centre for workers, and a sector, health centre, block or district for officers. */
const PLACE_KEY: Record<string, string> = {
  AWW: "centre",
  ASHA: "centre",
  SUPERVISOR: "sector",
  PHC_MO: "phc",
  CDPO: "block",
  DPO: "district",
};

const LOCKED_STAFF_ROLES = new Set(["AWW", "ASHA", "SUPERVISOR", "PHC_MO", "CDPO", "DPO"]);

export default function ProfilePage() {
  const local = useLocalName();
  const { t } = useTranslation("common");
  const principal = usePrincipal();
  const { logout } = useAuth();
  const [liveMe, setLiveMe] = useState<Principal | null>(null);
  useEffect(() => {
    if (apiClient.getMode() !== "live") return;
    let active = true;
    void apiClient
      .get<Principal>("/api/v1/auth/me")
      .then((me) => {
        if (active) setLiveMe(me);
      })
      .catch(() => null);
    return () => {
      active = false;
    };
  }, [principal.user_id]);
  const effectivePrincipal = liveMe ?? principal;
  const profile = readProfile(effectivePrincipal, t("profile.demo_address"));
  const frontline = principal.role === "AWW" || principal.role === "ASHA";
  const place = [principal.awc_id ?? principal.phc_id ?? principal.sector_id ?? principal.block_id, principal.district_id]
    .filter(Boolean)
    .join(" · ");

  const details: Array<{ key: string; icon: IconName; value: string }> = [
    { key: "name", icon: "user", value: local(profile.name) },
    { key: "mobile", icon: "phone", value: showMobile(profile.mobile) },
    { key: "address", icon: "home", value: profile.address || "—" },
    { key: "aadhaar", icon: "id", value: `XXXX XXXX ${profile.aadhaarLast4}` },
    // ABHA is a health ID for frontline workers only; officers do not have one in the app.
    ...(frontline ? [{ key: "abha", icon: "shield" as IconName, value: showAbha(profile.abha) }] : []),
    { key: PLACE_KEY[principal.role] ?? "centre", icon: "home", value: place || "—" },
  ];

  const row = "flex min-h-[64px] items-center gap-3 px-4 font-semibold";

  return (
    <Screen nav>
      <Header title={t("profile.title")} backTo={homePathForRole(principal.role)} action={<LanguageSelect />} />
      <Main>
        <section className="card flex flex-col items-center gap-2 p-5 text-center">
          <img
            src={profile.photo?.dataUrl ?? avatar}
            alt=""
            className="h-24 w-24 rounded-full border-4 border-brand-soft bg-white object-cover"
          />
          <p className="break-words text-xl font-bold">{local(profile.name)}</p>
          <p className="font-semibold text-muted">{t(`roles.${principal.role}`)}</p>
          <Link to="/profile/edit" className="btn-primary mt-2 w-full">
            {t("profile.edit")}
          </Link>
        </section>

        <SectionTitle icon="user">{t("profile.details")}</SectionTitle>
        <div className="card divide-y divide-line">
          {details.map((item) => (
            <div key={item.key} className="flex min-h-[64px] items-center gap-3 px-4 py-2">
              <span className="rounded-xl bg-brand-soft p-2.5">
                <Icon name={item.icon} size={22} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block text-sm text-muted">{t(`profile.${item.key}`)}</span>
                <span className="block break-words font-bold">{item.value}</span>
                {LOCKED_STAFF_ROLES.has(principal.role) &&
                  (item.key === "mobile" || item.key === "address") && (
                    <span className="block text-xs text-muted">Managed by CDPO / Block Admin</span>
                  )}
              </span>
            </div>
          ))}
        </div>

        <SectionTitle icon="settings">{t("profile.account")}</SectionTitle>
        <div className="card divide-y divide-line">
          {principal.role === "AWW" && (
            <Link to="/child-ids" className={row}>
              <Icon name="id" />
              <span className="flex-1">{t("extra.child_ids_title")}</span>
              <Icon name="right" size={20} />
            </Link>
          )}
          <Link to="/settings" className={row}>
            <Icon name="settings" />
            <span className="flex-1">{t("profile.settings")}</span>
            <Icon name="right" size={20} />
          </Link>
          <Link to="/help?topic=profile&from=%2Fprofile" className={row}>
            <Icon name="help" />
            <span className="flex-1">{t("help.title")}</span>
            <Icon name="right" size={20} />
          </Link>
          {(principal.role === "AWW" || principal.role === "ASHA") && (
            <Link to="/outbox" className={row}>
              <Icon name="cloud" />
              <span className="flex-1">{t("outbox.title")}</span>
              <Icon name="right" size={20} />
            </Link>
          )}
          {isDemo() && (
            <Link to="/demo" className={row}>
              <Icon name="play" />
              <span className="flex-1">{t("demo.title")}</span>
              <Icon name="right" size={20} />
            </Link>
          )}
          <button
            type="button"
            className="flex min-h-[64px] w-full items-center gap-3 px-4 text-left font-bold text-danger"
            onClick={() => void logout()}
          >
            <Icon name="logout" />
            {t("profile.logout")}
          </button>
        </div>
      </Main>
    </Screen>
  );
}

type Field = "name" | "abha";

/** Change the worker's own name, photo, mobile, address and ABHA. Aadhaar is not changed here. */
export function ProfileEditPage() {
  const { t } = useTranslation(["common", "errors"]);
  const principal = usePrincipal();
  const navigate = useNavigate();
  const toast = useToast();
  const [liveMe, setLiveMe] = useState<Principal | null>(null);
  useEffect(() => {
    if (apiClient.getMode() !== "live") return;
    let active = true;
    void apiClient
      .get<Principal>("/api/v1/auth/me")
      .then((me) => {
        if (active) setLiveMe(me);
      })
      .catch(() => null);
    return () => {
      active = false;
    };
  }, [principal.user_id]);
  const effectivePrincipal = liveMe ?? principal;
  const saved = readProfile(effectivePrincipal, t("profile.demo_address"));
  const [photo, setPhoto] = useState<Photo | null>(saved.photo);
  const [name, setName] = useState(saved.name);
  const [abha, setAbha] = useState(saved.abha);
  const frontline = principal.role === "AWW" || principal.role === "ASHA";
  const [problems, setProblems] = useState<Partial<Record<Field, string>>>({});
  const err = (field: Field) => (problems[field] ? t(problems[field] as string, { ns: "errors" }) : null);

  const save = () => {
    const found: Partial<Record<Field, string>> = {};
    const nameIssue = nameProblem(name);
    if (nameIssue) found.name = nameIssue;
    if (frontline && abhaProblem(abha)) found.abha = "abha";
    setProblems(found);
    if (Object.keys(found).length > 0) return toast(t("add.fix_red"));
    const next: Profile = {
      ...saved,
      photo,
      name: name.trim().replace(/\s+/g, " "),
      abha: abha.replace(/[\s-]/g, ""),
    };
    if (!writeJson(profileKey(principal), next)) return toast(t("storage", { ns: "errors" }));
    toast(t("profile.saved"));
    navigate(-1);
  };

  return (
    <Screen nav>
      <Header title={t("profile.edit")} backTo="/profile" action={<LanguageSelect />} />
      <Main>
        <section className="card flex flex-col gap-3 p-4">
          <h2 className="font-bold">{t("profile.photo")}</h2>
          <PhotoProof label={t("profile.take_photo")} value={photo} onChange={setPhoto} allowFile />
        </section>
        <section className="card flex flex-col gap-4 p-4">
          <TextField label={`${t("profile.name")} *`} value={name} maxLength={80} error={err("name")} onChange={(event) => setName(event.target.value)} />
          {/* Registered Mobile Number & Assigned Centre/Address are managed centrally for staff. */}
          {(["mobile", "address"] as const).map((key) => (
            <div key={key} className="flex items-center gap-3 rounded-xl border border-line bg-base/40 px-3 py-2.5">
              <span className="min-w-0 flex-1">
                <span className="block text-sm text-muted">{t(`profile.${key}`)}</span>
                <span className="block break-words font-bold">
                  {key === "mobile" ? showMobile(saved.mobile) : saved.address || "—"}
                </span>
                <span className="mt-0.5 flex items-center gap-1 text-xs text-muted">
                  <Icon name="lock" size={14} />
                  Managed by CDPO / Block Admin
                </span>
              </span>
            </div>
          ))}
          {frontline && (
            <TextField
              label={t("profile.abha")}
              inputMode="numeric"
              maxLength={17}
              value={abha}
              hint={t("add.abha_hint")}
              error={err("abha")}
              onChange={(event) => setAbha(event.target.value.replace(/[^\d -]/g, ""))}
            />
          )}
          <p className="flex items-center gap-2 text-sm text-muted">
            <Icon name="lock" size={18} />
            {t("profile.aadhaar_locked")}
          </p>
        </section>
        <button type="button" className="btn-primary" onClick={save}>
          {t("add.save")}
        </button>
        <Link to="/profile" className="btn-outline">
          {t("ui.cancel")}
        </Link>
      </Main>
    </Screen>
  );
}
