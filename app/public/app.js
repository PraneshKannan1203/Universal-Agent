const platformOptions = ["reddit", "x", "instagram", "bitscale", "youtube", "google", "web"];
const selectedPlatforms = new Set();
const bulkSelectedPlatforms = new Set();
const chatMessages = [];
let chatConfigured = false;

const platformContainer = document.getElementById("platforms");
function renderPlatformOptions(container, selection) {
  platformOptions.forEach((name) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = name === "x"
      ? "X"
      : name === "bitscale"
        ? "Bitscale (LinkedIn engagement)"
        : name[0].toUpperCase() + name.slice(1);
    button.addEventListener("click", () => {
      if (selection.has(name)) selection.delete(name);
      else selection.add(name);
      button.classList.toggle("selected");
    });
    container.appendChild(button);
  });
}
renderPlatformOptions(platformContainer, selectedPlatforms);
renderPlatformOptions(document.getElementById("bulk-platforms"), bulkSelectedPlatforms);

document.querySelectorAll("[data-view]").forEach((button) => {
  button.addEventListener("click", () => {
    const view = button.dataset.view;
    document.querySelectorAll(".view-page").forEach((page) => page.classList.add("hidden"));
    document.getElementById(`${view}-page`).classList.remove("hidden");
    document.querySelectorAll("[data-view]").forEach((tab) => tab.classList.toggle("active", tab.dataset.view === view));
    document.getElementById("page-title").textContent =
      view === "chat" ? "AI Chat" : view === "bulk" ? "Bulk Search" : "Social Intelligence";
  });
});

const chatList = document.getElementById("chat-messages");
const chatInput = document.getElementById("chat-input");
const chatSend = document.getElementById("chat-send");
const chatSetup = document.getElementById("chat-setup");
const chatError = document.getElementById("chat-error");

function renderChat() {
  chatList.replaceChildren();
  if (chatMessages.length === 0) {
    const welcome = document.createElement("div");
    welcome.className = "chat-welcome";
    welcome.innerHTML = '<div class="assistant-avatar">✦</div><div><strong>Hello! I’m your Universal IQ assistant.</strong><p>Ask a general question or get help planning a social intelligence search.</p></div>';
    chatList.appendChild(welcome);
  }
  for (const message of chatMessages) {
    const row = document.createElement("div");
    row.className = `chat-message ${message.role}`;
    if (message.role === "assistant") {
      const avatar = document.createElement("div");
      avatar.className = "assistant-avatar";
      avatar.textContent = "✦";
      row.appendChild(avatar);
    }
    const bubble = document.createElement("div");
    bubble.className = "chat-bubble";
    bubble.textContent = message.content;
    row.appendChild(bubble);
    chatList.appendChild(row);
  }
  chatList.scrollTop = chatList.scrollHeight;
}

async function loadChatStatus() {
  try {
    const response = await fetch("/api/chat/status");
    if (!response.ok) throw new Error("Unable to check AI chat configuration.");
    const status = await response.json();
    chatConfigured = status.configured;
    chatInput.disabled = !chatConfigured;
    chatSend.disabled = !chatConfigured;
    if (chatConfigured) {
      document.getElementById("chat-footnote").textContent = `Powered by ${status.model}. Chat history stays in this browser session.`;
    } else {
      chatSetup.textContent = "AI chat needs an OpenAI API key. Add OPENAI_API_KEY to your local .env file and restart the backend. The key is never sent to the browser.";
      chatSetup.classList.remove("hidden");
      chatInput.placeholder = "Configure OPENAI_API_KEY to start chatting";
    }
  } catch (error) {
    chatError.textContent = error instanceof Error ? error.message : "Unable to check AI chat configuration.";
    chatError.classList.remove("hidden");
  }
}

document.getElementById("chat-suggestions").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (button && chatConfigured) {
    chatInput.value = button.textContent;
    chatInput.focus();
  }
});

chatInput.addEventListener("input", () => {
  chatSend.disabled = !chatConfigured || !chatInput.value.trim();
});

chatInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    document.getElementById("chat-form").requestSubmit();
  }
});

document.getElementById("chat-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const content = chatInput.value.trim();
  if (!content || !chatConfigured) return;
  chatMessages.push({role: "user", content});
  const messages = chatMessages.slice(-20);
  chatInput.value = "";
  chatInput.disabled = true;
  chatSend.disabled = true;
  chatError.classList.add("hidden");
  renderChat();
  const pending = document.createElement("div");
  pending.className = "chat-config-check";
  pending.textContent = "Thinking…";
  chatList.appendChild(pending);
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({messages}),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "The assistant could not answer.");
    chatMessages.push({role: "assistant", content: payload.reply});
    renderChat();
  } catch (error) {
    chatError.textContent = error instanceof Error ? error.message : "The assistant could not answer.";
    chatError.classList.remove("hidden");
  } finally {
    chatInput.disabled = !chatConfigured;
    chatSend.disabled = !chatConfigured || !chatInput.value.trim();
    chatList.querySelector(".chat-config-check")?.remove();
  }
});

renderChat();
loadChatStatus();

document.getElementById("search-form").addEventListener("submit", async (event) => {
  event.preventEventDefault;
  event.preventDefault();
  const query = document.getElementById("query").value.trim();
  if (query.length < 2) return;
  document.getElementById("status").innerHTML = '<div class="progress-card"><strong>Starting research...</strong></div>';
  document.getElementById("results").innerHTML = "";
  const response = await fetch("/api/search", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      query,
      platforms: [...selectedPlatforms],
      date_range: document.getElementById("date-range").value,
      sentiment: document.getElementById("sentiment").value,
      language: "all",
    }),
  });
  if (!response.ok) {
    document.getElementById("status").innerHTML = '<div class="alert error">Could not start search</div>';
    return;
  }
  const payload = await response.json();
  poll(payload.search_id);
});

const bulkForm = document.getElementById("bulk-form");
const bulkFile = document.getElementById("bulk-file");
bulkFile.addEventListener("change", () => {
  document.getElementById("bulk-file-name").textContent =
    bulkFile.files[0]?.name || "Choose a CSV, TXT, or XLSX file";
});

bulkForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!bulkFile.files[0]) return;
  const status = document.getElementById("bulk-status");
  status.innerHTML = '<div class="progress-card"><strong>Starting bulk search…</strong></div>';
  document.getElementById("bulk-results").replaceChildren();
  const body = new FormData();
  body.append("upload", bulkFile.files[0]);
  body.append("platforms", JSON.stringify([...bulkSelectedPlatforms]));
  body.append("date_range", document.getElementById("bulk-date-range").value);
  body.append("sentiment", document.getElementById("bulk-sentiment").value);
  body.append("language", "all");
  try {
    const response = await fetch("/api/bulk-search", {method: "POST", body});
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.detail || "Could not start bulk search.");
    await pollBulk(payload.batch_id);
  } catch (error) {
    status.innerHTML = `<div class="alert error">${escapeHtml(error instanceof Error ? error.message : "Bulk search failed.")}</div>`;
  }
});

async function pollBulk(batchId) {
  const status = document.getElementById("bulk-status");
  for (let attempt = 0; attempt < 600; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    const response = await fetch(`/api/bulk-search/${batchId}`);
    const batch = await response.json();
    if (!response.ok) throw new Error(batch.detail || "Unable to read bulk search status.");
    const progress = Math.max(0, Math.min(100, Number(batch.progress) || 0));
    status.innerHTML = `<div class="progress-card"><strong>${escapeHtml(batch.status)} · ${batch.items.length}/${batch.total_queries} queries</strong><div class="progress-track"><div style="width:${progress}%"></div></div><span>${progress}%</span></div>`;
    document.getElementById("bulk-results").innerHTML = `
      <section class="card bulk-results">
        <div class="card-header"><h2>Results by query</h2>${batch.status === "completed" ? `<a class="bulk-all-download" href="/api/bulk-search/${batchId}/csv">Download combined CSV</a>` : ""}</div>
        <div class="bulk-query-list">
          ${batch.items.map((item) => `
            <article>
              <div class="bulk-query-details"><strong>${escapeHtml(item.query)}</strong>${item.error ? `<small>${escapeHtml(item.error)}</small>` : ""}</div>
              <span class="status-dot ${escapeHtml(item.status)}">${escapeHtml(item.status)}</span>
              ${item.status === "completed" ? `<span class="bulk-count">${item.total_mentions} results</span><a class="bulk-download" href="/api/reports/${encodeURIComponent(item.search_id)}/csv">CSV</a>` : ""}
            </article>
          `).join("")}
        </div>
      </section>
    `;
    if (batch.status === "completed" || batch.status === "failed") return;
  }
  throw new Error("Bulk search is taking longer than expected. You can reopen this page and check the batch status.");
}

async function poll(searchId) {
  const statusElement = document.getElementById("status");
  for (let attempt = 0; attempt < 120; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    const response = await fetch(`/api/search/${searchId}`);
    if (!response.ok) continue;
    const session = await response.json();
    const progress = Math.max(0, Math.min(100, Number(session.progress) || 0));
    statusElement.innerHTML = `<div class="progress-card"><strong>${escapeHtml(session.status)}</strong><div class="progress-track"><div style="width:${progress}%"></div></div><span>${progress}%</span></div>`;
    if (session.status === "completed" || session.status === "failed") {
      if (session.status === "failed") {
        statusElement.innerHTML = `<div class="alert error">${escapeHtml(session.error || "Search failed")}</div>`;
      }
      await loadResults(searchId);
      return;
    }
  }
}

async function loadResults(searchId) {
  const response = await fetch(`/api/results/${searchId}`);
  if (!response.ok) return;
  const data = await response.json();
  const report = data.report;
  const breakdown = report.sentiment_breakdown;
  document.getElementById("results").innerHTML = `
    <section class="metric-grid">
      <div class="metric-card"><div><span>Total items</span><strong>${report.total_mentions}</strong></div></div>
      <div class="metric-card"><div><span>Positive</span><strong>${breakdown.positive || 0}</strong></div></div>
      <div class="metric-card"><div><span>Negative</span><strong>${breakdown.negative || 0}</strong></div></div>
      <div class="metric-card"><div><span>Sources</span><strong>${Object.keys(report.platform_distribution).length}</strong></div></div>
    </section>
    <section class="card discussion-card">
      <div class="card-header"><h2>Evidence and results</h2></div>
      <div class="discussion-list">
        <article><p>${escapeHtml(report.summary)}</p></article>
        ${(report.most_relevant || []).map((item) => {
          const sentiment = ["positive", "negative", "neutral"].includes(item.sentiment) ? item.sentiment : "neutral";
          const sourceUrl = /^https?:\/\//i.test(item.url || "") ? item.url : "";
          return `
            <article>
              <div class="discussion-meta"><span class="sentiment-pill ${sentiment}">${sentiment}</span><span>${item.source_type === "engagement_signal" ? "LinkedIn engagement" : escapeHtml(item.platform)}</span><span>source not independently verified</span></div>
              <p>${escapeHtml(item.content)}</p>
              <div class="discussion-footer"><span>${escapeHtml(item.author || "Unknown author")}</span>${sourceUrl ? `<a href="${escapeHtml(sourceUrl)}" target="_blank" rel="noopener noreferrer">View source</a>` : ""}</div>
            </article>
          `;
        }).join("") || '<div class="empty-state">No public items were collected for this search.</div>'}
      </div>
    </section>
    <section class="export-bar"><div><strong>Download report</strong></div><div><a href="/api/reports/${searchId}/pdf">PDF</a><a href="/api/reports/${searchId}/csv">CSV</a><a href="/api/reports/${searchId}/json">JSON</a></div></section>
  `;
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value || "";
  return div.innerHTML;
}
