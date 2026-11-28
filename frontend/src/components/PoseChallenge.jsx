import { RotateCcw } from "lucide-react";

export default function PoseChallenge({ pose, running, onTurnLeft, onTurnRight }) {
  const passed = pose?.passed || pose?.result?.passed;
  return (
    <div className="panel p-4">
      <div className="mb-2 text-[10px] font-medium text-zinc-300">Active pose liveness</div>
      <div className="flex gap-2">
        <button type="button" disabled={running} onClick={onTurnLeft} className="btn-ghost flex flex-1 justify-center gap-1 disabled:opacity-50">
          <RotateCcw size={12} /> Turn left
        </button>
        <button type="button" disabled={running} onClick={onTurnRight} className="btn-ghost flex flex-1 justify-center gap-1 disabled:opacity-50">
          Turn right
        </button>
      </div>
      {passed ? (
        <div className="mt-2 font-mono text-[11px] text-verified">Pose challenge passed</div>
      ) : pose?.active ? (
        <div className="mt-2 font-mono text-[11px] text-caution">Turn your head as prompted</div>
      ) : (
        <p className="mt-2 text-[10px] text-zinc-500">Required under KYC / proctor policies.</p>
      )}
    </div>
  );
}