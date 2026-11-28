const SCAN_EVERY_MS = 12000;

function collectText() {
  const main = document.querySelector("main") || document.body;
  return (main.innerText || "").replace(/\s+/g, " ").trim().slice(0, 60000);
}

function collectDom() {
  const inputs = [...document.querySelectorAll("input, textarea, select")];
  const payRe = /card|cvv|cvc|iban|account|routing|swift|upi|ifsc|wallet/i;
  let payment = 0;
  let password = 0;
  let hidden = 0;
  for (const el of inputs) {
    const t = `${el.type} ${el.name} ${el.id} ${el.placeholder} ${el.autocomplete}`.toLowerCase();
    if (el.type === "password") password += 1;
    if (el.type === "hidden") hidden += 1;
    if (payRe.test(t)) payment += 1;
  }
  const text = collectText();
  const crypto = /\b(bc1|[13])[a-zA-HJ-NP-Z0-9]{25,39}\b|0x[a-fA-F0-9]{40}\b/.test(text);
  const iban = /\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b/.test(text);
  const hosts = new Set();
  for (const s of document.querySelectorAll("script[src]")) {
    try {
      hosts.add(new URL(s.src, location.href).hostname);
    } catch {
      /* ignore */
    }
  }
  return {
    payment_field_count: payment,
    password_field_count: password,
    hidden_field_count: hidden,
    crypto_address: crypto,
    iban_detected: iban,
    external_script_hosts: hosts.size,
  };
}

function ensureShieldPanel() {
  let el = document.getElementById("hemoshield-shield-panel");
  if (el) return el;
  el = document.createElement("div");
  el.id = "hemoshield-shield-panel";
  el.className = "hemoshield-panel hemoshield-hidden";
  document.body.appendChild(el);
  return el;
}

function renderShield(res) {
  const el = ensureShieldPanel();
  el.classList.remove("hemoshield-hidden");
  const tx = res.transaction_shield || {};
  const scam = res.scamsense || {};
  el.innerHTML = `
    <strong>HemoShield</strong> ${res.verdict} · risk ${Math.round((res.overall_risk || 0) * 100)}%
    <div class="hemoshield-sub">Transaction: ${tx.status} — ${tx.advice || ""}</div>
    <div class="hemoshield-sub">ScamSense: ${scam.status} — ${scam.advice || ""}</div>
  `;
  el.classList.toggle("hemoshield-alert", res.verdict === "FRAUDULENT_LIKELY");
  el.classList.toggle("hemoshield-caution", res.verdict === "SUSPICIOUS");
}

function shouldScan() {
  const dom = collectDom();
  const text = collectText().toLowerCase();
  if (dom.payment_field_count >= 1) return true;
  if (/pay|transfer|invoice|wire|beneficiary|crypto|wallet/.test(text)) return true;
  if (/urgent|gift\s*card|wire\s*now|suspended|verify\s*account|do\s*not\s*tell/i.test(text)) return true;
  return false;
}

function scan() {
  if (!shouldScan()) return;
  chrome.runtime.sendMessage(
    {
      type: "SCAN_PAGE",
      pageUrl: location.href,
      text: collectText(),
      dom: collectDom(),
    },
    (res) => {
      if (res && !res.error) renderShield(res);
    },
  );
}

chrome.storage.sync.get({ pageShield: true }, (cfg) => {
  if (cfg.pageShield === false) return;
  setTimeout(scan, 2000);
  setInterval(scan, SCAN_EVERY_MS);
});