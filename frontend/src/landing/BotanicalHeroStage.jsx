import { useEffect, useRef } from "react";
import { initBotanicalHero } from "./botanicalHero.js";

export default function BotanicalHeroStage({ loaderRefs, onReady }) {
  const stageRef = useRef(null);
  const onReadyRef = useRef(onReady);
  onReadyRef.current = onReady;

  useEffect(() => {
    const container = stageRef.current;
    if (!container) return undefined;

    let hero;
    try {
      hero = initBotanicalHero({
        container,
        loaderSvg: loaderRefs.loaderSvg?.current,
        loaderCounter: loaderRefs.loaderCounter?.current,
        loaderLabel: loaderRefs.loaderLabel?.current,
        loaderPanel: loaderRefs.loaderPanel?.current,
        onReady: () => onReadyRef.current?.(),
      });
    } catch (err) {
      console.error("Botanical hero failed to start:", err);
      onReadyRef.current?.();
      return undefined;
    }

    return () => hero.dispose();
    // Mount once; loader DOM refs are stable for the life of the landing page.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return <div ref={stageRef} className="landing-stage" aria-hidden="true" />;
}