import { useState } from "react";
import { Link, Route, Routes } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { apiClient } from "./api/client";
import type { LocaleCode } from "./api/types";

function PortalStub({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation("common");
  return (
    <section style={{ padding: "1rem", border: "1px solid #cbd5e1", borderRadius: 8 }}>
      <h2>{t(titleKey)}</h2>
      <p>{t("tagline")}</p>
    </section>
  );
}

export default function App() {
  const { t, i18n } = useTranslation("common");
  const [locale, setLocale] = useState<LocaleCode>("mr");
  const apiMode = apiClient.getMode();

  const handleLanguageChange = (nextLocale: LocaleCode) => {
    setLocale(nextLocale);
    apiClient.updateConfig({ locale: nextLocale });
    void i18n.changeLanguage(nextLocale);
  };

  return (
    <div style={{ fontFamily: "system-ui, sans-serif", maxWidth: 960, margin: "0 auto", padding: "1.5rem" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "1rem", flexWrap: "wrap" }}>
        <div>
          <h1 style={{ margin: 0 }}>{t("app_name")}</h1>
          <p style={{ margin: "0.25rem 0", color: "#475569" }}>{t("tagline")}</p>
        </div>

        <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
          <span
            style={{
              padding: "0.25rem 0.6rem",
              borderRadius: 999,
              background: apiMode === "mock" ? "#fef3c7" : "#dcfce7",
              color: apiMode === "mock" ? "#92400e" : "#166534",
              fontWeight: 600,
              fontSize: "0.85rem",
            }}
          >
            {t("api_mode")}: {apiMode.toUpperCase()}
          </span>

          <label>
            {t("language")}:{" "}
            <select
              value={locale}
              onChange={(e) => handleLanguageChange(e.target.value as LocaleCode)}
            >
              <option value="mr">मराठी (mr)</option>
              <option value="hi">हिन्दी (hi)</option>
              <option value="en">English (en)</option>
            </select>
          </label>
        </div>
      </header>

      <nav style={{ display: "flex", gap: "1rem", flexWrap: "wrap", margin: "1.25rem 0", paddingBottom: "0.75rem", borderBottom: "1px solid #e2e8f0" }}>
        <strong>{t("portals.frontline")}:</strong>
        <Link to="/frontline/aww">{t("portals.aww")}</Link>
        <Link to="/frontline/asha">{t("portals.asha")}</Link>
        <strong>{t("portals.oversight")}:</strong>
        <Link to="/oversight/supervisor">{t("portals.supervisor")}</Link>
        <Link to="/oversight/cdpo">{t("portals.cdpo")}</Link>
        <Link to="/oversight/phc">{t("portals.phc")}</Link>
        <Link to="/oversight/dpo">{t("portals.dpo")}</Link>
      </nav>

      <main>
        <Routes>
          <Route path="/" element={<PortalStub titleKey="portals.aww" />} />
          <Route path="/frontline/aww" element={<PortalStub titleKey="portals.aww" />} />
          <Route path="/frontline/asha" element={<PortalStub titleKey="portals.asha" />} />
          <Route path="/oversight/supervisor" element={<PortalStub titleKey="portals.supervisor" />} />
          <Route path="/oversight/cdpo" element={<PortalStub titleKey="portals.cdpo" />} />
          <Route path="/oversight/phc" element={<PortalStub titleKey="portals.phc" />} />
          <Route path="/oversight/dpo" element={<PortalStub titleKey="portals.dpo" />} />
        </Routes>
      </main>
    </div>
  );
}
