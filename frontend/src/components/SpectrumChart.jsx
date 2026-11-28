import { useEffect, useRef } from "react";

export default function SpectrumChart({ bins = { hz: [], power: [] } }) {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const draw = () => {
      const ctx = canvas.getContext("2d");
      const dpr = window.devicePixelRatio || 1;
      const { width, height } = canvas.getBoundingClientRect();
      canvas.width = Math.max(1, Math.floor(width * dpr));
      canvas.height = Math.max(1, Math.floor(height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = "#0a0a0c";
      ctx.fillRect(0, 0, width, height);
      const hz = bins.hz || [];
      const power = bins.power || [];
      if (!hz.length) return;
      const n = hz.length;
      const gap = 1;
      const bw = Math.max(1, (width - gap * n) / n);
      const peakI = power.reduce((best, v, i) => (v > power[best] ? i : best), 0);
      power.forEach((p, i) => {
        const h = p * (height - 6);
        ctx.fillStyle = i === peakI ? "#34d399" : "rgba(228,228,231,0.45)";
        ctx.fillRect(i * (bw + gap), height - h, bw, h);
      });
    };
    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(canvas);
    return () => ro.disconnect();
  }, [bins]);

  const peakHz = (() => {
    const hz = bins.hz || [];
    const power = bins.power || [];
    if (!hz.length) return 0;
    const i = power.reduce((best, v, idx) => (v > power[best] ? idx : best), 0);
    return hz[i] || 0;
  })();

  return (
    <div className="panel p-4">
      <div className="mb-2 flex items-center justify-between text-[10px] text-zinc-500">
        <span className="font-medium text-zinc-300">FFT power 0.75–3.0 Hz</span>
        <span className="font-mono text-verified">{peakHz ? `${(peakHz * 60).toFixed(0)} BPM peak` : "No peak"}</span>
      </div>
      <canvas ref={ref} className="panel-inset h-24 w-full" />
    </div>
  );
}