document.getElementById("save").addEventListener("click", async () => {
  const apiBase = document.getElementById("api").value.trim();
  await chrome.storage.sync.set({ apiBase });
  chrome.runtime.sendMessage({ type: "PING" }, (res) => {
    const el = document.getElementById("status");
    if (res?.ok) {
      el.textContent = `Backend OK · models scamsense=${res.models?.scamsense} tx=${res.models?.transaction_shield}`;
    } else {
      el.textContent = res?.error || "Backend unreachable — start uvicorn";
    }
  });
});

chrome.storage.sync.get({ apiBase: "http://127.0.0.1:8000" }, (cfg) => {
  document.getElementById("api").value = cfg.apiBase;
});