"use strict";

const $ = (id) => document.getElementById(id);

const form = $("scan-form");
const scanBtn = $("scan-btn");
const cancelBtn = $("cancel-btn");
const resultsCard = $("results-card");
const hostsEl = $("hosts");
const logEl = $("log");
const statsEl = $("stats");
const progressBar = $("progress-bar");
const progressText = $("progress-text");
const wordlistInput = $("wordlist");
const wordlistInfo = $("wordlist-info");

let evtSource = null;
let currentJob = null;
let wordlistText = "";
const hostNodes = new Map(); // ip -> { el, services:Map(port->{el,findings:ul}) }

// ----- wordlist file (read client-side, sent as text) ---------------------
wordlistInput.addEventListener("change", () => {
  const file = wordlistInput.files[0];
  if (!file) {
    wordlistText = "";
    wordlistInfo.textContent = "Using the built-in config/admin path list.";
    return;
  }
  const reader = new FileReader();
  reader.onload = () => {
    wordlistText = reader.result || "";
    const lines = wordlistText.split(/\r?\n/).filter(
      (l) => l.trim() && !l.trim().startsWith("#")).length;
    wordlistInfo.textContent = `Loaded "${file.name}" (${lines} paths).`;
  };
  reader.readAsText(file);
});

$("this-pc").addEventListener("click", () => {
  $("target").value = "127.0.0.1";
});

// ----- submit -------------------------------------------------------------
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  resetResults();

  const payload = {
    target: $("target").value.trim(),
    ports: $("ports").value.trim() || "80",
    wordlist: wordlistText,
  };

  setRunning(true);
  log(`Starting scan of ${payload.target} on ports ${payload.ports} …`);

  let res;
  try {
    res = await fetch("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch (err) {
    fail("Could not reach the scanner: " + err.message);
    return;
  }

  const data = await res.json();
  if (!res.ok) {
    fail("Error: " + (data.error || res.statusText));
    return;
  }

  currentJob = data.job_id;
  log(`Scanning ${data.hosts} host(s) × ${data.ports} port(s), ` +
      `${data.paths} paths per web service.`);
  listen(currentJob);
});

cancelBtn.addEventListener("click", async () => {
  if (!currentJob) return;
  cancelBtn.disabled = true;
  log("Cancelling …");
  try { await fetch(`/api/scan/${currentJob}/cancel`, { method: "POST" }); }
  catch (_) { /* ignore */ }
});

// ----- SSE stream ---------------------------------------------------------
function listen(jobId) {
  evtSource = new EventSource(`/api/scan/${jobId}/stream`);
  evtSource.onmessage = (e) => handleEvent(JSON.parse(e.data));
  evtSource.onerror = () => {
    // Stream closed (normal once finished); guard against premature drop.
    if (currentJob) { /* keep until 'done' arrives or browser retries */ }
  };
}

function handleEvent(ev) {
  switch (ev.type) {
    case "start":
      statsEl.innerHTML =
        `<b>${ev.hosts}</b> hosts · <b>${ev.ports}</b> ports · ` +
        `<b>${ev.total_probes}</b> probes`;
      progressText.textContent = `0 / ${ev.total_probes}`;
      break;
    case "progress": {
      const pct = ev.total ? Math.round((ev.done / ev.total) * 100) : 0;
      progressBar.style.width = pct + "%";
      progressText.textContent = `${ev.done} / ${ev.total} probes (${pct}%)`;
      break;
    }
    case "open_port":
      log(`open  ${ev.ip}:${ev.port} (no HTTP response)`);
      break;
    case "service":
      addService(ev);
      log(`web   ${ev.scheme}://${ev.ip}:${ev.port}` +
          (ev.server ? `  [${ev.server}]` : ""));
      break;
    case "finding":
      addFinding(ev);
      break;
    case "error":
      log("ERROR: " + ev.message);
      break;
    case "done":
      finishScan(ev.summary);
      break;
  }
}

// ----- rendering ----------------------------------------------------------
function hostNode(ip) {
  let node = hostNodes.get(ip);
  if (node) return node;
  const el = document.createElement("div");
  el.className = "host";
  el.innerHTML = `<h3>${ip}</h3>`;
  hostsEl.appendChild(el);
  node = { el, services: new Map() };
  hostNodes.set(ip, node);
  clearEmpty();
  return node;
}

function addService(ev) {
  const node = hostNode(ev.ip);
  if (node.services.has(ev.port)) return;
  const url = `${ev.scheme}://${ev.ip}:${ev.port}`;
  const wrap = document.createElement("div");
  const meta = [ev.server, ev.title].filter(Boolean).join(" · ");
  wrap.innerHTML =
    `<div class="svc"><a class="url" href="${url}" target="_blank" ` +
    `rel="noopener">${url}</a>${meta ? ` <span class="dim">(${escapeHtml(meta)})</span>` : ""}</div>`;
  const ul = document.createElement("ul");
  ul.className = "findings";
  wrap.appendChild(ul);
  node.el.appendChild(wrap);
  node.services.set(ev.port, { el: wrap, findings: ul });
}

function addFinding(ev) {
  const node = hostNode(ev.ip);
  const svc = node.services.get(ev.port);
  if (!svc) return;
  const url = `${ev.scheme}://${ev.ip}:${ev.port}${ev.path}`;
  const cls = "s" + String(ev.status)[0];
  const loc = ev.location ? ` <span class="dim">→ ${escapeHtml(ev.location)}</span>` : "";
  const li = document.createElement("li");
  li.innerHTML =
    `<span class="badge ${cls}">${ev.status}</span>` +
    `<a href="${url}" target="_blank" rel="noopener">${escapeHtml(ev.path)}</a>` +
    `<span class="dim">${ev.length} B</span>${loc}`;
  svc.findings.appendChild(li);
}

function finishScan(summary) {
  closeStream();
  setRunning(false);
  progressBar.style.width = "100%";
  const note = summary.cancelled ? "Scan cancelled." : "Scan complete.";
  progressText.textContent =
    `${note} ${summary.web_services} web service(s), ` +
    `${summary.findings} finding(s) across ${summary.open_ports} open port(s).`;
  log(note);
  if (hostNodes.size === 0) showEmpty("No web services found.");
}

// ----- helpers ------------------------------------------------------------
function setRunning(running) {
  scanBtn.disabled = running;
  scanBtn.textContent = running ? "Scanning…" : "Scan";
  cancelBtn.hidden = !running;
  cancelBtn.disabled = false;
}

function resetResults() {
  closeStream();
  currentJob = null;
  hostNodes.clear();
  hostsEl.innerHTML = "";
  logEl.textContent = "";
  statsEl.textContent = "";
  progressBar.style.width = "0";
  progressText.textContent = "";
  resultsCard.hidden = false;
  showEmpty("Waiting for results…");
}

function showEmpty(text) {
  if (hostsEl.querySelector(".empty")) {
    hostsEl.querySelector(".empty").textContent = text;
    return;
  }
  const p = document.createElement("p");
  p.className = "empty";
  p.textContent = text;
  hostsEl.appendChild(p);
}
function clearEmpty() {
  const e = hostsEl.querySelector(".empty");
  if (e) e.remove();
}

function fail(message) {
  setRunning(false);
  resultsCard.hidden = false;
  log(message);
  showEmpty(message);
}

function closeStream() {
  if (evtSource) { evtSource.close(); evtSource = null; }
}

function log(msg) {
  const ts = new Date().toLocaleTimeString();
  logEl.textContent += `[${ts}] ${msg}\n`;
  logEl.scrollTop = logEl.scrollHeight;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}
