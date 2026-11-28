import { Zap } from "lucide-react";

export default function FlashChallenge({ running, result, onRun }) {
  const passed = result?.passed;
  return (
    <div className="panel p-4">
      <div className="mb-2 text-[10px] font-medium text-zinc-300">Adversarial illumination probe</div>
      <button
        type="button"
        disabled={running}
        onClick={onRun}
        className="btn-primary flex w-full items-center justify-center gap-2 py-2.5 disabled:opacity-50"
      >
        <Zap size={14} />
        {running ? "Flashing cyan → amber" : "Run 2s screen-flash challenge"}
      </button>
      {result?.reason === "insufficient_samples" ? (
        <div className="mt-2 font-mono text-[11px] text-caution">Probe inconclusive — keep both cheeks in view and retry</div>
      ) : result ? (
        <div className={`mt-2 font-mono text-[11px] ${passed ? "text-verified" : "text-alert"}`}>
          {passed ? "Cheek chrominance locked to flash" : "No flash reflectance — synthetic / replay"}
          <span className="ml-2 text-zinc-500">Δ(B/R) {Number(result.score || 0).toFixed(2)}%</span>
        </div>
      ) : (
        <p className="mt-2 text-[10px] leading-relaxed text-zinc-500">
          Pulses the viewport cyan then amber. Living skin must return a matching malar RGB delta; deepfake and file replay will not.
        </p>
      )}
    </div>
  );
}