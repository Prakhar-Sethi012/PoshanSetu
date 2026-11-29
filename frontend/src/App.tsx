import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import type { Role } from "./api/types";
import { useAuth } from "./core/auth/AuthContext";
import { Main, Screen } from "./core/ui/layout";
import AckPage from "./portals/entry/AckPage";
import DemoPage from "./portals/entry/DemoPage";
import { ForFamiliesPage, OtherRolePage } from "./portals/entry/InfoPages";
import LandingPage from "./portals/entry/LandingPage";
import LoginPage from "./portals/entry/LoginPage";
import ResetPasswordPage from "./portals/entry/ResetPasswordPage";
import AddBeneficiaryPage from "./portals/frontline/aww/AddBeneficiaryPage";
import BeneficiariesPage from "./portals/frontline/aww/BeneficiariesPage";
import BeneficiaryListPage from "./portals/frontline/aww/BeneficiaryListPage";
import DailyTrackPage from "./portals/frontline/aww/DailyTrackPage";
import DashboardPage from "./portals/frontline/aww/DashboardPage";
import ProfilePage from "./portals/frontline/aww/ProfilePage";
import { AddOtherPage, AddPregnantPage, AddTypePage } from "./portals/frontline/aww/RegisterPages";
import SettingsPage from "./portals/frontline/aww/SettingsPage";
import { CasePage, CloseCasePage, ReferralPage, VisitPage } from "./portals/frontline/CasePages";
import { ChildCardPage, ChildProfilePage, FindAbhaPage, VerifyPage } from "./portals/frontline/ChildPages";
import ConsentPage from "./portals/frontline/ConsentPage";
import { NewbornPage, PregnantPage } from "./portals/frontline/MaternalPages";
import { AppetitePage, MeasurePage, VoicePage } from "./portals/frontline/MeasurePages";
import { HelpPage, OutboxPage } from "./portals/frontline/MorePages";
import { CosignPage, GiveRationPage, RationConfirmPage } from "./portals/frontline/RationPages";
import WorklistPage from "./portals/frontline/WorklistPage";

function Loading() {
  const { t } = useTranslation("common");
  return (
    <Screen>
      <Main>
        <p role="status">{t("ui.loading")}</p>
      </Main>
    </Screen>
  );
}

/** Signed-out pages; someone already signed in goes straight to their home. */
function SignedOutOnly() {
  const { principal, ready } = useAuth();
  if (!ready) return <Loading />;
  return principal ? <Navigate to="/home" replace /> : <Outlet />;
}

const FRONTLINE: Role[] = ["AWW", "ASHA"];

/** Roles with no portal yet get a notice; a frontline role on the other's page goes home. */
function RoleOnly({ roles }: { roles: Role[] }) {
  const { principal, ready } = useAuth();
  if (!ready) return <Loading />;
  if (!principal) return <Navigate to="/" replace />;
  if (roles.includes(principal.role)) return <Outlet />;
  return FRONTLINE.includes(principal.role) ? <Navigate to="/home" replace /> : <OtherRolePage />;
}

function HomePage() {
  const { principal } = useAuth();
  return principal?.role === "ASHA" ? <WorklistPage asha /> : <DashboardPage />;
}

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => {
    // Braces matter: newer browsers return a promise here, which React would call as a clean-up.
    void window.scrollTo(0, 0);
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <>
      <ScrollToTop />
      <Routes>
        <Route path="/for-families" element={<ForFamiliesPage />} />
        <Route path="/ack/:token" element={<AckPage />} />
        <Route path="/help" element={<HelpPage />} />
        <Route path="/demo" element={<DemoPage />} />
        <Route element={<SignedOutOnly />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login/:persona" element={<LoginPage />} />
          <Route path="/reset-password/:persona" element={<ResetPasswordPage />} />
        </Route>
        <Route element={<RoleOnly roles={FRONTLINE} />}>
          <Route path="/home" element={<HomePage />} />
          <Route path="/child/:pid" element={<ChildProfilePage />} />
          <Route path="/child/:pid/measure" element={<MeasurePage />} />
          <Route path="/child/:pid/voice" element={<VoicePage />} />
          <Route path="/child/:pid/card" element={<ChildCardPage />} />
          <Route path="/child/:pid/consent" element={<ConsentPage />} />
          <Route path="/child/:pid/verify" element={<VerifyPage />} />
          <Route path="/child/:pid/abha" element={<FindAbhaPage />} />
          <Route path="/cases/:caseId" element={<CasePage />} />
          <Route path="/cases/:caseId/referral" element={<ReferralPage />} />
          <Route path="/cases/:caseId/close" element={<CloseCasePage />} />
          <Route path="/cases/:caseId/visit" element={<VisitPage />} />
          <Route path="/appetite" element={<AppetitePage />} />
          <Route path="/pregnant" element={<PregnantPage />} />
          <Route path="/newborn" element={<NewbornPage />} />
          <Route path="/outbox" element={<OutboxPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
        <Route element={<RoleOnly roles={["ASHA"]} />}>
          <Route path="/ration-check" element={<CosignPage />} />
        </Route>
        <Route element={<RoleOnly roles={["AWW"]} />}>
          <Route path="/worklist" element={<WorklistPage />} />
          <Route path="/beneficiaries" element={<BeneficiariesPage />} />
          <Route path="/beneficiaries/list/:category" element={<BeneficiaryListPage />} />
          <Route path="/beneficiaries/add" element={<AddTypePage />} />
          <Route path="/beneficiaries/add/child" element={<AddBeneficiaryPage />} />
          <Route path="/beneficiaries/add/pregnant" element={<AddPregnantPage />} />
          <Route path="/beneficiaries/add/:kind" element={<AddOtherPage />} />
          <Route path="/ration" element={<GiveRationPage />} />
          <Route path="/ration/:id" element={<RationConfirmPage />} />
          <Route path="/daily-track" element={<DailyTrackPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
