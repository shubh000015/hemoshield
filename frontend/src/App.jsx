import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

const LandingPage = lazy(() => import("./pages/LandingPage.jsx"));
const VerifyApp = lazy(() => import("./VerifyApp.jsx"));
const VoiceGuardPage = lazy(() => import("./pages/VoiceGuardPage.jsx"));
const ThreatLensPage = lazy(() => import("./pages/ThreatLensPage.jsx"));

function RouteFallback({ label }) {
  return (
    <div className="flex h-full min-h-screen items-center justify-center bg-[#0f110d] font-mono text-sm text-zinc-400">
      {label}
    </div>
  );
}

export default function App() {
  return (
    <div className="h-full min-h-0 w-full">
      <BrowserRouter>
        <Routes>
          <Route
            path="/"
            element={
              <Suspense fallback={<RouteFallback label="Loading HemoShield…" />}>
                <LandingPage />
              </Suspense>
            }
          />
          <Route
            path="/verify"
            element={
              <Suspense fallback={<RouteFallback label="Loading workstation…" />}>
                <VerifyApp />
              </Suspense>
            }
          />
          <Route
            path="/voice"
            element={
              <Suspense fallback={<RouteFallback label="Loading VoiceGuard…" />}>
                <VoiceGuardPage />
              </Suspense>
            }
          />
          <Route
            path="/threat"
            element={
              <Suspense fallback={<RouteFallback label="Loading Threat Lens…" />}>
                <ThreatLensPage />
              </Suspense>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </div>
  );
}