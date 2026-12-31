/* Frontend logic: three views (Home, Stats, Chatbot) on one page,
   chat rendering against /api/chat, and knowledge-base numbers from /api/stats. */

const topbar = document.querySelector(".topbar");
const navLinks = [...document.querySelectorAll("[data-nav]")];
const views = {
  home: document.getElementById("view-home"),
  stats: document.getElementById("view-stats"),
  chatbot: document.getElementById("view-chatbot"),
};
const headings = {
  home: document.getElementById("homeTitle"),
  stats: document.getElementById("statsTitle"),
  chatbot: document.getElementById("chatTitle"),
};

const startBtn = document.getElementById("startBtn");

const chatEl = document.getElementById("chat");
const welcomeEl = document.getElementById("welcome");
const formEl = document.getElementById("form");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("sendBtn");
const clearBtn = document.getElementById("clearBtn");
const greetingEl = document.getElementById("greeting");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const sessionMeta = document.getElementById("sessionMeta");

const statDocuments = document.getElementById("statDocuments");
const statPassages = document.getElementById("statPassages");
const statTerms = document.getElementById("statTerms");
const statAvgWords = document.getElementById("statAvgWords");
const statsState = document.getElementById("statsState");
const statsRetry = document.getElementById("statsRetry");
const docRows = document.getElementById("docRows");
const engineModel = document.getElementById("engineModel");
const engineDot = document.getElementById("engineDot");
const engineStatus = document.getElementById("engineStatus");

const SPARK =
  '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z" fill="currentColor" /></svg>';

const DOC_LABELS = [
  ["vtu_overview.txt", "Overview"],
  ["vtu_admissions.txt", "Admissions"],
  ["vtu_academics.txt", "Academics"],
  ["vtu_exams.txt", "Examinations"],
  ["vtu_campus_facilities.txt", "Facilities"],
  ["vtu_contact.txt", "Contact"],
];

const PROVIDER_LABELS = {
  gemini: "Google Gemini (gemini-3.5-flash-lite)",
  groq: "Groq (llama-3.3-70b-versatile)",
};

let conversation = [];
let busy = false;
let statsLoaded = false;
let statsLoading = false;
let focusHeadingOnShow = false;
let focusInputOnShow = false;

/* ---------- three-view router ---------- */

function currentView() {
  const name = location.hash.replace(/^#\/?/, "");
  return views[name] ? name : "home";
}

function measureBar() {
  if (topbar) {
    document.documentElement.style.setProperty("--bar-h", topbar.offsetHeight + "px");
  }
}

function render() {
  const name = currentView();

  for (const [key, el] of Object.entries(views)) el.hidden = key !== name;

  for (const link of navLinks) {
    if (link.dataset.nav === name) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }

  document.title =
    name === "home"
      ? "VTU Assistant"
      : name === "stats"
        ? "Stats · VTU Assistant"
        : "Chatbot · VTU Assistant";

  if (name === "stats") loadStats();

  measureBar();

  if (focusHeadingOnShow) headings[name]?.focus({ preventScroll: true });
  focusHeadingOnShow = false;

  if (focusInputOnShow && name === "chatbot") inputEl.focus({ preventScroll: true });
  focusInputOnShow = false;
}

for (const link of navLinks) {
  link.addEventListener("click", () => {
    const target = link.dataset.nav;
    if (currentView() !== target) focusHeadingOnShow = true;
    else if (target === "chatbot") inputEl.focus({ preventScroll: true });
  });
}

window.addEventListener("hashchange", () => {
  render();
  window.scrollTo(0, 0);
});

window.addEventListener("resize", measureBar);

startBtn?.addEventListener("click", (e) => {
  if (currentView() === "chatbot") return;
  e.preventDefault();
  history.replaceState(null, "", "#chatbot");
  focusInputOnShow = true;
  render();
});

/* ---------- stats ---------- */

async function loadStats(force = false) {
  if (statsLoading || (statsLoaded && !force)) return;
  statsLoading = true;
  statsState.hidden = true;

  try {
    const resp = await fetch("/api/stats");
    if (!resp.ok) throw new Error(`Request failed (${resp.status})`);
    const data = await resp.json();
    renderStats(data);
    statsLoaded = true;
  } catch {
    statsState.hidden = false;
  } finally {
    statsLoading = false;
  }
}

function renderStats(data) {
  const totals = data.totals || {};
  const put = (el, value) => {
    el.textContent = value ?? "\u2014";
  };
  put(statDocuments, totals.documents);
  put(statPassages, totals.passages);
  put(statTerms, totals.terms);
  put(statAvgWords, totals.avg_words);

  const counts = new Map((data.documents || []).map((d) => [d.name, d.passages]));
  const docs = DOC_LABELS.map(([name, label]) => ({
    name,
    label,
    passages: counts.get(name) || 0,
  }));
  for (const [name, passages] of counts) {
    if (!DOC_LABELS.some(([known]) => known === name)) docs.push({ name, label: name, passages });
  }

  const max = Math.max(1, ...docs.map((d) => d.passages));
  docRows.replaceChildren();
  for (const doc of docs) {
    const row = document.createElement("li");
    row.className = "doc-row";

    const name = document.createElement("div");
    name.className = "doc-name";
    const label = document.createElement("strong");
    label.textContent = doc.label;
    const file = document.createElement("span");
    file.className = "doc-file";
    file.textContent = doc.name;
    name.append(label, file);

    const bar = document.createElement("div");
    bar.className = "doc-bar";
    bar.setAttribute("aria-hidden", "true");
    const fill = document.createElement("span");
    fill.style.width = `${((doc.passages / max) * 100).toFixed(1)}%`;
    bar.appendChild(fill);

    const count = document.createElement("span");
    count.className = "doc-count";
    count.textContent = doc.passages;

    row.append(name, bar, count);
    docRows.appendChild(row);
  }

  const provider = data.provider;
  engineModel.textContent = provider ? PROVIDER_LABELS[provider] || provider : "No API key";

  const connected = Boolean(provider) && Boolean(data.ok);
  engineDot.className = `dot ${connected ? "ok" : "bad"}`;
  engineStatus.textContent = connected
    ? "Connected"
    : provider
      ? "Index not loaded"
      : "No API key";
}

statsRetry.addEventListener("click", () => loadStats(true));

/* ---------- chat helpers ---------- */

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/* Bold, italic, inline code, paragraphs and real lists. */
function formatAnswer(text) {
  const safe = escapeHtml(text).trim();

  const inline = (s) =>
    s
      .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
      .replace(/`([^`\n]+)`/g, "<code>$1</code>");

  const out = [];
  let para = [];
  let list = [];
  let listTag = "";

  const flushPara = () => {
    if (para.length) {
      out.push(`<p>${para.map(inline).join("<br>")}</p>`);
      para = [];
    }
  };

  const flushList = () => {
    if (list.length) {
      out.push(
        `<${listTag}>${list.map((item) => `<li>${inline(item)}</li>`).join("")}</${listTag}>`
      );
      list = [];
    }
  };

  for (const raw of safe.split("\n")) {
    const line = raw.trim();
    if (!line) {
      flushPara();
      flushList();
      continue;
    }

    const bullet = line.match(/^[-*•]\s+(.*)$/);
    const numbered = line.match(/^\d+[.)]\s+(.*)$/);

    if (bullet || numbered) {
      flushPara();
      const tag = bullet ? "ul" : "ol";
      if (listTag && listTag !== tag) flushList();
      listTag = tag;
      list.push((bullet || numbered)[1]);
    } else {
      flushList();
      para.push(line);
    }
  }

  flushPara();
  flushList();
  return out.join("");
}

function clockTime() {
  return new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function setGreeting() {
  if (!greetingEl) return;
  const hour = new Date().getHours();
  greetingEl.textContent =
    hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
}

function scrollToBottom() {
  chatEl.scrollTop = chatEl.scrollHeight;
}

function hideWelcome() {
  if (welcomeEl) welcomeEl.style.display = "none";
}

function updateSessionMeta() {
  const turns = Math.ceil(conversation.length / 2);
  if (sessionMeta) {
    sessionMeta.textContent = turns ? `${turns} turn${turns === 1 ? "" : "s"}` : "New session";
  }
  if (clearBtn) clearBtn.hidden = turns === 0;
}

/* ---------- chat rendering ---------- */

function messageHead(who) {
  const head = document.createElement("div");
  head.className = "msg-head";
  head.innerHTML = `<span class="who">${who}</span><time>${clockTime()}</time>`;
  return head;
}

function botAvatar() {
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.innerHTML = SPARK;
  return avatar;
}

function addMessage(role, text, { sources = [], error = false } = {}) {
  hideWelcome();

  const isUser = role === "user";
  const msg = document.createElement("div");
  msg.className = `msg ${isUser ? "user" : "bot"}${error ? " error" : ""}`;

  if (!isUser) msg.appendChild(botAvatar());

  const content = document.createElement("div");
  content.className = "content";
  content.appendChild(messageHead(isUser ? "You" : "Assistant"));

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.innerHTML = formatAnswer(text);
  content.appendChild(bubble);

  if (sources.length) {
    const src = document.createElement("p");
    src.className = "sources";
    src.innerHTML =
      `<span class="label">${sources.length > 1 ? "Sources" : "Source"}</span>` +
      sources.map((name) => `<span class="cite">${escapeHtml(name)}</span>`).join("");
    content.appendChild(src);
  }

  msg.appendChild(content);
  chatEl.appendChild(msg);

  // Long answers open at their first line; short ones rest above the composer.
  const fits = msg.getBoundingClientRect().height < chatEl.clientHeight - 48;
  if (isUser || error || fits) {
    scrollToBottom();
  } else {
    msg.scrollIntoView({ block: "start" });
  }
  return msg;
}

function addTyping() {
  hideWelcome();
  const msg = document.createElement("div");
  msg.className = "msg bot";
  msg.id = "typing";
  msg.appendChild(botAvatar());

  const content = document.createElement("div");
  content.className = "content";
  content.innerHTML = `
    <div class="msg-head"><span class="who">Assistant</span></div>
    <div class="bubble">
      <span class="typing"><span></span><span></span><span></span></span>
    </div>`;
  msg.appendChild(content);

  chatEl.appendChild(msg);
  scrollToBottom();
}

function removeTyping() {
  document.getElementById("typing")?.remove();
}

/* ---------- sending ---------- */

async function sendMessage(text) {
  const message = (text ?? inputEl.value).trim();
  if (!message || busy) return;

  busy = true;
  sendBtn.disabled = true;
  inputEl.value = "";
  inputEl.style.height = "auto";

  const priorHistory = conversation.slice();
  addMessage("user", message);
  conversation.push({ role: "user", content: message });
  updateSessionMeta();
  addTyping();

  try {
    const resp = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: priorHistory }),
    });

    const data = await resp.json().catch(() => ({}));
    removeTyping();

    if (!resp.ok) {
      const hint = data.setup
        ? "\n\nSetup: copy .env.example to .env and add your free GEMINI_API_KEY."
        : "";
      addMessage("bot", (data.error || `Request failed (${resp.status}).`) + hint, { error: true });
      return;
    }

    addMessage("bot", data.answer, { sources: data.sources || [] });
    conversation.push({ role: "assistant", content: data.answer });
  } catch (err) {
    removeTyping();
    addMessage("bot", "Could not reach the server. Is the Flask app still running?", { error: true });
  } finally {
    busy = false;
    sendBtn.disabled = false;
    updateSessionMeta();
    inputEl.focus({ preventScroll: true });
  }
}

function askQuestion(question) {
  if (currentView() !== "chatbot") {
    location.hash = "chatbot";
    render();
  }
  sendMessage(question);
}

/* ---------- events ---------- */

formEl.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage();
});

inputEl.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

inputEl.addEventListener("input", () => {
  inputEl.style.height = "auto";
  inputEl.style.height = Math.min(inputEl.scrollHeight, 152) + "px";
});

/* Example questions on both Home and the Chatbot empty state. */
document.addEventListener("click", (e) => {
  const chip = e.target.closest("[data-q]");
  if (chip) askQuestion(chip.dataset.q);
});

clearBtn.addEventListener("click", () => {
  conversation = [];
  updateSessionMeta();
  chatEl.replaceChildren(welcomeEl);
  welcomeEl.style.display = "";
  chatEl.scrollTop = 0;
  inputEl.focus({ preventScroll: true });
});

/* ---------- health check ---------- */

async function checkHealth() {
  try {
    const resp = await fetch("/api/health");
    const data = await resp.json();

    if (!data.provider) {
      statusDot.className = "dot bad";
      statusText.textContent = "No API key";
      statusText.title = "Add GEMINI_API_KEY to your .env file";
    } else {
      statusDot.className = "dot ok";
      statusText.textContent = `${data.provider} \u00b7 ${data.indexed_chunks} passages`;
      statusText.title = "Provider connected and knowledge base loaded";
    }
  } catch {
    statusDot.className = "dot bad";
    statusText.textContent = "Server offline";
  }
}

/* ---------- start ---------- */

setGreeting();
updateSessionMeta();
checkHealth();
render();
