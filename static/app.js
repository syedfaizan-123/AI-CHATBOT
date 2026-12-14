/* Frontend chat logic: renders messages and talks to /api/chat. */

const chatEl = document.getElementById("chat");
const welcomeEl = document.getElementById("welcome");
const formEl = document.getElementById("form");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("sendBtn");
const clearBtn = document.getElementById("clearBtn");
const heroBtn = document.getElementById("heroBtn");
const greetingEl = document.getElementById("greeting");
const statusDot = document.getElementById("statusDot");
const statusText = document.getElementById("statusText");
const sessionMeta = document.getElementById("sessionMeta");

const SPARK =
  '<svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"><path d="M12 2l2.2 7.8L22 12l-7.8 2.2L12 22l-2.2-7.8L2 12l7.8-2.2z" fill="currentColor" /></svg>';

let history = [];
let busy = false;

/* ---------- helpers ---------- */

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
  if (!sessionMeta) return;
  const turns = Math.ceil(history.length / 2);
  sessionMeta.textContent = turns ? `${turns} turn${turns === 1 ? "" : "s"}` : "New session";
}

/* ---------- rendering ---------- */

function messageHead(who) {
  const head = document.createElement("div");
  head.className = "msg-head";
  head.innerHTML = `<span class="who">${who}</span><time>${clockTime()}</time>`;
  return head;
}

function botAvatar() {
  const avatar = document.createElement("div");
  avatar.className = "avatar";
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

  const priorHistory = history.slice();
  addMessage("user", message);
  history.push({ role: "user", content: message });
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
    history.push({ role: "assistant", content: data.answer });
  } catch (err) {
    removeTyping();
    addMessage("bot", "Could not reach the server. Is the Flask app still running?", { error: true });
  } finally {
    busy = false;
    sendBtn.disabled = false;
    inputEl.focus();
  }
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

chatEl.addEventListener("click", (e) => {
  const chip = e.target.closest("[data-q]");
  if (chip) sendMessage(chip.dataset.q);
});

heroBtn?.addEventListener("click", () => inputEl.focus());

clearBtn.addEventListener("click", () => {
  history = [];
  updateSessionMeta();
  chatEl.innerHTML = "";
  chatEl.appendChild(welcomeEl);
  welcomeEl.style.display = "";
  inputEl.focus();
  chatEl.scrollTop = 0;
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
      statusText.textContent = `${data.provider} · ${data.indexed_chunks} passages`;
      statusText.title = "Provider connected and knowledge base loaded";
    }
  } catch {
    statusDot.className = "dot bad";
    statusText.textContent = "Server offline";
  }
}

setGreeting();
checkHealth();
updateSessionMeta();
inputEl.focus();
