import { FormEvent, useEffect, useState } from "react";
import { Download, FileUp, Search } from "lucide-react";

type BulkItem = {
  query: string;
  search_id: string;
  status: string;
  error: string | null;
  total_mentions: number;
};

type BulkBatch = {
  batch_id: string;
  status: string;
  progress: number;
  total_queries: number;
  items: BulkItem[];
};

type Props = {
  platformOptions: Array<[string, string]>;
  selectedPlatforms: string[];
  dateRange: string;
  sentiment: string;
  onTogglePlatform: (platform: string) => void;
  onDateRangeChange: (value: string) => void;
  onSentimentChange: (value: string) => void;
};

export default function BulkSearchPanel({
  platformOptions,
  selectedPlatforms,
  dateRange,
  sentiment,
  onTogglePlatform,
  onDateRangeChange,
  onSentimentChange,
}: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [batch, setBatch] = useState<BulkBatch | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!batch || ["completed", "failed"].includes(batch.status)) return;
    let active = true;
    const timer = window.setInterval(async () => {
      try {
        const response = await fetch(`/api/bulk-search/${batch.batch_id}`);
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.detail || "Unable to read bulk search status.");
        if (active) setBatch(payload as BulkBatch);
      } catch (reason) {
        if (active) setError(reason instanceof Error ? reason.message : "Unable to read bulk search status.");
        window.clearInterval(timer);
      }
    }, 1500);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [batch?.batch_id, batch?.status]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!file || busy) return;
    setBusy(true);
    setError("");
    setBatch(null);
    try {
      const body = new FormData();
      body.append("upload", file);
      body.append("platforms", JSON.stringify(selectedPlatforms));
      body.append("date_range", dateRange);
      body.append("sentiment", sentiment);
      body.append("language", "all");
      const response = await fetch("/api/bulk-search", { method: "POST", body });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Could not start bulk search.");
      setBatch({
        ...payload,
        progress: 0,
        items: [],
      } as BulkBatch);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not start bulk search.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="bulk-page">
      <div className="chat-heading">
        <div className="chat-heading-icon"><Search size={20} /></div>
        <div>
          <p className="eyebrow">MULTI-QUERY RESEARCH</p>
          <h2>Bulk Search</h2>
          <span>Upload a list and run each query across the selected sources.</span>
        </div>
      </div>

      <form className="search-panel bulk-form" onSubmit={submit}>
        <label className="bulk-file-picker">
          <FileUp size={21} />
          <span>{file ? file.name : "Choose a CSV, TXT, or XLSX file"}</span>
          <input
            type="file"
            accept=".csv,.txt,.xlsx"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
          />
        </label>
        <p className="bulk-help">
          CSV/XLSX: one query per row, using a <code>query</code> column or the first column.
          TXT: one query per line. Blank and duplicate rows are skipped; up to 25 unique queries
          per upload (2 MB maximum).
        </p>
        <div className="filters bulk-filters">
          <label>
            Date range
            <select value={dateRange} onChange={(event) => onDateRangeChange(event.target.value)}>
              <option value="all">All time</option>
              <option value="today">Today</option>
              <option value="last_7_days">Last 7 days</option>
              <option value="last_30_days">Last 30 days</option>
            </select>
          </label>
          <label>
            Sentiment
            <select value={sentiment} onChange={(event) => onSentimentChange(event.target.value)}>
              <option value="all">All sentiments</option>
              <option value="positive">Positive</option>
              <option value="negative">Negative</option>
              <option value="neutral">Neutral</option>
            </select>
          </label>
          <div className="platform-filter">
            <span>Platforms</span>
            <div>
              {platformOptions.map(([value, label]) => (
                <button
                  type="button"
                  key={value}
                  className={selectedPlatforms.includes(value) ? "selected" : ""}
                  onClick={() => onTogglePlatform(value)}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
        </div>
        <button className="search-button bulk-submit" type="submit" disabled={!file || busy}>
          <Search size={17} /> {busy ? "Starting…" : "Run bulk search"}
        </button>
      </form>

      {error && <div className="alert error" role="alert">{error}</div>}

      {batch && (
        <section className="card bulk-results">
          <div className="card-header">
            <h2>Queries · {batch.items.length || batch.total_queries}</h2>
            <span className={`bulk-state ${batch.status}`}>{batch.status} · {batch.progress}%</span>
          </div>
          <div className="bulk-progress"><div style={{ width: `${batch.progress}%` }} /></div>
          <div className="bulk-query-list">
            {batch.items.map((item) => (
              <article key={item.search_id}>
                <div className="bulk-query-details">
                  <strong>{item.query}</strong>
                  {item.error && <small>{item.error}</small>}
                </div>
                <span className={`status-dot ${item.status}`}>{item.status}</span>
                {item.status === "completed" && (
                  <>
                    <span className="bulk-count">{item.total_mentions} results</span>
                    <a className="bulk-download" href={`/api/reports/${item.search_id}/csv`} aria-label={`Download results for ${item.query}`}>
                      <Download size={15} /> CSV
                    </a>
                  </>
                )}
              </article>
            ))}
          </div>
          {batch.status === "completed" && batch.items.length > 0 && (
            <a className="bulk-all-download" href={`/api/bulk-search/${batch.batch_id}/csv`}>
              <Download size={16} /> Download combined CSV
            </a>
          )}
        </section>
      )}
    </section>
  );
}
