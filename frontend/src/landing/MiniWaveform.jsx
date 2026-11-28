import { useEffect, useRef } from "react";

export default function MiniWaveform() {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let waveT = 0;
    let frame = 0;

    const draw = () => {
      const dpr = window.devicePixelRatio || 1;
      const w = (canvas.width = canvas.offsetWidth * dpr);
      const h = (canvas.height = canvas.offsetHeight * dpr);
      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = "#7fa8a3";
      ctx.lineWidth = 1.7 * dpr;
      ctx.beginPath();
      for (let x = 0; x < w; x++) {
        const progress = (x / w) * 12 + waveT;
        const fundamental = Math.sin(progress * 2.8);
        const dicrotic = Math.sin(progress * 5.6) * 0.35;
        const y = h / 2 + (fundamental + dicrotic) * (h * 0.32);
        if (x === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      waveT += 0.04;
      frame = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(frame);
  }, []);

  return <canvas ref={ref} aria-hidden="true" />;
}