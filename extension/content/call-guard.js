const INTERVAL_MS = 4000;
let enabled = true;

function largestVideo() {
  const vids = [...document.querySelectorAll("video")].filter((v) => v.videoWidth > 80);
  return vids.sort((a, b) => b.videoWidth * b.videoHeight - a.videoWidth * a.videoHeight)[0];
}

function captureJpeg(video) {
  const w = Math.min(480, video.videoWidth);
  const h = Math.round((w / video.videoWidth) * video.videoHeight);
  const c = document.createElement("canvas");
  c.width = w;
  c.height = h;
  c.getContext("2d").drawImage(video, 0, 0, w, h);
  return c.toDataURL("image/jpeg", 0.72);
}

function ensureBanner() {
  let el = document.getElementById("hemoshield-call-banner");
  if (el) return el;
  el = document.createElement("div");
  el.id = "hemoshield-call-banner";
  el.className = "hemoshield-banner hemoshield-hidden";
  document.body.appendChild(el);
  return el;
}

function showCallStatus(data) {
  const el = ensureBanner();
  el.classList.remove("hemoshield-hidden");
  const risk = data.synthetic_risk != null ? Math.round(data.synthetic_risk * 100) : "—";
  el.innerHTML = `<strong>HemoShield CallGuard</strong> ${data.status} · synthetic risk ${risk}%<br/><span>${data.advice || ""}</span>`;
  el.classList.toggle("hemoshield-alert", data.status === "SYNTHETIC_LIKELY");
  el.classList.toggle("hemoshield-caution", data.status === "UNCERTAIN");
}

async function tick() {
  if (!enabled) return;
  const video = largestVideo();
  if (!video) return;
  const dataUrl = captureJpeg(video);
  chrome.runtime.sendMessage({ type: "ANALYZE_FRAME", dataUrl }, (res) => {
    if (res && !res.error) showCallStatus(res);
  });
}

chrome.storage.sync.get({ callGuard: true }, (cfg) => {
  enabled = cfg.callGuard !== false;
  if (enabled) {
    setInterval(tick, INTERVAL_MS);
    setTimeout(tick, 1200);
  }
});