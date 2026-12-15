const platformOptions = ["reddit", "x", "instagram", "linkedin", "youtube", "google", "web"];
const selectedPlatforms = new Set();

const platformContainer = document.getElementById("platforms");
platformOptions.forEach((name) => {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = name === "x" ? "X" : name[0].toUpperCase() + name.slice(1);
  button.addEventListener("click", () => {
    if (selectedPlatforms.has(name)) selectedPlatforms.delete(name);
    else selectedPlatforms.add(name);
    button.classList.toggle("selected");
  });
  platformContainer.appendChild(button);
});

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

async function poll(searchId) {
  const statusElement = document.getElementById("status");
  for (let attempt = 0; attempt < 120; attempt++) {
    await new Promise((resolve) => setTimeout(resolve, 1000));
    const response = await fetch(`/api/search/${searchId}`);
    if (!response.ok) continue;
    const session = await response.json();
    statusElement.innerHTML = `<div class="progress-card"><strong>${session.status}</strong><div class="progress-track"><div style="width:${session.progress}%"></div></div><span>${session.progress}%</span></div>`;
    if (session.status === "completed" || session.status === "failed") {
      if (session.status === "failed") {
        statusElement.innerHTML = `<div class="alert error">${session.error || "Search failed"}</div>`;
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
      <div class="metric-card"><div><span>Total mentions</span><strong>${report.total_mentions}</strong></div></div>
      <div class="metric-card"><div><span>Positive</span><strong>${breakdown.positive || 0}</strong></div></div>
      <div class="metric-card"><div><span>Negative</span><strong>${breakdown.negative || 0}</strong></div></div>
      <div class="metric-card"><div><span>Sources</span><strong>${Object.keys(report.platform_distribution).length}</strong></div></div>
    </section>
    <section class="card discussion-card">
      <div class="card-header"><h2>Evidence and discussion summary</h2></div>
      <div class="discussion-list">
        <article><p>${escapeHtml(report.summary)}</p></article>
        ${(report.most_relevant || []).map((item) => `
          <article>
            <div class="discussion-meta"><span class="sentiment-pill ${item.sentiment}">${item.sentiment}</span><span>${item.platform}</span></div>
            <p>${escapeHtml(item.content)}</p>
            <div class="discussion-footer"><span>${item.author || "Unknown author"}</span>${item.url ? `<a href="${item.url}" target="_blank" rel="noreferrer">View source</a>` : ""}</div>
          </article>
        `).join("") || '<div class="empty-state">No verified evidence matched this search.</div>'}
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
