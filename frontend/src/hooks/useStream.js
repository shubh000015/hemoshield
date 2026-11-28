import { useCallback, useEffect, useRef, useState } from "react";

const EMPTY = {
  bpm: 0,
  snr: 0,
  coherence: 0,
  pairs: [0, 0, 0],
  status: "CALIBRATING",
  reason: "ACQUIRING",
  waveform: [],
  fft_bins: { hz: [], power: [] },
  elapsed: 0,
  face_detected: false,
  frame: null,
  challenge: { phase: "idle", active: false, result: null },
  quality: null,
  neural: null,
  verdict: null,
  antispoof: null,
  deepfake: null,
  pose: null,
  identity: null,
  session_id: null,
};

export function useStream() {
  const [data, setData] = useState(EMPTY);
  const [connected, setConnected] = useState(false);
  const [mode, setMode] = useState("live");
  const [fileName, setFileName] = useState("");
  const [error, setError] = useState("");
  const [policy, setPolicy] = useState("demo");
  const [scenarios, setScenarios] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const wsRef = useRef(null);
  const sourceRef = useRef(null);
  const policyRef = useRef(policy);
  const retryRef = useRef(null);
  const lastVerdict = useRef("");

  policyRef.current = policy;

  const connect = useCallback((source = sourceRef.current, pol = policyRef.current) => {
    clearTimeout(retryRef.current);
    if (wsRef.current) {
      wsRef.current.onclose = null;
      wsRef.current.close();
    }
    sourceRef.current = source ?? null;
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const params = new URLSearchParams();
    params.set("policy", pol);
    if (source) params.set("source", source);
    const ws = new WebSocket(`${proto}://${location.host}/ws/stream?${params}`);
    wsRef.current = ws;
    ws.onopen = () => {
      setConnected(true);
      setError("");
      setData(EMPTY);
      setTimeline([]);
      lastVerdict.current = "";
      ws.send(JSON.stringify({ type: "policy", name: pol }));
    };
    ws.onerror = () => {
      setConnected(false);
      setError("Engine unreachable — start backend: uvicorn main:app --host 127.0.0.1 --port 8000");
    };
    ws.onclose = () => {
      setConnected(false);
      retryRef.current = setTimeout(() => connect(sourceRef.current, policyRef.current), 1500);
    };
    ws.onmessage = (ev) => {
      let msg;
      try {
        msg = JSON.parse(ev.data);
      } catch {
        return;
      }
      if (msg.error) setError(msg.error);
      else {
        setData((prev) => {
          const next = { ...prev, ...msg };
          const key = `${msg.verdict?.status}/${msg.verdict?.reason}`;
          if (msg.verdict && key !== lastVerdict.current) {
            lastVerdict.current = key;
            setTimeline((tl) => [...tl, { t: next.elapsed || tl.length, kind: "verdict", status: msg.verdict.status, reason: msg.verdict.reason }].slice(-40));
          }
          return next;
        });
      }
    };
  }, []);

  useEffect(() => {
    fetch("/demo/scenarios")
      .then((r) => r.json())
      .then((b) => setScenarios(b.scenarios || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    connect(null, policy);
    return () => {
      clearTimeout(retryRef.current);
      if (wsRef.current) {
        wsRef.current.onclose = null;
        wsRef.current.close();
      }
    };
  }, [policy, connect]);

  const send = useCallback((payload) => {
    const ws = wsRef.current;
    if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(payload));
  }, []);

  const goLive = useCallback(
    (pol) => {
      const p = pol || policyRef.current;
      setMode("live");
      setFileName("");
      connect(null, p);
    },
    [connect]
  );

  const uploadVideo = useCallback(
    async (file, pol) => {
      const p = pol || policyRef.current;
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch("/upload", { method: "POST", body: fd });
      const body = await res.json();
      if (!res.ok) {
        setError(body.error || "upload failed");
        return;
      }
      setMode("file");
      setFileName(file.name);
      connect(body.path, p);
    },
    [connect]
  );

  const setPolicyAndReconnect = useCallback((name) => {
    setPolicy(name);
  }, []);

  const enrollIdentity = useCallback(() => {
    send({ type: "enroll" });
  }, [send]);

  const exportReport = useCallback(() => {
    const report = {
      exported_at: new Date().toISOString(),
      policy,
      mode,
      fileName,
      session_id: data.session_id,
      verdict: data.verdict,
      timeline,
      sample: {
        bpm: data.bpm,
        snr: data.snr,
        coherence: data.coherence,
        antispoof: data.antispoof,
        deepfake: data.deepfake,
        challenge: data.challenge,
        identity: data.identity,
      },
    };
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `hemoshield-report-${Date.now()}.json`;
    a.click();
  }, [policy, mode, fileName, data, timeline]);

  const runScenario = useCallback(
    (s) => {
      setPolicy(s.policy);
      if (s.mode === "live") goLive(s.policy);
      else if (s.asset) connect(s.asset, s.policy);
    },
    [goLive, connect]
  );

  const clearTimeline = useCallback(() => setTimeline([]), []);

  return {
    data,
    connected,
    mode,
    fileName,
    error,
    policy,
    setPolicy: setPolicyAndReconnect,
    scenarios,
    timeline,
    send,
    goLive,
    uploadVideo,
    enrollIdentity,
    exportReport,
    runScenario,
    clearTimeline,
  };
}