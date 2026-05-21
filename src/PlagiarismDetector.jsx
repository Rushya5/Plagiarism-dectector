import { useState, useRef, useCallback } from "react";

// ── Constants ──────────────────────────────────────────────────────────────────
const API_BASE = "http://localhost:5000/api";

// ── Helpers ────────────────────────────────────────────────────────────────────
const verdictColor = (v) => {
  if (v === "Plagiarized") return "var(--color-text-danger)";
  if (v === "Suspicious")  return "var(--color-text-warning)";
  return "var(--color-text-success)";
};

const verdictBg = (v) => {
  if (v === "Plagiarized") return "var(--color-background-danger)";
  if (v === "Suspicious")  return "var(--color-background-warning)";
  return "var(--color-background-success)";
};

const verdictBorder = (v) => {
  if (v === "Plagiarized") return "var(--color-border-danger)";
  if (v === "Suspicious")  return "var(--color-border-warning)";
  return "var(--color-border-success)";
};

const sentenceHighlight = (s) => {
  if (s.status === "plagiarized") return "rgba(239,68,68,0.18)";
  if (s.status === "suspicious")  return "rgba(245,158,11,0.15)";
  return "transparent";
};

const sentenceTextColor = (s) => {
  if (s.status === "plagiarized") return "#fca5a5";
  if (s.status === "suspicious")  return "#fcd34d";
  return "inherit";
};

const sentenceBorder = (s) => {
  if (s.status === "plagiarized") return "2px solid rgba(239,68,68,0.5)";
  if (s.status === "suspicious")  return "2px solid rgba(245,158,11,0.5)";
  return "none";
};

const formatFileSize = (bytes) => {
  if (bytes < 1024)        return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
};

// ── Sub-components ─────────────────────────────────────────────────────────────

/** Circular progress ring showing plagiarism percentage */
function ScoreRing({ pct, color }) {
  const r = 54;
  const circ = 2 * Math.PI * r;
  const offset = circ - (pct / 100) * circ;
  return (
    <svg width="140" height="140" viewBox="0 0 140 140" aria-hidden="true">
      <circle cx="70" cy="70" r={r} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="10" />
      <circle
        cx="70" cy="70" r={r} fill="none"
        stroke={color} strokeWidth="10"
        strokeDasharray={circ} strokeDashoffset={offset}
        strokeLinecap="round"
        style={{ transform: "rotate(-90deg)", transformOrigin: "70px 70px", transition: "stroke-dashoffset 1s ease" }}
      />
      <text x="70" y="66" textAnchor="middle" fill={color} fontSize="22" fontWeight="700" fontFamily="Outfit,sans-serif">{pct}%</text>
      <text x="70" y="84" textAnchor="middle" fill="rgba(255,255,255,0.4)" fontSize="11" fontFamily="Outfit,sans-serif">similarity</text>
    </svg>
  );
}

/** Single metric card */
function MetricCard({ label, value, icon, color }) {
  return (
    <div className="glass-card" style={{ borderRadius: "var(--border-radius-lg)", padding: "1.25rem", position: "relative", overflow: "hidden" }}>
      <div style={{ position: "absolute", top: -20, right: -20, width: 80, height: 80, borderRadius: "50%", background: color, filter: "blur(40px)", opacity: 0.12 }} />
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
        <div style={{ width: 32, height: 32, borderRadius: 8, background: "var(--color-background-glass)", display: "flex", alignItems: "center", justifyContent: "center", color }}>
          <i className={`ti ${icon}`} style={{ fontSize: 18 }} aria-hidden="true" />
        </div>
        <span style={{ fontSize: 13, color: "var(--color-text-secondary)", fontWeight: 500 }}>{label}</span>
      </div>
      <div style={{ fontSize: 30, fontWeight: 700, color: "var(--color-text-primary)", paddingLeft: 42 }}>{value}</div>
    </div>
  );
}

/** Tooltip shown on hover over a flagged sentence */
function SentenceTooltip({ sentence }) {
  return (
    <span className="fade-in" style={{
      position: "absolute", bottom: "calc(100% + 8px)", left: "50%",
      transform: "translateX(-50%)", zIndex: 100,
      background: "rgba(12,14,20,0.97)", border: "1px solid var(--color-border-secondary)",
      backdropFilter: "blur(16px)", borderRadius: "var(--border-radius-lg)",
      padding: "14px 16px", fontSize: 13, lineHeight: 1.6,
      boxShadow: "0 12px 32px rgba(0,0,0,0.6)",
      whiteSpace: "normal", minWidth: 280, maxWidth: 340,
      color: "var(--color-text-primary)",
    }}>
      {/* Score */}
      <div style={{ fontWeight: 700, marginBottom: 8, fontSize: 15, display: "flex", alignItems: "center", gap: 8,
        color: sentence.status === "plagiarized" ? "var(--color-text-danger)" : "var(--color-text-warning)" }}>
        <i className="ti ti-percentage" aria-hidden="true" />
        {sentence.similarity}% Similarity
        <span style={{ marginLeft: "auto", fontSize: 11, fontWeight: 500, textTransform: "uppercase",
          letterSpacing: 1, color: "var(--color-text-tertiary)" }}>
          {sentence.status}
        </span>
      </div>
      {/* Source */}
      {sentence.source && (
        <div style={{ marginBottom: 8 }}>
          <div style={{ fontSize: 10, color: "var(--color-text-tertiary)", fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 4 }}>Source</div>
          <div style={{ background: "rgba(255,255,255,0.05)", padding: "6px 10px", borderRadius: 6, border: "1px solid rgba(255,255,255,0.08)", fontSize: 12, color: "var(--color-text-secondary)" }}>
            {sentence.source}
          </div>
        </div>
      )}
      {/* Matched excerpt */}
      {sentence.matchedExcerpt && (
        <div>
          <div style={{ fontSize: 10, color: "var(--color-text-tertiary)", fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 4 }}>Matched Excerpt</div>
          <div style={{ fontStyle: "italic", color: "var(--color-text-secondary)", fontSize: 12, lineHeight: 1.5 }}>
            "{sentence.matchedExcerpt.length > 120 ? sentence.matchedExcerpt.slice(0, 120) + "…" : sentence.matchedExcerpt}"
          </div>
        </div>
      )}
      {/* Arrow */}
      <div style={{ position: "absolute", bottom: -6, left: "50%", transform: "translateX(-50%) rotate(45deg)",
        width: 12, height: 12, background: "rgba(12,14,20,0.97)",
        borderBottom: "1px solid var(--color-border-secondary)", borderRight: "1px solid var(--color-border-secondary)" }} />
    </span>
  );
}

// ── Upload Panel ───────────────────────────────────────────────────────────────
function UploadPanel({ file, onFileChange, onDrop, fileInputRef }) {
  const [dragging, setDragging] = useState(false);

  const handleDragOver = (e) => { e.preventDefault(); setDragging(true); };
  const handleDragLeave = () => setDragging(false);
  const handleDrop = (e) => { e.preventDefault(); setDragging(false); onDrop(e); };

  return (
    <div className="glass-panel" style={{ borderRadius: "var(--border-radius-xl)", padding: "1.5rem" }}>
      <p style={{ margin: "0 0 12px", fontSize: 13, fontWeight: 600, color: "var(--color-text-secondary)", textTransform: "uppercase", letterSpacing: 1 }}>
        Upload Document
      </p>
      <div
        role="button" tabIndex={0} aria-label="Upload document"
        style={{
          display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
          padding: "2.5rem 1rem", border: "2px dashed",
          borderColor: dragging ? "var(--color-accent)" : file ? "var(--color-accent)" : "var(--color-border-primary)",
          borderRadius: "var(--border-radius-lg)",
          background: dragging ? "rgba(99,102,241,0.08)" : file ? "rgba(99,102,241,0.04)" : "var(--color-background-glass)",
          cursor: "pointer", transition: "all 0.25s ease",
        }}
        onClick={() => fileInputRef.current?.click()}
        onKeyDown={(e) => e.key === "Enter" && fileInputRef.current?.click()}
        onDragOver={handleDragOver} onDragLeave={handleDragLeave} onDrop={handleDrop}
      >
        <div style={{
          width: 52, height: 52, borderRadius: 14,
          background: file ? "var(--color-accent-gradient)" : "rgba(255,255,255,0.05)",
          display: "flex", alignItems: "center", justifyContent: "center",
          marginBottom: 14, transition: "all 0.25s ease",
          boxShadow: file ? "0 4px 16px rgba(99,102,241,0.4)" : "none",
        }}>
          <i className={`ti ${file ? "ti-file-check" : "ti-file-upload"}`}
            style={{ fontSize: 26, color: file ? "#fff" : "var(--color-text-tertiary)" }} aria-hidden="true" />
        </div>

        {file ? (
          <div style={{ textAlign: "center" }}>
            <p style={{ margin: "0 0 4px", fontWeight: 600, color: "var(--color-text-primary)", fontSize: 15 }}>{file.name}</p>
            <p style={{ margin: 0, fontSize: 13, color: "var(--color-accent)", fontWeight: 500 }}>{formatFileSize(file.size)}</p>
          </div>
        ) : (
          <div style={{ textAlign: "center" }}>
            <p style={{ margin: "0 0 6px", fontWeight: 500, color: "var(--color-text-primary)", fontSize: 15 }}>
              {dragging ? "Drop it here" : "Click or drag & drop"}
            </p>
            <p style={{ margin: 0, fontSize: 12, color: "var(--color-text-secondary)" }}>PDF · DOCX · TXT — max 20 MB</p>
          </div>
        )}
        <input ref={fileInputRef} type="file" accept=".txt,.pdf,.docx" style={{ display: "none" }} onChange={onFileChange} />
      </div>
    </div>
  );
}

// ── Settings Panel ─────────────────────────────────────────────────────────────
function SettingsPanel({ threshold, setThreshold, loading, file, onAnalyze }) {
  const suspiciousThreshold = Math.round(threshold * 0.8);
  return (
    <div className="glass-panel" style={{ borderRadius: "var(--border-radius-xl)", padding: "1.5rem", display: "flex", flexDirection: "column", gap: 20 }}>
      <p style={{ margin: 0, fontSize: 13, fontWeight: 600, color: "var(--color-text-secondary)", textTransform: "uppercase", letterSpacing: 1 }}>
        Detection Settings
      </p>

      {/* Threshold slider */}
      <div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <span style={{ fontSize: 14, color: "var(--color-text-secondary)" }}>Similarity threshold</span>
          <div style={{ background: "var(--color-background-glass)", padding: "4px 14px", borderRadius: 20, border: "1px solid var(--color-border-primary)" }}>
            <span style={{ fontSize: 16, fontWeight: 700, color: "var(--color-accent)" }}>{threshold}%</span>
          </div>
        </div>
        <input type="range" min="50" max="95" step="1" value={threshold}
          onChange={(e) => setThreshold(Number(e.target.value))}
          aria-label="Similarity threshold" />
        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "var(--color-text-tertiary)", marginTop: 6, fontWeight: 500 }}>
          <span>50% lenient</span><span>95% strict</span>
        </div>
      </div>

      {/* Legend */}
      <div style={{ fontSize: 13, color: "var(--color-text-tertiary)", background: "var(--color-background-glass)", border: "1px solid var(--color-border-primary)", borderRadius: "var(--border-radius-md)", padding: "12px 14px", lineHeight: 1.8 }}>
        {[
          { dot: "var(--color-text-danger)",  label: "Plagiarized", rule: `≥ ${threshold}%` },
          { dot: "var(--color-text-warning)", label: "Suspicious",  rule: `≥ ${suspiciousThreshold}%` },
          { dot: "var(--color-text-tertiary)",label: "Clean",       rule: `< ${suspiciousThreshold}%` },
        ].map(({ dot, label, rule }) => (
          <div key={label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <span style={{ width: 9, height: 9, borderRadius: "50%", background: dot, flexShrink: 0, boxShadow: `0 0 6px ${dot}80` }} />
            <span style={{ color: "var(--color-text-primary)", fontWeight: 500, minWidth: 90 }}>{label}</span>
            <span style={{ marginLeft: "auto" }}>{rule}</span>
          </div>
        ))}
      </div>

      {/* Analyze button */}
      <button onClick={onAnalyze} disabled={loading || !file} className="btn-primary"
        style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}>
        {loading
          ? <><i className="ti ti-loader-2" style={{ fontSize: 18, animation: "spin 1s linear infinite" }} aria-hidden="true" /> Analyzing…</>
          : <><i className="ti ti-scan" style={{ fontSize: 18 }} aria-hidden="true" /> Run Analysis</>
        }
      </button>
    </div>
  );
}

// ── Document View Tab ──────────────────────────────────────────────────────────
function DocumentView({ sentences }) {
  const [hovered, setHovered] = useState(null);

  return (
    <div className="glass-panel fade-in" style={{ borderRadius: "var(--border-radius-xl)", padding: "2rem" }}>
      {/* Legend */}
      <div style={{ display: "inline-flex", gap: 20, marginBottom: 20, padding: "10px 16px",
        background: "var(--color-background-glass)", borderRadius: 100, border: "1px solid var(--color-border-primary)", fontSize: 13 }}>
        {[
          { color: "var(--color-text-danger)",  label: "Plagiarized" },
          { color: "var(--color-text-warning)", label: "Suspicious" },
          { color: "var(--color-text-tertiary)",label: "Clean" },
        ].map(({ color, label }) => (
          <span key={label} style={{ display: "flex", alignItems: "center", gap: 7, color: "var(--color-text-primary)", fontWeight: 500 }}>
            <span style={{ width: 9, height: 9, borderRadius: "50%", background: color, boxShadow: `0 0 6px ${color}80` }} />
            {label}
          </span>
        ))}
      </div>

      {/* Highlighted text */}
      <div style={{
        fontSize: 15, lineHeight: 2.1, color: "var(--color-text-primary)",
        fontFamily: "var(--font-sans)", letterSpacing: "0.2px",
        background: "rgba(0,0,0,0.2)", padding: "1.75rem", borderRadius: "var(--border-radius-lg)",
        border: "1px solid var(--color-border-primary)",
      }}>
        {sentences.map((s, i) => (
          <span key={i} style={{ position: "relative", display: "inline" }}>
            <span
              style={{
                background: sentenceHighlight(s),
                color: sentenceTextColor(s),
                borderRadius: 4,
                padding: s.status !== "clean" ? "2px 5px" : 0,
                cursor: s.status !== "clean" ? "pointer" : "default",
                marginRight: 4,
                transition: "background 0.2s",
                borderBottom: sentenceBorder(s),
              }}
              onMouseEnter={() => s.status !== "clean" && setHovered(i)}
              onMouseLeave={() => setHovered(null)}
            >
              {s.text}
              {hovered === i && s.status !== "clean" && <SentenceTooltip sentence={s} />}
            </span>
            {" "}
          </span>
        ))}
      </div>
    </div>
  );
}

// ── Sources Tab ────────────────────────────────────────────────────────────────
function SourcesView({ sources, threshold }) {
  if (!sources || sources.length === 0) {
    return (
      <div className="glass-panel fade-in" style={{ textAlign: "center", padding: "4rem 2rem", borderRadius: "var(--border-radius-xl)" }}>
        <div style={{ width: 80, height: 80, borderRadius: "50%", background: "rgba(16,185,129,0.1)", display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 16px" }}>
          <i className="ti ti-shield-check" style={{ fontSize: 40, color: "var(--color-text-success)" }} aria-hidden="true" />
        </div>
        <h3 style={{ fontSize: 20, margin: "0 0 8px", color: "var(--color-text-primary)" }}>No Matched Sources</h3>
        <p style={{ color: "var(--color-text-secondary)", margin: 0 }}>This document appears to be original.</p>
      </div>
    );
  }

  return (
    <div className="fade-in" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
      {[...sources].sort((a, b) => b.similarity - a.similarity).map((src, i) => (
        <div key={i} className="glass-card" style={{ borderRadius: "var(--border-radius-xl)", padding: "1.5rem", position: "relative", overflow: "hidden" }}>
          {/* Left accent bar */}
          <div style={{ position: "absolute", top: 0, left: 0, width: 4, height: "100%",
            background: src.similarity >= threshold ? "var(--color-text-danger)" : "var(--color-text-warning)" }} />

          <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 16, marginBottom: 14 }}>
            <div style={{ flex: 1 }}>
              <div style={{ display: "inline-flex", alignItems: "center", gap: 6, padding: "3px 10px",
                borderRadius: 100, background: "rgba(255,255,255,0.05)", border: "1px solid var(--color-border-primary)",
                fontSize: 11, fontWeight: 600, color: "var(--color-text-tertiary)", textTransform: "uppercase", letterSpacing: 1, marginBottom: 8 }}>
                <i className="ti ti-database" aria-hidden="true" /> Source {i + 1}
              </div>
              <h4 style={{ fontSize: 15, fontWeight: 600, color: "var(--color-text-primary)", margin: 0 }}>{src.title}</h4>
            </div>

            <div style={{ textAlign: "right", flexShrink: 0, background: "rgba(0,0,0,0.2)",
              padding: "10px 16px", borderRadius: "var(--border-radius-md)", border: "1px solid var(--color-border-primary)" }}>
              <div style={{ fontSize: 24, fontWeight: 700,
                color: src.similarity >= threshold ? "var(--color-text-danger)" : "var(--color-text-warning)" }}>
                {src.similarity}%
              </div>
              <div style={{ fontSize: 11, color: "var(--color-text-secondary)", fontWeight: 500, textTransform: "uppercase", letterSpacing: 0.5, marginTop: 3 }}>
                {src.matchedSentences} sentence{src.matchedSentences !== 1 ? "s" : ""}
              </div>
            </div>
          </div>

          {src.excerpt && (
            <div style={{ background: "rgba(0,0,0,0.25)", borderRadius: "var(--border-radius-md)", padding: "12px 14px",
              fontSize: 13, color: "var(--color-text-secondary)", lineHeight: 1.7, border: "1px solid var(--color-border-secondary)" }}>
              <div style={{ fontSize: 10, color: "var(--color-text-tertiary)", fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 5 }}>Matched Excerpt</div>
              <span style={{ fontStyle: "italic" }}>"{src.excerpt}"</span>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

// ── Report Tab ─────────────────────────────────────────────────────────────────
function ReportView({ result }) {
  const { metrics = {}, totalSentences, plagiarizedCount, suspiciousCount,
          highestSimilarityScore, highestSimilaritySentence, sources = [],
          threshold, avgSimilarity, overallSimilarity,
          modelUsed = "all-mpnet-base-v2", corpusSize = 0 } = result;

  const rows = [
    ["Model used",                     modelUsed],
    ["Corpus size",                    `${corpusSize} sentences`],
    ["Total sentences analysed",       totalSentences],
    ["Plagiarized sentences",          plagiarizedCount],
    ["Suspicious sentences",           suspiciousCount],
    ["Clean sentences",                totalSentences - plagiarizedCount - suspiciousCount],
    ["Plagiarism % (flagged/total)",   `${overallSimilarity}%`],
    ["Average similarity score",       `${avgSimilarity}%`],
    ["Highest similarity score",       `${highestSimilarityScore}%`],
    ["Matched sources",                sources.length],
    ["Detection threshold",            `${threshold}%`],
    ["Precision (pseudo)",             metrics.precision ?? "—"],
    ["Recall (pseudo)",                metrics.recall    ?? "—"],
    ["F1 Score (pseudo)",              metrics.f1Score   ?? "—"],
  ];

  return (
    <div className="glass-panel fade-in" style={{ borderRadius: "var(--border-radius-xl)", padding: "2rem" }}>
      <h3 style={{ margin: "0 0 20px", fontSize: 17, fontWeight: 600, color: "var(--color-text-primary)" }}>
        <i className="ti ti-report" style={{ marginRight: 8, color: "var(--color-accent)" }} aria-hidden="true" />
        Analysis Report
      </h3>

      {/* Stats table */}
      <div style={{ borderRadius: "var(--border-radius-md)", overflow: "hidden", border: "1px solid var(--color-border-primary)", marginBottom: 24 }}>
        {rows.map(([label, val], i) => (
          <div key={label} style={{
            display: "flex", justifyContent: "space-between", alignItems: "center",
            padding: "12px 16px", fontSize: 14,
            background: i % 2 === 0 ? "rgba(255,255,255,0.02)" : "transparent",
            borderBottom: i < rows.length - 1 ? "1px solid var(--color-border-secondary)" : "none",
          }}>
            <span style={{ color: "var(--color-text-secondary)" }}>{label}</span>
            <span style={{ fontWeight: 600, color: "var(--color-text-primary)" }}>{val}</span>
          </div>
        ))}
      </div>

      {/* Highest similarity sentence */}
      {highestSimilaritySentence && (
        <div>
          <div style={{ fontSize: 12, color: "var(--color-text-tertiary)", fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 8 }}>
            Highest Similarity Sentence
          </div>
          <div style={{ background: "rgba(239,68,68,0.08)", border: "1px solid rgba(239,68,68,0.2)", borderRadius: "var(--border-radius-md)", padding: "14px 16px", fontSize: 14, color: "#fca5a5", lineHeight: 1.7, fontStyle: "italic" }}>
            "{highestSimilaritySentence}"
          </div>
        </div>
      )}

      {/* Metrics note */}
      {metrics.note && (
        <p style={{ marginTop: 16, fontSize: 12, color: "var(--color-text-tertiary)", lineHeight: 1.6, fontStyle: "italic" }}>
          ℹ {metrics.note}
        </p>
      )}
    </div>
  );
}

// ── Main Component ─────────────────────────────────────────────────────────────
export default function PlagiarismDetector() {
  const [file, setFile]           = useState(null);
  const [threshold, setThreshold] = useState(75);   // default 75% — sensible for SBERT
  const [result, setResult]       = useState(null);
  const [loading, setLoading]     = useState(false);
  const [error, setError]         = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const fileInputRef              = useRef(null);

  // ── File handling ────────────────────────────────────────────────────────────
  const handleFileChange = useCallback((e) => {
    const f = e.target.files[0];
    if (!f) return;
    const ext = f.name.slice(f.name.lastIndexOf(".")).toLowerCase();
    if (![".pdf", ".docx", ".txt"].includes(ext)) {
      setError("Only PDF, DOCX, and TXT files are supported.");
      setFile(null);
      return;
    }
    setFile(f);
    setError("");
    setResult(null);
  }, []);

  const handleDrop = useCallback((e) => {
    const f = e.dataTransfer.files[0];
    if (!f) return;
    const ext = f.name.slice(f.name.lastIndexOf(".")).toLowerCase();
    if (![".pdf", ".docx", ".txt"].includes(ext)) {
      setError("Only PDF, DOCX, and TXT files are supported.");
      return;
    }
    setFile(f);
    setError("");
    setResult(null);
  }, []);

  // ── Analysis ─────────────────────────────────────────────────────────────────
  const analyze = async () => {
    if (!file) { setError("Please select a file to analyze."); return; }
    setLoading(true);
    setError("");
    setResult(null);
    setActiveTab("overview");

    const formData = new FormData();
    formData.append("file", file);
    formData.append("threshold", threshold);
    formData.append("topN", 3);

    try {
      const resp = await fetch(`${API_BASE}/analyze`, { method: "POST", body: formData });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ error: `Server error ${resp.status}` }));
        throw new Error(err.error || `Server error ${resp.status}`);
      }
      const data = await resp.json();
      setResult(data);
    } catch (err) {
      setError(`Analysis failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // ── Tabs config ──────────────────────────────────────────────────────────────
  const tabs = [
    { id: "overview", label: "Document View",    icon: "ti-file-text" },
    { id: "sources",  label: "Matched Sources",  icon: "ti-database" },
    { id: "report",   label: "Report",           icon: "ti-report" },
  ];

  return (
    <div style={{ maxWidth: 980, margin: "0 auto", padding: "3rem 1.5rem", minHeight: "100vh", position: "relative" }}>
      {/* Ambient orbs */}
      <div style={{ position: "fixed", top: -120, right: -120, width: 350, height: 350, borderRadius: "50%", background: "var(--color-accent)", filter: "blur(160px)", opacity: 0.12, zIndex: -1, pointerEvents: "none" }} />
      <div style={{ position: "fixed", bottom: -120, left: -120, width: 350, height: 350, borderRadius: "50%", background: "#a855f7", filter: "blur(160px)", opacity: 0.12, zIndex: -1, pointerEvents: "none" }} />

      {/* ── Header ── */}
      <header className="fade-in" style={{ marginBottom: "2.5rem", textAlign: "center" }}>
        <div className="floating" style={{ display: "inline-flex", alignItems: "center", justifyContent: "center",
          width: 68, height: 68, borderRadius: 20, background: "var(--color-background-glass)",
          border: "1px solid var(--color-border-primary)", boxShadow: "var(--shadow-glow)", marginBottom: 20 }}>
          <i className="ti ti-scan" style={{ fontSize: 34, color: "var(--color-accent)",
            background: "var(--color-accent-gradient)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }} aria-hidden="true" />
        </div>
        <h1 style={{ fontSize: 38, fontWeight: 700, margin: "0 0 10px",
          background: "linear-gradient(to right, #fff 30%, #94a3b8)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent", letterSpacing: "-0.5px" }}>
          Plagiarism Detector
        </h1>
        <p style={{ fontSize: 16, color: "var(--color-text-secondary)", margin: 0, maxWidth: 520, marginInline: "auto", lineHeight: 1.6 }}>
          Semantic similarity analysis using <strong style={{color:"var(--color-accent)"}}>all-mpnet-base-v2</strong> — detects exact copying and paraphrasing
        </p>
      </header>

      {/* ── Upload + Settings ── */}
      <div className="fade-in" style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem", marginBottom: "1.5rem" }}>
        <UploadPanel file={file} onFileChange={handleFileChange} onDrop={handleDrop} fileInputRef={fileInputRef} />
        <SettingsPanel threshold={threshold} setThreshold={setThreshold} loading={loading} file={file} onAnalyze={analyze} />
      </div>

      {/* ── Error ── */}
      {error && (
        <div role="alert" className="fade-in" style={{
          background: "var(--color-background-danger)", border: "1px solid var(--color-border-danger)",
          borderRadius: "var(--border-radius-lg)", padding: "14px 20px", fontSize: 14,
          color: "var(--color-text-danger)", marginBottom: "1.5rem", display: "flex", alignItems: "center", gap: 10 }}>
          <i className="ti ti-alert-circle" style={{ fontSize: 20 }} aria-hidden="true" /> {error}
        </div>
      )}

      {/* ── Results ── */}
      {result && (
        <div className="fade-in" style={{ animationDelay: "0.15s" }}>

          {/* Verdict banner */}
          <div className="glass-panel" style={{
            background: `linear-gradient(to right, ${verdictBg(result.verdict)}, transparent)`,
            border: `1px solid ${verdictBorder(result.verdict)}`,
            borderRadius: "var(--border-radius-xl)", padding: "2rem",
            display: "flex", alignItems: "center", gap: 28, marginBottom: "1.5rem",
            position: "relative", overflow: "hidden",
          }}>
            <div style={{ position: "absolute", top: -60, right: -60, width: 180, height: 180, borderRadius: "50%",
              background: verdictColor(result.verdict), filter: "blur(90px)", opacity: 0.08 }} />

            {/* Score ring — shows % of sentences plagiarized */}
            <ScoreRing pct={result.overallSimilarity} color={verdictColor(result.verdict)} />

            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 30, fontWeight: 700, color: verdictColor(result.verdict), marginBottom: 6, letterSpacing: "-0.5px" }}>
                {result.verdict}
              </div>
              <div style={{ fontSize: 14, color: "var(--color-text-secondary)", display: "flex", flexWrap: "wrap", gap: "6px 16px", alignItems: "center" }}>
                <span>Plagiarised sentences: <strong style={{ color: verdictColor(result.verdict) }}>{result.overallSimilarity}%</strong></span>
                <span style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--color-text-tertiary)" }} />
                <span>Avg similarity: <strong style={{ color: "var(--color-text-primary)" }}>{result.avgSimilarity}%</strong></span>
                <span style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--color-text-tertiary)" }} />
                <span>Highest match: <strong style={{ color: "var(--color-text-danger)" }}>{result.highestSimilarityScore}%</strong></span>
              </div>
              <div style={{ fontSize: 13, color: "var(--color-text-secondary)", display: "flex", flexWrap: "wrap", gap: "6px 16px", alignItems: "center", marginTop: 6 }}>
                <span><strong style={{ color: "var(--color-text-danger)" }}>{result.plagiarizedCount}</strong> plagiarized</span>
                <span style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--color-text-tertiary)" }} />
                <span><strong style={{ color: "var(--color-text-warning)" }}>{result.suspiciousCount}</strong> suspicious</span>
                <span style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--color-text-tertiary)" }} />
                <span><strong style={{ color: "var(--color-text-primary)" }}>{result.totalSentences}</strong> total sentences</span>
              </div>
            </div>
          </div>

          {/* Metric cards */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem", marginBottom: "1.75rem" }}>
            <MetricCard label="Total Sentences"  value={result.totalSentences}  icon="ti-align-justified" color="var(--color-accent)" />
            <MetricCard label="Plagiarized"       value={result.plagiarizedCount} icon="ti-alert-circle"    color="var(--color-text-danger)" />
            <MetricCard label="Suspicious"        value={result.suspiciousCount}  icon="ti-alert-triangle"  color="var(--color-text-warning)" />
            <MetricCard label="Matched Sources"   value={result.sources?.length || 0} icon="ti-database"   color="var(--color-text-info)" />
          </div>

          {/* Tabs */}
          <div style={{ display: "flex", gap: "0.75rem", marginBottom: "1.25rem" }}>
            {tabs.map((tab) => (
              <button key={tab.id} onClick={() => setActiveTab(tab.id)} style={{
                display: "flex", alignItems: "center", gap: 7,
                padding: "9px 18px", fontSize: 14, fontWeight: 500,
                color: activeTab === tab.id ? "#fff" : "var(--color-text-secondary)",
                background: activeTab === tab.id ? "rgba(255,255,255,0.1)" : "transparent",
                border: "1px solid", borderColor: activeTab === tab.id ? "rgba(255,255,255,0.18)" : "transparent",
                cursor: "pointer", borderRadius: 100, transition: "all 0.25s ease",
                boxShadow: activeTab === tab.id ? "0 4px 12px rgba(0,0,0,0.15)" : "none",
              }}>
                <i className={`ti ${tab.icon}`} style={{ fontSize: 17, color: activeTab === tab.id ? "var(--color-accent)" : "inherit" }} aria-hidden="true" />
                {tab.label}
              </button>
            ))}
          </div>

          {/* Tab content */}
          {activeTab === "overview" && <DocumentView sentences={result.sentences || []} />}
          {activeTab === "sources"  && <SourcesView  sources={result.sources || []} threshold={threshold} />}
          {activeTab === "report"   && <ReportView   result={result} />}
        </div>
      )}

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); border: 0; }
        @media (max-width: 640px) {
          div[style*="grid-template-columns: 1fr 1fr"] { grid-template-columns: 1fr !important; }
          div[style*="grid-template-columns: repeat(4"] { grid-template-columns: repeat(2, 1fr) !important; }
        }
      `}</style>
    </div>
  );
}
