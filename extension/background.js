const DEFAULT_API = "http://127.0.0.1:8000";

async function apiBase() {
  const { apiBase: saved } = await chrome.storage.sync.get({ apiBase: DEFAULT_API });
  return (saved || DEFAULT_API).replace(/\/$/, "");
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  (async () => {
    const base = await apiBase();
    try {
      if (msg.type === "SCAN_PAGE") {
        const body = new FormData();
        body.append("page_url", msg.pageUrl || "");
        body.append("visible_text", (msg.text || "").slice(0, 80000));
        body.append("dom_json", JSON.stringify(msg.dom || {}));
        const res = await fetch(`${base}/extension/shield/scan`, { method: "POST", body });
        sendResponse(await res.json());
        return;
      }
      if (msg.type === "ANALYZE_FRAME") {
        const blob = await (await fetch(msg.dataUrl)).blob();
        const fd = new FormData();
        fd.append("file", blob, "frame.jpg");
        const res = await fetch(`${base}/extension/call/frame`, { method: "POST", body: fd });
        sendResponse(await res.json());
        return;
      }
      if (msg.type === "PING") {
        const res = await fetch(`${base}/extension/health`);
        sendResponse(await res.json());
        return;
      }
      sendResponse({ error: "unknown_message" });
    } catch (e) {
      sendResponse({ error: "backend_unreachable", detail: String(e) });
    }
  })();
  return true;
});