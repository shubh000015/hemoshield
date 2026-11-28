import { useEffect, useRef } from "react";

export default function PulseWaveform({ waveform = [] }) {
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
      ctx.strokeStyle = "rgba(255,255,255,0.06)";
      ctx.lineWidth = 1;
      for (let i = 1; i < 4; i++) {
        const y = (height / 4) * i;
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }
      if (!waveform.length) return;
      const n = waveform.length;
      ctx.beginPath();
      waveform.forEach((v, i) => {
        const x = (i / Math.max(1, n - 1)) * width;
        const y = height * 0.5 - v * height * 0.38;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });
      ctx.strokeStyle = "#e4e4e7";
      ctx.shadowColor = "rgba(255,255,255,0.35)";
      ctx.shadowBlur = 6;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    };
    draw();
    const ro = new ResizeObserver(draw);
    ro.observe(canvas);
    return () => ro.disconnect();
  }, [waveform]);

  return (
    <div className="panel p-4">
      <div className="mb-2 flex items-center justify-between text-[10px] text-zinc-500">
        <span className="font-medium text-zinc-300">Photoplethysmographic wave</span>
        <span className="font-mono">120 samples</span>
      </div>
      <canvas ref={ref} className="panel-inset h-28 w-full" />
    </div>
  );
}