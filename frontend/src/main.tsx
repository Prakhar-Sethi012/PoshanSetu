import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter, MemoryRouter } from "react-router-dom";
import App from "./App";
import { AuthProvider } from "./core/auth/AuthContext";
import { SettingsProvider } from "./core/settings/SettingsContext";
import { ToastProvider } from "./core/ui/Toast";
import { installGlobalButtonHaptics } from "./core/ui/haptics";
import "./i18n";
import "./index.css";

// The shareable prototype is one page inside a frame, so it cannot use real addresses.
const Router = import.meta.env.VITE_PROTOTYPE === "1" ? MemoryRouter : BrowserRouter;

installGlobalButtonHaptics();

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <Router>
      <SettingsProvider>
        <ToastProvider>
          <AuthProvider>
            <App />
          </AuthProvider>
        </ToastProvider>
      </SettingsProvider>
    </Router>
  </React.StrictMode>
);
