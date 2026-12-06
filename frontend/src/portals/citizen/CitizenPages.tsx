import { useCallback, useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { apiClient } from "../../api/client";
import { phase3Client } from "../../api/phase3Client";
import type {
  BeneficiaryProfileResponse,
  FamilyRegistrationResponse,
  GrievanceTicketResponse,
  KycStatusResponse,
  NomineeResponse,
} from "../../api/phase3Types";
import { familyPhone, familySignedIn, familySignOut } from "./FamilyLogin";
import { ASHA_PHONE, callPhone, SUPERVISOR_PHONE } from "./familyStore";
import { useDateText } from "../frontline/ChildPages";
import { Header, LanguageSelect, Main, OnlinePill, SectionTitle } from "../../core/ui/layout";
import { Icon } from "../../core/ui/Icon";
import { useStitch, useWords } from "../../core/ui/stitch";

const CENTRES = [
  { id: "AWC-GDC-001", name: "Aheri Central AWC" },
  { id: "AWC-GDC-002", name: "Aheri Pada AWC" },
  { id: "AWC-GDC-007", name: "Mulchera AWC" },
];

/** The same heading bar as the worker's home: app name, online dot, centre, language and help. */
export function FamilyHeader() {
  const { t } = useTranslation("common");
  return (
    <Header
      title={t("app_name")}
      subtitle={t("dash.centre", { id: FAMILY_AWC })}
      beside={<OnlinePill />}
      action={<LanguageSelect />}
    />
  );
}

const FAMILY_AWC = "AWC-GDC-001";

const FAMILY_TABS = [
  { key: "services", to: "/family/services", icon: "home", label: "" },
  { key: "verify", to: "/family/verify", icon: "badge", label: "Verify/KYC" },
  { key: "help", to: "/family/help", icon: "support_agent", label: "Support" },
  { key: "profile", to: "/family/profile", icon: "person", label: "" },
] as const;

/** The family bottom bar: Services, Verify/KYC, Support and Profile, like the other roles' bars. */
export function FamilyNav({ active }: { active: (typeof FAMILY_TABS)[number]["key"] | null }) {
  const { t } = useTranslation("common");
  const x = useWords();
  return (
    <nav className="sticky bottom-0 w-full z-50 pb-safe bg-white shadow-[0_-2px_10px_rgba(0,0,0,0.04)]">
      <div className="flex justify-around items-center h-16 px-1">
        {FAMILY_TABS.map((tab) => (
          <Link
            key={tab.key}
            to={tab.to}
            aria-current={active === tab.key ? "page" : undefined}
            className={`flex flex-col items-center justify-center gap-0.5 min-w-[64px] h-12 transition-colors ${
              active === tab.key ? "text-[#0E9AA7] font-semibold" : "text-on-surface-variant hover:text-on-surface"
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">{tab.icon}</span>
            <span className="font-noto text-a-label-sm leading-tight text-center">
              {tab.label ? x(tab.label) : t(tab.key === "services" ? "nav.home" : "nav.profile")}
            </span>
          </Link>
        ))}
      </div>
    </nav>
  );
}

/** The family's profile, laid out like the staff profile page: who they are, details, and account. */

export function FamilyProfilePage() {
  const { t } = useTranslation("common");
  const { navigate, toast } = useStitch();
  const [profile, setProfile] = useState<BeneficiaryProfileResponse | null>(null);
  const [locale, setLocale] = useState<"en" | "mr" | "hi">("en");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void phase3Client
      .getBeneficiaryMe()
      .then((me) => {
        setProfile(me);
        if (me.preferred_locale === "en" || me.preferred_locale === "mr" || me.preferred_locale === "hi") {
          setLocale(me.preferred_locale);
        }
      })
      .catch(() => setProfile(null))
      .finally(() => setLoading(false));
  }, []);

  const updateLocale = async (nextLocale: "en" | "mr" | "hi") => {
    setLocale(nextLocale);
    try {
      const updated = await phase3Client.updateBeneficiaryMe({ preferred_locale: nextLocale });
      setProfile(updated);
      toast("Language preference saved");
    } catch {
      toast("Could not save language preference");
    }
  };

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      <FamilyHeader />
      <Main>
        <SectionTitle icon="user">{t("nav.profile")}</SectionTitle>
        {loading ? (
          <p role="status">{t("ui.loading")}</p>
        ) : (
          <>
            <section className="card flex flex-col gap-2 p-4">
              <p className="font-bold">
                Mobile: ••••{profile?.phone_last4 ?? (familyPhone()?.slice(-4) || "0000")}
              </p>
              <p className="text-sm text-muted">
                Linked household members: {profile?.member_count ?? 0} of {profile?.max_members ?? 5}
              </p>
              <div className="flex gap-2 pt-2">
                {(["en", "mr", "hi"] as const).map((loc) => (
                  <button
                    key={loc}
                    type="button"
                    className={`min-h-[40px] flex-1 rounded-xl border font-bold ${
                      locale === loc ? "border-brand-dark bg-brand-soft" : "border-line"
                    }`}
                    onClick={() => void updateLocale(loc)}
                  >
                    {loc.toUpperCase()}
                  </button>
                ))}
              </div>
            </section>

            {profile && profile.members.length > 0 && (
              <section className="card divide-y divide-line">
                {profile.members.map((m) => (
                  <div key={m.pseudonym_id} className="flex items-center justify-between px-4 py-3">
                    <div>
                      <p className="font-bold">{m.full_name ?? m.pseudonym_id}</p>
                      <p className="text-sm text-muted">
                        {m.category} · {m.awc_id ?? "AWC"}
                      </p>
                    </div>
                    <Link
                      to={`/family/consent?member=${encodeURIComponent(m.pseudonym_id)}`}
                      className="text-sm font-bold text-brand-dark underline"
                    >
                      Consent
                    </Link>
                  </div>
                ))}
              </section>
            )}

            <Link to="/family/consent" className="btn-outline">
              <Icon name="shield" />
              {t("fconsent.title")}
            </Link>
            <button
              type="button"
              className="btn-outline border-danger text-danger"
              onClick={() => {
                familySignOut();
                apiClient.clearSession();
                navigate("/family/login", { replace: true });
              }}
            >
              {t("nav.logout")}
            </button>
          </>
        )}
      </Main>
      <FamilyNav active="profile" />
    </div>
  );
}

const REG_CATEGORIES = [
  "PREGNANT",
  "LACTATING",
  "CHILD_0_6M",
  "CHILD_6M_3Y",
  "CHILD_3_6Y",
  "ADOLESCENT",
] as const;

export function FamilyRegisterPage() {
  const { toast } = useStitch();
  const [awcId, setAwcId] = useState(CENTRES[0].id);
  const [category, setCategory] = useState<(typeof REG_CATEGORIES)[number]>("CHILD_6M_3Y");
  const [beneficiaryName, setBeneficiaryName] = useState("");
  const [guardianName, setGuardianName] = useState("");
  const [phone, setPhone] = useState(familyPhone() ?? "");
  const [otpCode, setOtpCode] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [dob, setDob] = useState("");
  const [sex, setSex] = useState<"M" | "F">("F");
  const [busy, setBusy] = useState(false);
  const [requests, setRequests] = useState<FamilyRegistrationResponse[]>([]);
  const signedIn = familySignedIn();

  const loadRequests = useCallback(async () => {
    if (!signedIn) return;
    try {
      const rows = await phase3Client.listRegisterRequests();
      setRequests(rows);
    } catch {
      setRequests([]);
    }
  }, [signedIn]);

  useEffect(() => {
    void loadRequests();
  }, [loadRequests]);

  const sendOtp = async () => {
    if (!phone.trim()) {
      toast("Enter a 10-digit mobile number");
      return;
    }
    try {
      const res = await phase3Client.initiateRegisterRequestOtp(phone.trim());
      setOtpSent(true);
      toast(res.debug_otp ? `OTP sent (dev: ${res.debug_otp})` : "OTP sent");
    } catch {
      toast("Could not send OTP");
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!beneficiaryName.trim() || !phone.trim()) {
      toast("Enter beneficiary name and mobile number");
      return;
    }
    if (!signedIn && !otpCode.trim()) {
      toast("Verify mobile via OTP before submitting");
      return;
    }
    setBusy(true);
    try {
      await phase3Client.submitRegisterRequest({
        awc_id: awcId,
        category,
        beneficiary_name: beneficiaryName.trim(),
        guardian_name: guardianName.trim() || undefined,
        phone: phone.trim(),
        otp_code: otpCode.trim() || undefined,
        dob: dob || undefined,
        sex,
      });
      toast("Registration request submitted for AWW approval");
      setBeneficiaryName("");
      setGuardianName("");
      setOtpCode("");
      await loadRequests();
    } catch {
      toast("Could not submit registration request");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      <FamilyHeader />
      <Main>
        <SectionTitle icon="plus">Family Self-Registration</SectionTitle>
        <form onSubmit={(e) => void submit(e)} className="card flex flex-col gap-3 p-4">
          <label className="font-semibold">
            Anganwadi Centre
            <select
              className="field mt-1"
              value={awcId}
              onChange={(e) => setAwcId(e.target.value)}
            >
              {CENTRES.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.id})
                </option>
              ))}
            </select>
          </label>
          <label className="font-semibold">
            Category
            <select
              className="field mt-1"
              value={category}
              onChange={(e) =>
                setCategory(e.target.value as (typeof REG_CATEGORIES)[number])
              }
            >
              {REG_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label className="font-semibold">
            Beneficiary Name *
            <input
              type="text"
              className="field mt-1"
              value={beneficiaryName}
              onChange={(e) => setBeneficiaryName(e.target.value)}
            />
          </label>
          <label className="font-semibold">
            Guardian / Relative Name
            <input
              type="text"
              className="field mt-1"
              value={guardianName}
              onChange={(e) => setGuardianName(e.target.value)}
            />
          </label>
          <label className="font-semibold">
            Date of Birth
            <input
              type="date"
              className="field mt-1"
              value={dob}
              onChange={(e) => setDob(e.target.value)}
            />
          </label>
          <div className="flex gap-2">
            {(["F", "M"] as const).map((sx) => (
              <button
                key={sx}
                type="button"
                className={`min-h-[40px] flex-1 rounded-xl border font-bold ${
                  sex === sx ? "border-brand-dark bg-brand-soft" : "border-line"
                }`}
                onClick={() => setSex(sx)}
              >
                {sx === "F" ? "Female" : "Male"}
              </button>
            ))}
          </div>
          <label className="font-semibold">
            Mobile Number *
            <div className="mt-1 flex gap-2">
              <input
                type="tel"
                className="field flex-1"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
              {!signedIn && (
                <button
                  type="button"
                  className="min-h-[48px] rounded-xl border border-brand-dark px-3 font-bold"
                  onClick={() => void sendOtp()}
                >
                  VERIFY
                </button>
              )}
            </div>
          </label>
          {!signedIn && otpSent && (
            <label className="font-semibold">
              6-Digit OTP *
              <input
                type="text"
                maxLength={6}
                className="field mt-1"
                value={otpCode}
                onChange={(e) => setOtpCode(e.target.value.replace(/\D/g, ""))}
              />
            </label>
          )}
          <button type="submit" disabled={busy} className="btn-primary disabled:opacity-50">
            {busy ? "Submitting..." : "Submit Registration Request"}
          </button>
        </form>

        {requests.length > 0 && (
          <>
            <SectionTitle icon="list">Submitted Requests</SectionTitle>
            <div className="flex flex-col gap-2">
              {requests.map((r) => (
                <div key={r.request_id} className="card flex items-center justify-between p-3">
                  <div>
                    <p className="font-bold">{r.category}</p>
                    <p className="text-sm text-muted">
                      {r.awc_id} · {r.request_id}
                    </p>
                  </div>
                  <span className="rounded-full bg-brand-soft px-3 py-1 text-xs font-bold">
                    {r.status}
                  </span>
                </div>
              ))}
            </div>
          </>
        )}
      </Main>
      {signedIn && <FamilyNav active={null} />}
    </div>
  );
}

export function FamilyVerifyPage() {
  const { toast } = useStitch();
  const [kyc, setKyc] = useState<KycStatusResponse | null>(null);
  const [nominees, setNominees] = useState<NomineeResponse[]>([]);
  const [idType, setIdType] = useState<"AADHAAR" | "ABHA">("ABHA");
  const [idNumber, setIdNumber] = useState("");
  const [otp, setOtp] = useState("");
  const [otpSent, setOtpSent] = useState(false);
  const [biometricConsent, setBiometricConsent] = useState(false);
  const [nomName, setNomName] = useState("");
  const [nomPhone, setNomPhone] = useState("");
  const [nomRelation, setNomRelation] = useState("Grandmother");

  const loadKyc = useCallback(async () => {
    try {
      const [k, n] = await Promise.all([
        phase3Client.getBeneficiaryKyc(),
        phase3Client.listNominees(),
      ]);
      setKyc(k);
      setNominees(n);
    } catch {
      setKyc(null);
    }
  }, []);

  useEffect(() => {
    void loadKyc();
  }, [loadKyc]);

  const sendKycOtp = async () => {
    try {
      const res = await phase3Client.initiateKycOtp({ id_type: idType, id_number: idNumber });
      setOtpSent(true);
      toast(res.debug_otp ? `KYC OTP sent (dev: ${res.debug_otp})` : "KYC OTP sent");
    } catch {
      toast("Invalid Aadhaar (12 digits) or ABHA (14 digits)");
    }
  };

  const verifyKyc = async () => {
    try {
      const res = await phase3Client.verifyKycOtp({ id_type: idType, id_number: idNumber, otp });
      setKyc(res);
      setOtpSent(false);
      setOtp("");
      toast("e-KYC verified");
    } catch {
      toast("Invalid or expired OTP");
    }
  };

  const handleFrs = async (dataUrl: string) => {
    if (!biometricConsent) {
      toast("Please check biometric consent before FRS enrollment");
      return;
    }
    try {
      let mediaId = "MED-FRS-MOCK";
      if (apiClient.getMode() === "live") {
        const b64 = dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl;
        const up = await apiClient.post<{ media_id: string }>("/api/v1/media/upload", {
          purpose: "FRS",
          entity_type: "BENEFICIARY_KYC",
          entity_id: kyc?.account_id ?? "ACC",
          content_type: "image/jpeg",
          data_base64: b64,
        });
        mediaId = up.media_id;
      }
      const res = await phase3Client.enrollFrs({
        frs_media_id: mediaId,
        biometric_consent_given: true,
      });
      setKyc(res);
      toast("FRS photo enrolled");
    } catch {
      toast("Could not enroll FRS photo");
    }
  };

  const handleAddNominee = async () => {
    if (!nomName.trim() || !nomPhone.trim()) return;
    try {
      await phase3Client.addNominee({
        nominee_name: nomName.trim(),
        nominee_phone: nomPhone.trim(),
        relation: nomRelation,
      });
      setNomName("");
      setNomPhone("");
      toast("Authorized nominee added");
      await loadKyc();
    } catch {
      toast("Could not add nominee");
    }
  };

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      <FamilyHeader />
      <Main>
        <SectionTitle icon="shield">e-KYC &amp; Face Verification (FRS)</SectionTitle>
        <section className="card flex flex-col gap-3 p-4">
          {kyc?.ekyc_verified_at && (
            <p className="text-sm font-bold text-ok">
              Verified: {kyc.id_type} ••••{kyc.id_last4}
            </p>
          )}
          <div className="flex gap-2">
            {(["ABHA", "AADHAAR"] as const).map((tp) => (
              <button
                key={tp}
                type="button"
                className={`min-h-[40px] flex-1 rounded-xl border font-bold ${
                  idType === tp ? "border-brand-dark bg-brand-soft" : "border-line"
                }`}
                onClick={() => setIdType(tp)}
              >
                {tp}
              </button>
            ))}
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              className="field flex-1"
              placeholder={idType === "AADHAAR" ? "12-digit Aadhaar" : "14-digit ABHA"}
              value={idNumber}
              onChange={(e) => setIdNumber(e.target.value)}
            />
            <button
              type="button"
              className="min-h-[48px] rounded-xl border border-brand-dark px-3 font-bold"
              onClick={() => void sendKycOtp()}
            >
              Send OTP
            </button>
          </div>
          {otpSent && (
            <div className="flex gap-2">
              <input
                type="text"
                maxLength={6}
                className="field flex-1"
                placeholder="6-digit OTP"
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
              />
              <button type="button" className="btn-primary px-4" onClick={() => void verifyKyc()}>
                Verify
              </button>
            </div>
          )}
        </section>

        <section className="card flex flex-col gap-3 p-4">
          <h3 className="font-bold">Face Recognition (FRS)</h3>
          {kyc?.frs_enrolled_at && (
            <p className="text-sm font-bold text-ok">FRS Enrolled</p>
          )}
          <label className="flex items-center gap-2 text-sm font-semibold">
            <input
              type="checkbox"
              className="h-5 w-5"
              checked={biometricConsent}
              onChange={(e) => setBiometricConsent(e.target.checked)}
            />
            I give explicit biometric consent for FRS ration verification.
          </label>
          <label className="flex min-h-[52px] cursor-pointer items-center justify-center rounded-lg bg-primary px-4 font-semibold text-on-primary">
            <input
              type="file"
              accept="image/*"
              capture="user"
              className="sr-only"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (!file) return;
                const reader = new FileReader();
                reader.onload = () => {
                  if (typeof reader.result === "string") {
                    const submitPhoto = (dataUrl: string) => void handleFrs(dataUrl);
                    submitPhoto(reader.result);
                  }
                };
                reader.readAsDataURL(file);
              }}
            />
            Start Face Verification (FRS)
          </label>
        </section>

        <SectionTitle icon="people">Authorized Ration Nominee</SectionTitle>
        <section className="card flex flex-col gap-3 p-4">
          {nominees.map((n) => (
            <div key={n.nominee_id} className="flex items-center justify-between border-b border-line pb-2">
              <div>
                <p className="font-bold">{n.nominee_name}</p>
                <p className="text-sm text-muted">
                  {n.relation} · ••••{n.nominee_phone_last4}
                </p>
              </div>
              <button
                type="button"
                className="text-sm font-bold text-danger"
                onClick={() =>
                  void phase3Client.deleteNominee(n.nominee_id).then(() => loadKyc())
                }
              >
                Remove
              </button>
            </div>
          ))}
          <input
            type="text"
            className="field"
            placeholder="Nominee full name"
            value={nomName}
            onChange={(e) => setNomName(e.target.value)}
          />
          <input
            type="tel"
            className="field"
            placeholder="Nominee 10-digit mobile"
            value={nomPhone}
            onChange={(e) => setNomPhone(e.target.value)}
          />
          <input
            type="text"
            className="field"
            placeholder="Relation (e.g. Grandmother)"
            value={nomRelation}
            onChange={(e) => setNomRelation(e.target.value)}
          />
          <button type="button" className="btn-primary" onClick={() => void handleAddNominee()}>
            Add Authorized Nominee
          </button>
        </section>
      </Main>
      <FamilyNav active="verify" />
    </div>
  );
}

export function FamilyHelpPage() {
  const { toast } = useStitch();
  const dateText = useDateText();
  const [tickets, setTickets] = useState<GrievanceTicketResponse[]>([]);
  const [smsPrefs, setSmsPrefs] = useState<Record<string, boolean>>({});
  const [category, setCategory] = useState("THR_SHORTAGE");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);

  const loadHelp = useCallback(async () => {
    try {
      const [tks, prefs] = await Promise.all([
        phase3Client.listBeneficiaryGrievances(),
        phase3Client.getSmsPrefs(),
      ]);
      setTickets(tks);
      setSmsPrefs(prefs);
    } catch {
      setTickets([]);
    }
  }, []);

  useEffect(() => {
    void loadHelp();
  }, [loadHelp]);

  const submitTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (description.trim().length < 5) {
      toast("Please describe your issue (min 5 characters)");
      return;
    }
    setBusy(true);
    try {
      await phase3Client.submitGrievance({
        category,
        description: description.trim(),
        sms_updates: true,
      });
      setDescription("");
      toast("Grievance ticket submitted");
      await loadHelp();
    } catch {
      toast("Could not submit grievance");
    } finally {
      setBusy(false);
    }
  };

  const togglePref = async (key: string) => {
    const next = { ...smsPrefs, [key]: !smsPrefs[key] };
    setSmsPrefs(next);
    try {
      await phase3Client.updateSmsPrefs(next);
    } catch {
      toast("Could not update SMS preferences");
    }
  };

  return (
    <div className="mx-auto flex min-h-screen w-full max-w-[480px] flex-col bg-canvas">
      <FamilyHeader />
      <Main>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            className="btn-outline"
            onClick={() => callPhone(ASHA_PHONE)}
          >
            <Icon name="phone" />
            Call ASHA
          </button>
          <button
            type="button"
            className="btn-outline"
            onClick={() => callPhone(SUPERVISOR_PHONE)}
          >
            <Icon name="phone" />
            Call Supervisor
          </button>
        </div>

        <SectionTitle icon="warning">Report a Grievance</SectionTitle>
        <form onSubmit={(e) => void submitTicket(e)} className="card flex flex-col gap-3 p-4">
          <select
            className="field"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="THR_SHORTAGE">THR / Ration Shortage</option>
            <option value="QUALITY_ISSUE">Food Quality Issue</option>
            <option value="CENTRE_CLOSED">Centre Closed</option>
            <option value="GROWTH_MONITORING">Growth Monitoring</option>
            <option value="BEHAVIOUR">Staff Behaviour</option>
            <option value="OTHER">Other</option>
          </select>
          <textarea
            rows={3}
            className="field"
            placeholder="Describe your issue..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <button type="submit" disabled={busy} className="btn-primary disabled:opacity-50">
            {busy ? "Submitting..." : "Submit Grievance"}
          </button>
        </form>

        <SectionTitle icon="list">My Grievance Tickets</SectionTitle>
        {tickets.map((t) => (
          <section key={t.ticket_id} className="card flex flex-col gap-2 p-4">
            <div className="flex items-center justify-between">
              <span className="font-bold">{t.category}</span>
              <span className="rounded-full bg-brand-soft px-3 py-1 text-xs font-bold">
                {t.status}
              </span>
            </div>
            <p className="text-sm">{t.description}</p>
            <p className="text-xs text-muted">
              {t.ticket_id} · {dateText(t.created_at)}
            </p>
            {t.timeline_json.length > 0 && (
              <div className="border-t border-line pt-2 text-xs text-muted">
                {t.timeline_json.map((ev, i) => (
                  <p key={i}>
                    • {String(ev.event)} ({String(ev.at ?? "").slice(0, 10)})
                    {ev.note ? ` — ${String(ev.note)}` : ""}
                  </p>
                ))}
              </div>
            )}
          </section>
        ))}

        <SectionTitle icon="phone">SMS Notification Preferences</SectionTitle>
        <section className="card flex flex-col gap-2 p-4">
          {Object.entries(smsPrefs).map(([k, v]) => (
            <label key={k} className="flex items-center justify-between font-semibold">
              <span>{k.replace(/_/g, " ")}</span>
              <input
                type="checkbox"
                className="h-5 w-5"
                checked={Boolean(v)}
                onChange={() => void togglePref(k)}
              />
            </label>
          ))}
        </section>
      </Main>
      <FamilyNav active="help" />
    </div>
  );
}
