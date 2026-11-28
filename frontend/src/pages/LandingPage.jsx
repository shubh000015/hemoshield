import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, ArrowRight, CheckSquare, Crosshair } from "lucide-react";
import BotanicalHeroStage from "../landing/BotanicalHeroStage.jsx";
import "../landing/landing.css";

const INDICATORS = [
  { name: "Contactless pulse detection", icon: Activity },
  { name: "Real-time signal analysis", icon: Crosshair },
  { name: "Active replay detection", icon: CheckSquare },
];

export default function LandingPage() {
  const [phase, setPhase] = useState("loading");
  const [loaderVisible, setLoaderVisible] = useState(true);
  const loaderPanelRef = useRef(null);
  const loaderSvgRef = useRef(null);
  const loaderCounterRef = useRef(null);
  const loaderLabelRef = useRef(null);

  const loaderRefs = useMemo(
    () => ({
      loaderPanel: loaderPanelRef,
      loaderSvg: loaderSvgRef,
      loaderCounter: loaderCounterRef,
      loaderLabel: loaderLabelRef,
    }),
    []
  );

  const handleReady = useCallback(() => {
    setPhase("ready");
    if (loaderPanelRef.current) {
      loaderPanelRef.current.style.opacity = "0";
      window.setTimeout(() => setLoaderVisible(false), 650);
    }
  }, []);

  useEffect(() => {
    const t = window.setTimeout(() => {
      if (phase === "loading") handleReady();
    }, 28_000);
    return () => window.clearTimeout(t);
  }, [phase, handleReady]);

  return (
    <div className="landing-root" data-phase={phase}>
      <div className="landing-vignette" />
      <BotanicalHeroStage loaderRefs={loaderRefs} onReady={handleReady} />

      <header className="landing-nav">
        <Link to="/" className="landing-brand">
          HemoShield
        </Link>
      </header>

      {loaderVisible ? (
        <div ref={loaderPanelRef} className="landing-loader" aria-live="polite" aria-busy={phase === "loading"}>
          <svg ref={loaderSvgRef} className="landing-loader-ring" viewBox="-110 -110 220 220" />
          <div ref={loaderCounterRef} className="landing-loader-counter">
            000
          </div>
          <div ref={loaderLabelRef} className="landing-loader-label">
            66,000 dots
          </div>
        </div>
      ) : null}

      <main className="landing-hero">
        <section className="landing-hero-left">
          <h1 className="landing-headline">
            Your face can be faked.
            <br />
            <em>Your blood flow can&apos;t.</em>
          </h1>
          <p className="landing-description">
            AI can replicate facial texture and voice in real time. HemoShield measures subcutaneous micro-vascular pulse
            and blood absorption through remote photoplethysmography (rPPG), combined with presentation-attack detection and
            active challenges, to authenticate true human presence.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <Link to="/verify" className="landing-cta-primary">
              <span>Start scanning</span>
              <ArrowRight size={15} />
            </Link>
            <Link to="/voice" className="text-[13px] font-medium text-[#c9d4b8] hover:text-[#f0e5c8]">
              VoiceGuard
            </Link>
            <Link to="/threat" className="text-[13px] font-medium text-[#c9d4b8] hover:text-[#f0e5c8]">
              Threat Lens
            </Link>
          </div>
        </section>

        <aside className="landing-hero-right">
          <div className="landing-telemetry">
            <div className="landing-telemetry-title">Sub-surface telemetry</div>
            {INDICATORS.map(({ name, icon: Icon }) => (
              <div key={name} className="landing-indicator">
                <div className="flex h-[30px] w-[30px] shrink-0 items-center justify-center rounded-[10px] border border-[rgba(201,212,184,0.2)] bg-[rgba(201,212,184,0.08)] text-[#c9d4b8]">
                  <Icon size={15} />
                </div>
                <div className="landing-indicator-name">{name}</div>
              </div>
            ))}
          </div>
        </aside>
      </main>
    </div>
  );
}