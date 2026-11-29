import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";
import { useAuth } from "./core/auth/AuthContext";
import { Main, Screen } from "./core/ui/layout";
import { ForFamiliesPage, OtherRolePage } from "./portals/entry/InfoPages";
import LandingPage from "./portals/entry/LandingPage";
import LoginPage from "./portals/entry/LoginPage";
import ResetPasswordPage from "./portals/entry/ResetPasswordPage";
import AddBeneficiaryPage from "./portals/frontline/aww/AddBeneficiaryPage";
import BeneficiariesPage from "./portals/frontline/aww/BeneficiariesPage";
import DailyTrackPage from "./portals/frontline/aww/DailyTrackPage";
import DashboardPage from "./portals/frontline/aww/DashboardPage";
import ProfilePage from "./portals/frontline/aww/ProfilePage";
import SettingsPage from "./portals/frontline/aww/SettingsPage";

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

/** AWW pages. Other roles get a notice until their portal is built. */
function AwwOnly() {
  const { principal, ready } = useAuth();
  if (!ready) return <Loading />;
  if (!principal) return <Navigate to="/" replace />;
  return principal.role === "AWW" ? <Outlet /> : <OtherRolePage />;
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
        <Route element={<SignedOutOnly />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login/:persona" element={<LoginPage />} />
          <Route path="/reset-password/:persona" element={<ResetPasswordPage />} />
        </Route>
        <Route element={<AwwOnly />}>
          <Route path="/home" element={<DashboardPage />} />
          <Route path="/beneficiaries" element={<BeneficiariesPage />} />
          <Route path="/beneficiaries/add" element={<AddBeneficiaryPage />} />
          <Route path="/daily-track" element={<DailyTrackPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
