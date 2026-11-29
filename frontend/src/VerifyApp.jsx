import { useCallback, useState } from "react";
import { useStream } from "./hooks/useStream.js";
import WorkstationHeader from "./components/WorkstationHeader.jsx";
import VideoPanel from "./components/VideoPanel.jsx";
import SyntheticRiskCard from "./components/SyntheticRiskCard.jsx";
import BpmReadout from "./components/BpmReadout.jsx";
import EvidencePanel from "./components/EvidencePanel.jsx";
import PolicySelector from "./components/PolicySelector.jsx";

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export default function VerifyApp() {
  const { data, connected, mode, fileName, error, policy, setPolicy, goLive, uploadVideo, send } = useStream();
  const [flash, setFlash] = useState(null);

  const runChallenge = useCallback(async () => {
    if (flash) return;
    setFlash("cyan");
    send({ type: "challenge", phase: "cyan" });
    await sleep(1000);
    setFlash("amber");
    send({ type: "challenge", phase: "amber" });
    await sleep(1000);
    setFlash(null);
    send({ type: "challenge", phase: "end" });
  }, [flash, send]);

  return (
    <div className="flex min-h-screen flex-col bg-night text-paper">
      {flash ? (
        <div className={`flash-wash ${flash}`}>
          <span>Face the screen · luma probe</span>
        </div>
      ) : null}
      <WorkstationHeader connected={connected} policy={policy} sessionId={data.session_id} verdict={data.verdict} />
      <main className="workstation-grid mx-auto grid w-full max-w-[1780px] flex-1 grid-cols-1 gap-5 p-4 sm:p-5 lg:min-h-0 lg:grid-cols-12 lg:overflow-hidden lg:p-6">
        <div className="flex min-h-0 flex-col overflow-auto lg:col-span-6">
          <VideoPanel
            data={data}
            connected={connected}
            mode={mode}
            fileName={fileName}
            onLive={() => goLive(policy)}
            onUpload={uploadVideo}
            onFlash={runChallenge}
          />
        </div>
        <div className="flex min-h-0 flex-col gap-4 overflow-auto lg:col-span-6">
          <SyntheticRiskCard
            verdict={data.verdict}
            antispoof={data.antispoof}
            deepfake={data.deepfake}
            pairs={data.pairs}
            coherence={data.coherence}
          />
          <PolicySelector value={policy} onChange={setPolicy} />
          <div className="panel p-4">
            <div className="mb-2 text-xs font-medium text-zinc-200">Physiological rPPG hemodynamic liveness</div>
            <BpmReadout bpm={data.bpm || 0} snr={data.snr || 0} status={data.status} compact embedded />
          </div>
          <EvidencePanel verdict={data.verdict} antispoof={data.antispoof} status={data.status} />
          {error ? (
            <div className="panel border-alert/30 bg-alert/5 p-3 font-mono text-[11px] leading-relaxed text-alert">{error}</div>
          ) : !connected ? (
            <p className="font-mono text-[11px] text-caution">Connecting to liveness engine…</p>
          ) : null}
        </div>
      </main>
    </div>
  );
}