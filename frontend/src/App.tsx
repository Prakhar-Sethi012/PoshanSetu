import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, Outlet, Route, Routes, useLocation, useNavigationType } from "react-router-dom";
import type { Role } from "./api/types";
import { useAuth } from "./core/auth/AuthContext";
import { rememberPath } from "./core/help";
import { Main, Screen } from "./core/ui/layout";
import {
  FamilyHelpPage,
  FamilyRegisterPage,
  FamilyServicesPage,
  FamilyVerifyPage,
} from "./portals/citizen/CitizenPages";
import { FamilyLoginPage, FamilyOnly } from "./portals/citizen/FamilyLogin";
import AckPage from "./portals/entry/AckPage";
import DemoPage from "./portals/entry/DemoPage";
import LandingPage from "./portals/entry/LandingPage";
import LoginPage from "./portals/entry/LoginPage";
import ResetPasswordPage from "./portals/entry/ResetPasswordPage";
import AddBeneficiaryPage from "./portals/frontline/aww/AddBeneficiaryPage";
import BeneficiariesPage from "./portals/frontline/aww/BeneficiariesPage";
import BeneficiaryListPage from "./portals/frontline/aww/BeneficiaryListPage";
import DailyTrackPage from "./portals/frontline/aww/DailyTrackPage";
import DashboardPage from "./portals/frontline/aww/DashboardPage";
import {
  CategoryChangesPage,
  MigrationPage,
  MoveToLactatingPage,
  TenurePage,
} from "./portals/frontline/aww/MovePages";
import { ChildIdsPage, UpdateAddressPage, UpdateMobilePage } from "./portals/frontline/aww/ExtraPages";
import ProfilePage, { ProfileEditPage } from "./portals/frontline/aww/ProfilePage";
import { AddOtherPage, AddPregnantPage, AddTypePage } from "./portals/frontline/aww/RegisterPages";
import SettingsPage from "./portals/frontline/aww/SettingsPage";
import WomanPage from "./portals/frontline/aww/WomanPage";
import { CasePage, CloseCasePage, ReferralPage, VisitPage } from "./portals/frontline/CasePages";
import { ChildCardPage, ChildProfilePage, FindAbhaPage, VerifyPage } from "./portals/frontline/ChildPages";
import ConsentPage from "./portals/frontline/ConsentPage";
import { GrowthChildPage, GrowthPage } from "./portals/frontline/GrowthPages";
import { NewbornPage, PregnantPage } from "./portals/frontline/MaternalPages";
import { MeasurePage } from "./portals/frontline/MeasurePages";
import { HelpPage, OutboxPage } from "./portals/frontline/MorePages";
import { CosignPage, GiveRationPage, RationConfirmPage } from "./portals/frontline/RationPages";
import { HomeVisitPage, HomeVisitsPage } from "./portals/frontline/VisitPages";
import WorklistPage from "./portals/frontline/WorklistPage";
import {
  FieldVisitPage,
  IncentivesPage,
  OversightPage,
  StaffPage,
  VisitLogsPage,
  WatchPage,
} from "./portals/oversight/cdpo/CdpoMorePages";
import { CdpoHome, StockPage } from "./portals/oversight/cdpo/CdpoPages";
import {
  CentreReportListPage,
  CentreReportPage,
  CentreVisitPage,
  CompareCentresPage,
} from "./portals/oversight/supervisor/CentreReportPages";
import { DpoHome, RecordsPage } from "./portals/oversight/dpo/DpoPages";
import { ArrivalPage, DischargePage, InboxPage, OfficerCasePage } from "./portals/oversight/phc/PhcPages";
import {
  PacketQrPage,
  QualityPage,
  RationReportPage,
  SameChildCheckPage,
  SameChildPage,
  SupervisorHome,
  UploadPage,
} from "./portals/oversight/supervisor/SupervisorPages";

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
const EVERYONE: Role[] = ["AWW", "ASHA", "SUPERVISOR", "PHC_MO", "CDPO", "DPO"];

/** Someone on a page their role may not use goes to their own home. */
function RoleOnly({ roles }: { roles: Role[] }) {
  const { principal, ready } = useAuth();
  if (!ready) return <Loading />;
  if (!principal) return <Navigate to="/" replace />;
  return roles.includes(principal.role) ? <Outlet /> : <Navigate to="/home" replace />;
}

function HomePage() {
  const { principal } = useAuth();
  switch (principal?.role) {
    case "ASHA":
      return <WorklistPage asha />;
    case "SUPERVISOR":
      return <SupervisorHome />;
    case "PHC_MO":
      return <InboxPage />;
    case "CDPO":
      return <CdpoHome />;
    case "DPO":
      return <DpoHome />;
    default:
      return <DashboardPage />;
  }
}

function CaseRoute() {
  const { principal } = useAuth();
  return principal && FRONTLINE.includes(principal.role) ? <CasePage /> : <OfficerCasePage />;
}

function ScrollToTop() {
  const { pathname } = useLocation();
  const kind = useNavigationType();
  useEffect(() => {
    rememberPath(pathname, kind);
    // Braces matter: newer browsers return a promise here, which React would call as a clean-up.
    void window.scrollTo(0, 0);
  }, [pathname, kind]);
  return null;
}

export default function App() {
  return (
    <>
      <ScrollToTop />
      <Routes>
        <Route path="/family/register" element={<FamilyRegisterPage />} />
        <Route path="/family/login" element={<FamilyLoginPage />} />
        <Route path="/family/services" element={<FamilyOnly><FamilyServicesPage /></FamilyOnly>} />
        <Route path="/family/verify" element={<FamilyOnly><FamilyVerifyPage /></FamilyOnly>} />
        <Route path="/family/help" element={<FamilyHelpPage />} />
        <Route path="/ack/:token" element={<AckPage />} />
        <Route path="/help" element={<HelpPage />} />
        <Route path="/demo" element={<DemoPage />} />
        <Route element={<SignedOutOnly />}>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login/:persona" element={<LoginPage />} />
          <Route path="/reset-password/:persona" element={<ResetPasswordPage />} />
        </Route>
        <Route element={<RoleOnly roles={EVERYONE} />}>
          <Route path="/home" element={<HomePage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/profile/edit" element={<ProfileEditPage />} />
          <Route path="/profile/mobile" element={<UpdateMobilePage />} />
          <Route path="/profile/address" element={<UpdateAddressPage />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
        <Route element={<RoleOnly roles={["AWW", "ASHA", "SUPERVISOR", "PHC_MO", "CDPO"]} />}>
          <Route path="/cases/:caseId" element={<CaseRoute />} />
        </Route>
        <Route element={<RoleOnly roles={["SUPERVISOR", "PHC_MO", "CDPO"]} />}>
          <Route path="/inbox" element={<InboxPage />} />
        </Route>
        <Route element={<RoleOnly roles={["SUPERVISOR", "PHC_MO"]} />}>
          <Route path="/arrival" element={<ArrivalPage />} />
          <Route path="/cases/:caseId/discharge" element={<DischargePage />} />
        </Route>
        <Route element={<RoleOnly roles={["SUPERVISOR", "CDPO"]} />}>
          <Route path="/same-child" element={<SameChildPage />} />
          <Route path="/same-child/:reviewId" element={<SameChildCheckPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/packet-qr" element={<PacketQrPage />} />
          <Route path="/ration-report" element={<RationReportPage />} />
          <Route path="/centre-report" element={<CentreReportListPage />} />
          <Route path="/centre-report/:awc" element={<CentreReportPage />} />
          <Route path="/centre-visit/:awc" element={<CentreVisitPage />} />
          <Route path="/centre-compare" element={<CompareCentresPage />} />
        </Route>
        <Route element={<RoleOnly roles={["SUPERVISOR", "CDPO", "DPO"]} />}>
          <Route path="/quality" element={<QualityPage />} />
          <Route path="/stock" element={<StockPage />} />
        </Route>
        <Route element={<RoleOnly roles={["CDPO"]} />}>
          <Route path="/summary" element={<OversightPage />} />
          <Route path="/watch" element={<WatchPage />} />
          <Route path="/field-visit" element={<FieldVisitPage />} />
          <Route path="/visit-logs" element={<VisitLogsPage />} />
          <Route path="/rewards" element={<IncentivesPage />} />
          <Route path="/staff" element={<StaffPage />} />
        </Route>
        <Route element={<RoleOnly roles={["CDPO", "DPO"]} />}>
          <Route path="/records" element={<RecordsPage />} />
        </Route>
        <Route element={<RoleOnly roles={FRONTLINE} />}>
          <Route path="/child/:pid" element={<ChildProfilePage />} />
          <Route path="/child/:pid/measure" element={<MeasurePage />} />
          <Route path="/child/:pid/card" element={<ChildCardPage />} />
          <Route path="/child/:pid/consent" element={<ConsentPage />} />
          <Route path="/child/:pid/verify" element={<VerifyPage />} />
          <Route path="/child/:pid/abha" element={<FindAbhaPage />} />
          <Route path="/cases/:caseId/referral" element={<ReferralPage />} />
          <Route path="/cases/:caseId/close" element={<CloseCasePage />} />
          <Route path="/cases/:caseId/visit" element={<VisitPage />} />
          <Route path="/pregnant" element={<PregnantPage />} />
          <Route path="/newborn" element={<NewbornPage />} />
          <Route path="/outbox" element={<OutboxPage />} />
          <Route path="/child-ids" element={<ChildIdsPage />} />
          <Route path="/visits" element={<HomeVisitsPage />} />
          <Route path="/home-visit/:caseId" element={<HomeVisitPage />} />
          <Route path="/growth" element={<GrowthPage />} />
          <Route path="/growth/:pid" element={<GrowthChildPage />} />
        </Route>
        <Route element={<RoleOnly roles={["ASHA"]} />}>
          <Route path="/ration-check" element={<CosignPage />} />
        </Route>
        <Route element={<RoleOnly roles={["AWW"]} />}>
          <Route path="/worklist" element={<WorklistPage />} />
          <Route path="/beneficiaries" element={<BeneficiariesPage />} />
          <Route path="/beneficiaries/list/:category" element={<BeneficiaryListPage />} />
          <Route path="/beneficiaries/woman/:id" element={<WomanPage />} />
          <Route path="/beneficiaries/add" element={<AddTypePage />} />
          <Route path="/beneficiaries/add/child" element={<AddBeneficiaryPage />} />
          <Route path="/beneficiaries/add/pregnant" element={<AddPregnantPage />} />
          <Route path="/beneficiaries/add/:kind" element={<AddOtherPage />} />
          <Route path="/migration" element={<MigrationPage />} />
          <Route path="/move-to-lactating" element={<MoveToLactatingPage />} />
          <Route path="/category-changes" element={<CategoryChangesPage />} />
          <Route path="/service-end" element={<TenurePage />} />
          <Route path="/ration" element={<GiveRationPage />} />
          <Route path="/ration/:id" element={<RationConfirmPage />} />
          <Route path="/daily-track" element={<DailyTrackPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}
