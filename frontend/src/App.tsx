import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  BarChart3,
  Bell,
  Building2,
  Database,
  Download,
  FileJson,
  Globe2,
  Layers3,
  MapPin,
  MessageCircle,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import ChatPanel from "./ChatPanel";
import BulkSearchPanel from "./BulkSearchPanel";

type PlatformStatus = {
  status: string;
  reason: string | null;
};

type Item = {
  id: string;
  platform: string;
  entity: string;
  author: string | null;
  content: string;
  url: string;
  published_at: string | null;
  collected_at: string;
  likes: number | null;
  comments: number | null;
  shares: number | null;
  sentiment: string;
  sentiment_confidence: number | null;
  topics: string[];
  relevance_score: number | null;
  source_type: string;
  verification_status: string;
};

type SupabaseContacts = {
  status: string;
  contact_count: number | null;
  domain: string | null;
  table?: string | null;
  matched_column?: string | null;
  reason?: string | null;
};

type CompanyProfile = {
  status: string;
  is_company_or_brand: boolean;
  company_name: string;
  domain: string | null;
  website: string | null;
  overview: string;
  products_services: string[];
  business_model: string;
  headquarters: string;
  supabase_contacts?: SupabaseContacts;
  reason?: string | null;
};

type Report = {
  total_mentions: number;
  sentiment_breakdown: Record<string, number>;
  platform_distribution: Record<string, number>;
  trending_topics: Array<{ topic: string; count: number }>;
  positive_feedback: Item[];
  negative_feedback: Item[];
  most_relevant: Item[];
  platform_comparison: Record<string, Record<string, number>>;
  summary: string;
  company_profile?: CompanyProfile;
};

const PLATFORM_OPTIONS = [
  ["reddit", "Reddit"],
  ["x", "X"],
  ["instagram", "Instagram"],
  ["bitscale", "Bitscale (LinkedIn engagement)"],
  ["youtube", "YouTube"],
  ["google", "Google / News"],
  ["web", "Blogs / Forums"],
] as const;

function displayContent(item: Item): string {
  if (item.platform !== "google") return item.content;

  let text = item.content;
  for (let pass = 0; pass < 3; pass += 1) {
    const decoded = new DOMParser().parseFromString(text, "text/html").body.textContent || "";
    if (decoded === text) break;
    text = decoded;
  }
  return text
    .replace(/\u00a0/g, " ")
    .replace(/[^\S\n]+/g, " ")
    .replace(/ *\n */g, "\n")
    .trim();
}

export default function App() {
  const [query, setQuery] = useState("");
  const [platforms, setPlatforms] = useState<string[]>([]);
  const [dateRange, setDateRange] = useState("all");
  const [sentiment, setSentiment] = useState("all");
  const [searchId, setSearchId] = useState("");
  const [status, setStatus] = useState("");
  const [progress, setProgress] = useState(0);
  const [items, setItems] = useState<Item[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [platformStatus, setPlatformStatus] = useState<Record<string, PlatformStatus>>({});
  const [history, setHistory] = useState<string[]>(() =>
    JSON.parse(localStorage.getItem("searchHistory") || "[]"),
  );
  const [error, setError] = useState("");
  const [activePage, setActivePage] = useState<"overview" | "chat" | "bulk">("overview");

  useEffect(() => {
    if (!searchId || status === "completed" || status === "failed") return;
    const timer = window.setInterval(async () => {
      try {
        const response = await fetch(`/api/search/${searchId}`);
        if (!response.ok) throw new Error("Unable to read search status");
        const session = await response.json();
        setStatus(session.status);
        setProgress(session.progress);
        if (session.status === "completed" || session.status === "failed") {
          if (session.status === "failed") setError(session.error || "Search failed");
          await loadResults(searchId);
          window.clearInterval(timer);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Search failed");
        window.clearInterval(timer);
      }
    }, 1000);
    return () => window.clearInterval(timer);
  }, [searchId, status]);

  async function loadResults(id: string) {
    const response = await fetch(`/api/results/${id}`);
    if (!response.ok) throw new Error("Unable to load results");
    const data = await response.json();
    setItems(data.items);
    setReport(data.report);
    setPlatformStatus(data.platform_status);
  }

  async function submitSearch(event: React.FormEvent) {
    event.preventDefault();
    if (query.trim().length < 2) return;
    setError("");
    setStatus("queued");
    setProgress(0);
    setItems([]);
    setReport(null);
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        query,
        platforms,
        date_range: dateRange,
        sentiment,
        language: "all",
      }),
    });
    if (!response.ok) {
      setError("Could not start the search");
      return;
    }
    const data = await response.json();
    setSearchId(data.search_id);
    setStatus(data.status);
    const nextHistory = [query, ...history.filter((entry) => entry !== query)].slice(0, 8);
    setHistory(nextHistory);
    localStorage.setItem("searchHistory", JSON.stringify(nextHistory));
  }

  const sentimentData = useMemo(() => {
    if (!report) return [];
    return ["positive", "negative", "neutral"].map((key) => ({
      key,
      value: report.sentiment_breakdown[key] || 0,
    }));
  }, [report]);

  function togglePlatform(platform: string) {
    setPlatforms((current) =>
      current.includes(platform)
        ? current.filter((entry) => entry !== platform)
        : [...current, platform],
    );
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><Sparkles size={20} /></div>
          <span>Universal<span>IQ</span></span>
        </div>
        <nav>
          <button className={`nav-item ${activePage === "overview" ? "active" : ""}`} onClick={() => setActivePage("overview")}><Activity size={18} />Overview</button>
          <button className={`nav-item ${activePage === "chat" ? "active" : ""}`} onClick={() => setActivePage("chat")}><MessageCircle size={18} />AI Chat</button>
          <button className={`nav-item ${activePage === "bulk" ? "active" : ""}`} onClick={() => setActivePage("bulk")}><Layers3 size={18} />Bulk Search</button>
          <button className="nav-item"><BarChart3 size={18} />Analytics</button>
          <button className="nav-item"><Globe2 size={18} />Sources</button>
          <button className="nav-item"><FileJson size={18} />Reports</button>
        </nav>
        <div className="sidebar-bottom">
          <button className="nav-item"><Settings size={18} />Settings</button>
          <div className="agent-status"><span />Agent online</div>
        </div>
      </aside>

      <main>
        <header className="topbar">
          <div>
            <p className="eyebrow">INTELLIGENCE CONSOLE</p>
            <h1>{activePage === "chat" ? "AI Chat" : activePage === "bulk" ? "Bulk Search" : "Social Intelligence"}</h1>
          </div>
          <div className="top-actions">
            <button className={`view-tab ${activePage === "overview" ? "active" : ""}`} onClick={() => setActivePage("overview")}>Search</button>
            <button className={`view-tab ${activePage === "chat" ? "active" : ""}`} onClick={() => setActivePage("chat")}>AI Chat</button>
            <button className={`view-tab ${activePage === "bulk" ? "active" : ""}`} onClick={() => setActivePage("bulk")}><Layers3 size={14} /> Bulk Search</button>
            <button className="icon-button" aria-label="Notifications"><Bell size={18} /></button>
            <div className="avatar">PK</div>
          </div>
        </header>

        <div className="content">
          {activePage === "chat" ? <ChatPanel /> : activePage === "bulk" ? (
            <BulkSearchPanel
              platformOptions={PLATFORM_OPTIONS.map(([value, label]): [string, string] => [value, label])}
              selectedPlatforms={platforms}
              dateRange={dateRange}
              sentiment={sentiment}
              onTogglePlatform={togglePlatform}
              onDateRangeChange={setDateRange}
              onSentimentChange={setSentiment}
            />
          ) : (
          <>
          <section className="search-panel">
            <form onSubmit={submitSearch}>
              <div className="search-row">
                <div className="search-input">
                  <Search size={20} />
                  <input
                    value={query}
                    onChange={(event) => setQuery(event.target.value)}
                    placeholder="Ask anything — a person, company, brand, topic..."
                  />
                </div>
                <button className="search-button" type="submit">Analyze</button>
              </div>
              <div className="filters">
                <label>
                  Date range
                  <select value={dateRange} onChange={(event) => setDateRange(event.target.value)}>
                    <option value="all">All time</option>
                    <option value="today">Today</option>
                    <option value="last_7_days">Last 7 days</option>
                    <option value="last_30_days">Last 30 days</option>
                  </select>
                </label>
                <label>
                  Sentiment
                  <select value={sentiment} onChange={(event) => setSentiment(event.target.value)}>
                    <option value="all">All sentiments</option>
                    <option value="positive">Positive</option>
                    <option value="negative">Negative</option>
                    <option value="neutral">Neutral</option>
                  </select>
                </label>
                <div className="platform-filter">
                  <span>Platforms</span>
                  <div>
                    {PLATFORM_OPTIONS.map(([value, label]) => (
                      <button
                        type="button"
                        key={value}
                        className={platforms.includes(value) ? "selected" : ""}
                        onClick={() => togglePlatform(value)}
                      >
                        {label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </form>
            {history.length > 0 && (
              <div className="history">
                <span>Recent</span>
                {history.slice(0, 5).map((entry) => (
                  <button type="button" key={entry} onClick={() => setQuery(entry)}>{entry}</button>
                ))}
              </div>
            )}
          </section>

          {error && <div className="alert error">{error}</div>}
          {searchId && status !== "completed" && (
            <div className="progress-card">
              <div><span className="spinner" /><strong>{status === "failed" ? "Stopped" : "Research in progress"}</strong></div>
              <div className="progress-track"><div style={{ width: `${progress}%` }} /></div>
              <span>{progress}%</span>
            </div>
          )}

          {report && (
            <>
              {report.company_profile && (report.company_profile.is_company_or_brand || report.company_profile.domain) && (
                <section className="card company-card">
                  <CardHeader title={report.company_profile.company_name || "Company Profile"} icon={<Building2 size={17} />} />
                  <div className="company-body">
                    <div className="company-meta">
                      <span className="model-pill">{report.company_profile.business_model}</span>
                      {report.company_profile.headquarters && (
                        <span className="company-meta-item">
                          <MapPin size={14} /> {report.company_profile.headquarters}
                        </span>
                      )}
                      {report.company_profile.domain && (
                        <a
                          className="company-meta-item company-domain"
                          href={report.company_profile.website || `https://${report.company_profile.domain}`}
                          target="_blank"
                          rel="noreferrer"
                        >
                          <Globe2 size={14} /> {report.company_profile.domain}
                        </a>
                      )}
                      {report.company_profile.supabase_contacts && (
                        <span className={`supabase-pill ${report.company_profile.supabase_contacts.status}`}>
                          <Database size={13} />
                          {report.company_profile.supabase_contacts.status === "connected"
                            ? `${report.company_profile.supabase_contacts.contact_count ?? 0} Supabase contacts`
                            : report.company_profile.supabase_contacts.reason || "Supabase unavailable"}
                        </span>
                      )}
                    </div>

                    {report.company_profile.overview && (
                      <p className="company-overview">{report.company_profile.overview}</p>
                    )}

                    {report.company_profile.products_services.length > 0 && (
                      <div className="company-products">
                        <span>Products &amp; Services</span>
                        <div>
                          {report.company_profile.products_services.map((item) => (
                            <span key={item} className="product-chip">{item}</span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </section>
              )}

              <section className="metric-grid">
                <Metric label="Total items" value={report.total_mentions.toLocaleString()} icon={<Activity />} />
                <Metric label="Positive" value={report.sentiment_breakdown.positive || 0} accent="positive" icon={<TrendingUp />} />
                <Metric label="Negative" value={report.sentiment_breakdown.negative || 0} accent="negative" icon={<AlertCircle />} />
                <Metric label="Sources" value={Object.keys(report.platform_distribution).length} icon={<Globe2 />} />
              </section>

              <section className="dashboard-grid">
                <div className="card sentiment-card">
                  <CardHeader title="Sentiment distribution" />
                  <div className="sentiment-bars">
                    {sentimentData.map((entry) => (
                      <div className="sentiment-bar" key={entry.key}>
                        <div>
                          <span>{entry.key}</span>
                          <strong>{entry.value}</strong>
                        </div>
                        <div className="bar-track">
                          <div className={entry.key} style={{
                            width: `${report.total_mentions ? (entry.value / report.total_mentions) * 100 : 0}%`,
                          }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="card topics-card">
                  <CardHeader title="Frequent topics in this search" icon={<TrendingUp size={17} />} />
                  <div className="topic-list">
                    {report.trending_topics.slice(0, 8).map((topic, index) => (
                      <div key={topic.topic}>
                        <span className="topic-rank">{index + 1}</span>
                        <span>{topic.topic}</span>
                        <strong>{topic.count}</strong>
                      </div>
                    ))}
                  </div>
                </div>
              </section>

              <section className="card source-card">
                <CardHeader title="Source coverage" icon={<ShieldCheck size={17} />} />
                <div className="coverage-grid">
                  {Object.entries(platformStatus).map(([name, state]) => (
                    <div key={name}>
                      <span className={`status-dot ${state.status}`}>{name}</span>
                      <strong>{state.status.replace("_", " ")}</strong>
                      {state.reason && <small>{state.reason}</small>}
                    </div>
                  ))}
                  {Object.keys(platformStatus).length === 0 && (
                    <small>No platform data has been collected yet.</small>
                  )}
                </div>
              </section>

              <section className="card discussion-card">
                <CardHeader title="Most relevant items" />
                <div className="discussion-list">
                  {report.most_relevant.map((item) => (
                    <article key={item.id}>
                      <div className="discussion-meta">
                        <span className={`sentiment-pill ${item.sentiment}`}>{item.sentiment}</span>
                        <span>{item.source_type === "engagement_signal" ? "LinkedIn engagement" : item.platform}</span>
                        <span className="uncertain">source not independently verified</span>
                      </div>
                      <p>{displayContent(item)}</p>
                      <div className="discussion-footer">
                        <span>{item.author || "Unknown author"} · relevance {Math.round((item.relevance_score || 0) * 100)}%</span>
                        {item.url && <a href={item.url} target="_blank" rel="noreferrer">View source</a>}
                      </div>
                    </article>
                  ))}
                  {report.most_relevant.length === 0 && (
                    <div className="empty-state">No public items were collected for this search.</div>
                  )}
                </div>
              </section>

              {searchId && (
                <section className="export-bar">
                  <div>
                    <strong>Download report</strong>
                    <span>Evidence and AI interpretation are exported separately.</span>
                  </div>
                  <div>
                    <a href={`/api/reports/${searchId}/pdf`}><Download size={16} />PDF</a>
                    <a href={`/api/reports/${searchId}/csv`}><Download size={16} />CSV</a>
                    <a href={`/api/reports/${searchId}/json`}><FileJson size={16} />JSON</a>
                  </div>
                </section>
              )}
            </>
          )}
          </>
          )}
        </div>
      </main>
    </div>
  );
}

function Metric({ label, value, accent, icon }: {
  label: string;
  value: string | number;
  accent?: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="metric-card">
      <div className={accent ? `metric-icon ${accent}` : "metric-icon"}>{icon}</div>
      <div><span>{label}</span><strong>{value}</strong></div>
    </div>
  );
}

function CardHeader({ title, icon }: { title: string; icon?: React.ReactNode }) {
  return <div className="card-header"><h2>{title}</h2>{icon}</div>;
}
