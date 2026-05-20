import { useState, useRef } from "react";

const CORPUS_SOURCES = [
  { id: "academic", label: "Academic Papers", icon: "ti-school", color: "#6366f1" }
];

export default function PlagiarismDetector() {
  const [file, setFile] = useState(null);
  const [threshold, setThreshold] = useState(80);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [hoveredSentence, setHoveredSentence] = useState(null);
  const fileInputRef = useRef(null);

  const handleFileUpload = (e) => {
    const selectedFile = e.target.files[0];
    if (!selectedFile) return;
    
    const validExtensions = ['.pdf', '.docx', '.txt'];
    const extension = selectedFile.name.substring(selectedFile.name.lastIndexOf('.')).toLowerCase();
    
    if (!validExtensions.includes(extension)) {
      setError("Only PDF, DOCX, and TXT files are supported.");
      setFile(null);
      return;
    }
    
    setFile(selectedFile);
    setError("");
  };

  const analyze = async () => {
    if (!file) {
      setError("Please select a file to analyze.");
      return;
    }
    
    setLoading(true);
    setError("");
    setResult(null);
    setActiveTab("overview");

    const formData = new FormData();
    formData.append("file", file);
    formData.append("threshold", threshold);

    try {
      const resp = await fetch("http://localhost:5000/api/analyze", {
        method: "POST",
        body: formData,
      });

      if (!resp.ok) {
        const errData = await resp.json();
        throw new Error(errData.error || `Server error: ${resp.status}`);
      }

      const data = await resp.json();
      setResult(data);
    } catch (err) {
      setError(`Analysis failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const verdictColor = (v) => {
    if (v === "Plagiarized") return "var(--color-text-danger)";
    if (v === "Suspicious") return "var(--color-text-warning)";
    return "var(--color-text-success)";
  };

  const verdictBg = (v) => {
    if (v === "Plagiarized") return "var(--color-background-danger)";
    if (v === "Suspicious") return "var(--color-background-warning)";
    return "var(--color-background-success)";
  };

  const sentenceHighlight = (s) => {
    if (s.status === "plagiarized") return "rgba(239, 68, 68, 0.2)";
    if (s.status === "suspicious") return "rgba(245, 158, 11, 0.2)";
    return "transparent";
  };

  const corpusColor = {
    academic: "#6366f1",
    web: "#10b981",
    student: "#f59e0b",
    books: "#8b5cf6",
  };

  return (
    <div style={{ maxWidth: 960, margin: "0 auto", padding: "3rem 1.5rem", minHeight: "100vh", position: "relative" }}>
      {/* Ambient glowing orbs */}
      <div style={{ position: "absolute", top: -100, right: -100, width: 300, height: 300, borderRadius: "50%", background: "var(--color-accent)", filter: "blur(150px)", opacity: 0.15, zIndex: -1 }}></div>
      <div style={{ position: "absolute", bottom: -100, left: -100, width: 300, height: 300, borderRadius: "50%", background: "#a855f7", filter: "blur(150px)", opacity: 0.15, zIndex: -1 }}></div>
      
      <h2 className="sr-only">Plagiarism Detection Tool</h2>

      {/* Header */}
      <div className="fade-in" style={{ marginBottom: "2.5rem", textAlign: "center" }}>
        <div className="floating" style={{ display: "inline-flex", alignItems: "center", justifyContent: "center", width: 64, height: 64, borderRadius: 20, background: "var(--color-background-glass)", border: "1px solid var(--color-border-primary)", boxShadow: "var(--shadow-glow)", marginBottom: 20 }}>
          <i className="ti ti-scan" style={{ fontSize: 32, color: "var(--color-accent)", background: "var(--color-accent-gradient)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent" }} aria-hidden="true"></i>
        </div>
        <h1 style={{ fontSize: 36, fontWeight: 700, margin: "0 0 12px", background: "linear-gradient(to right, #fff, #94a3b8)", WebkitBackgroundClip: "text", WebkitTextFillColor: "transparent", letterSpacing: "-0.5px" }}>Plagiarism Detector</h1>
        <p style={{ fontSize: 16, color: "var(--color-text-secondary)", margin: 0, maxWidth: 500, marginInline: "auto", lineHeight: 1.6 }}>
          Semantic similarity analysis using Sentence-BERT — detects exact copying and paraphrasing
        </p>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: "1.5rem", marginBottom: "2rem" }} className="fade-in">
        
        {/* Controls Section */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem" }}>
          
          {/* File Upload */}
          <div className="glass-panel" style={{ borderRadius: "var(--border-radius-xl)", padding: "1.5rem" }}>
            <div 
              style={{ 
                display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", 
                padding: "2.5rem 1rem", border: "2px dashed var(--color-border-primary)", 
                borderRadius: "var(--border-radius-lg)", background: "var(--color-background-glass)", 
                cursor: "pointer", transition: "all 0.3s ease",
                borderColor: file ? "var(--color-accent)" : "var(--color-border-primary)",
                backgroundColor: file ? "rgba(99, 102, 241, 0.05)" : "var(--color-background-glass)"
              }} 
              onClick={() => fileInputRef.current?.click()}
              onMouseOver={(e) => e.currentTarget.style.borderColor = 'var(--color-accent)'}
              onMouseOut={(e) => e.currentTarget.style.borderColor = file ? 'var(--color-accent)' : 'var(--color-border-primary)'}
            >
              <div style={{ width: 48, height: 48, borderRadius: 12, background: file ? "var(--color-accent-gradient)" : "rgba(255,255,255,0.05)", display: "flex", alignItems: "center", justifyContent: "center", marginBottom: 16, transition: "all 0.3s ease" }}>
                <i className="ti ti-file-upload" style={{ fontSize: 24, color: file ? "#fff" : "var(--color-text-tertiary)" }}></i>
              </div>
              
              {file ? (
                <div style={{ textAlign: "center" }}>
                  <p style={{ margin: "0 0 6px", fontWeight: 600, color: "var(--color-text-primary)", fontSize: 16 }}>{file.name}</p>
                  <p style={{ margin: 0, fontSize: 13, color: "var(--color-accent)", fontWeight: 500 }}>{(file.size / 1024).toFixed(1)} KB</p>
                </div>
              ) : (
                <div style={{ textAlign: "center" }}>
                  <p style={{ margin: "0 0 8px", fontWeight: 500, color: "var(--color-text-primary)", fontSize: 15 }}>Click to upload a document</p>
                  <p style={{ margin: 0, fontSize: 12, color: "var(--color-text-secondary)" }}>Supports PDF, DOCX, TXT</p>
                </div>
              )}
              <input ref={fileInputRef} type="file" accept=".txt,.pdf,.docx" style={{ display: "none" }} onChange={handleFileUpload} />
            </div>
          </div>

          {/* Settings */}
          <div className="glass-panel" style={{ borderRadius: "var(--border-radius-xl)", padding: "1.5rem", display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
                <p style={{ fontSize: 14, fontWeight: 500, color: "var(--color-text-secondary)", margin: 0 }}>Similarity threshold</p>
                <div style={{ background: "var(--color-background-glass)", padding: "4px 12px", borderRadius: 20, border: "1px solid var(--color-border-primary)" }}>
                  <span style={{ fontSize: 16, fontWeight: 600, color: "var(--color-accent)" }}>{threshold}%</span>
                </div>
              </div>
              <input type="range" min="50" max="95" step="1" value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} />
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12, color: "var(--color-text-tertiary)", marginTop: 8, fontWeight: 500 }}>
                <span>50% — lenient</span><span>95% — strict</span>
              </div>
            </div>
            
            <div style={{ fontSize: 13, color: "var(--color-text-tertiary)", background: "var(--color-background-glass)", border: "1px solid var(--color-border-primary)", borderRadius: "var(--border-radius-lg)", padding: "12px 16px", lineHeight: 1.6 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                <span style={{ width: 10, height: 10, borderRadius: "50%", background: "var(--color-text-danger)", boxShadow: "0 0 8px rgba(239, 68, 68, 0.6)" }}></span>
                <span style={{ color: "var(--color-text-primary)", fontWeight: 500 }}>Plagiarized</span> 
                <span style={{ marginLeft: "auto" }}>similarity ≥ {threshold}%</span>
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <span style={{ width: 10, height: 10, borderRadius: "50%", background: "var(--color-text-warning)", boxShadow: "0 0 8px rgba(245, 158, 11, 0.6)" }}></span>
                <span style={{ color: "var(--color-text-primary)", fontWeight: 500 }}>Suspicious</span>
                <span style={{ marginLeft: "auto" }}>similarity ≥ {Math.round(threshold * 0.8)}%</span>
              </div>
            </div>
            
            <button
              onClick={analyze}
              disabled={loading || !file}
              className="btn-primary"
              style={{ marginTop: "auto", display: "flex", alignItems: "center", justifyContent: "center", gap: 8 }}
            >
              {loading ? (
                <><i className="ti ti-loader-2" style={{ fontSize: 18, animation: "spin 1s linear infinite" }} aria-hidden="true"></i> Analyzing Document…</>
              ) : (
                <><i className="ti ti-scan" style={{ fontSize: 18 }} aria-hidden="true"></i> Run Analysis</>
              )}
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="fade-in" style={{ background: "var(--color-background-danger)", border: "1px solid var(--color-border-danger)", borderRadius: "var(--border-radius-lg)", padding: "14px 20px", fontSize: 14, color: "var(--color-text-danger)", marginBottom: "1.5rem", display: "flex", alignItems: "center", gap: 10 }}>
          <i className="ti ti-alert-circle" style={{ fontSize: 20 }}></i> {error}
        </div>
      )}

      {/* Results Section */}
      {result && (
        <div className="fade-in" style={{ animationDelay: "0.2s" }}>
          
          {/* Verdict Banner */}
          <div className="glass-panel" style={{
            background: `linear-gradient(to right, ${verdictBg(result.verdict)}, transparent)`,
            border: `1px solid var(--color-border-${result.verdict === "Plagiarized" ? "danger" : result.verdict === "Suspicious" ? "warning" : "success"})`,
            borderRadius: "var(--border-radius-xl)", padding: "2rem",
            display: "flex", alignItems: "center", gap: 24, marginBottom: "1.5rem",
            position: "relative", overflow: "hidden"
          }}>
            <div style={{ position: "absolute", top: -50, right: -50, width: 150, height: 150, borderRadius: "50%", background: verdictColor(result.verdict), filter: "blur(80px)", opacity: 0.1 }}></div>
            
            <div style={{ width: 64, height: 64, borderRadius: 20, background: verdictColor(result.verdict), display: "flex", alignItems: "center", justifyContent: "center", boxShadow: `0 8px 24px ${verdictColor(result.verdict)}40` }}>
              <i className={`ti ${result.verdict === "Clean" ? "ti-shield-check" : result.verdict === "Suspicious" ? "ti-alert-triangle" : "ti-ban"}`}
                style={{ fontSize: 32, color: "#fff" }} aria-hidden="true"></i>
            </div>
            
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 28, fontWeight: 700, color: verdictColor(result.verdict), marginBottom: 4, letterSpacing: "-0.5px" }}>{result.verdict}</div>
              <div style={{ fontSize: 14, color: "var(--color-text-secondary)", display: "flex", gap: 16, alignItems: "center" }}>
                <span>Overall similarity: <strong style={{ color: "var(--color-text-primary)" }}>{result.overallSimilarity}%</strong></span>
                <span style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--color-text-tertiary)" }}></span>
                <span><strong style={{ color: "var(--color-text-danger)" }}>{result.sentences?.filter((s) => s.status === "plagiarized").length || 0}</strong> plagiarized sentences</span>
                <span style={{ width: 4, height: 4, borderRadius: "50%", background: "var(--color-text-tertiary)" }}></span>
                <span><strong style={{ color: "var(--color-text-warning)" }}>{result.sentences?.filter((s) => s.status === "suspicious").length || 0}</strong> suspicious</span>
              </div>
            </div>
            
            <div style={{ textAlign: "right", borderLeft: "1px solid var(--color-border-primary)", paddingLeft: 32 }}>
              <div style={{ fontSize: 48, fontWeight: 700, color: verdictColor(result.verdict), lineHeight: 1, letterSpacing: "-1px" }}>{result.overallSimilarity}%</div>
              <div style={{ fontSize: 13, color: "var(--color-text-tertiary)", fontWeight: 500, marginTop: 4, textTransform: "uppercase", letterSpacing: "1px" }}>similarity score</div>
            </div>
          </div>

          {/* Metric Cards */}
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "1rem", marginBottom: "2rem" }}>
            {[
              { label: "Total sentences", value: result.sentences?.length || 0, icon: "ti-align-justified", color: "var(--color-accent)" },
              { label: "Plagiarized", value: result.sentences?.filter((s) => s.status === "plagiarized").length || 0, icon: "ti-alert-circle", color: "var(--color-text-danger)" },
              { label: "Matched sources", value: result.sources?.length || 0, icon: "ti-database", color: "var(--color-text-info)" },
            ].map((card, idx) => (
              <div key={card.label} className="glass-card" style={{ borderRadius: "var(--border-radius-lg)", padding: "1.25rem", position: "relative", overflow: "hidden" }}>
                <div style={{ position: "absolute", top: -20, right: -20, width: 80, height: 80, borderRadius: "50%", background: card.color, filter: "blur(40px)", opacity: 0.1 }}></div>
                <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
                  <div style={{ width: 32, height: 32, borderRadius: 8, background: "var(--color-background-glass)", display: "flex", alignItems: "center", justifyContent: "center", color: card.color }}>
                    <i className={`ti ${card.icon}`} style={{ fontSize: 18 }}></i>
                  </div>
                  <span style={{ fontSize: 14, color: "var(--color-text-secondary)", fontWeight: 500 }}>{card.label}</span>
                </div>
                <div style={{ fontSize: 32, fontWeight: 700, color: "var(--color-text-primary)", paddingLeft: 44 }}>{card.value}</div>
              </div>
            ))}
          </div>

          {/* Custom Tabs */}
          <div style={{ display: "flex", gap: "1rem", marginBottom: "1.5rem" }}>
            {[
              { id: "overview", label: "Document view", icon: "ti-file-text" },
              { id: "sources", label: "Matched Sources", icon: "ti-database" }
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  display: "flex", alignItems: "center", gap: 8,
                  padding: "10px 20px", fontSize: 15, fontWeight: 500,
                  color: activeTab === tab.id ? "#fff" : "var(--color-text-secondary)",
                  background: activeTab === tab.id ? "rgba(255,255,255,0.1)" : "transparent", 
                  border: "1px solid",
                  borderColor: activeTab === tab.id ? "rgba(255,255,255,0.2)" : "transparent",
                  cursor: "pointer", borderRadius: "100px",
                  transition: "all 0.3s ease",
                  boxShadow: activeTab === tab.id ? "0 4px 12px rgba(0,0,0,0.1)" : "none"
                }}
              >
                <i className={`ti ${tab.icon}`} style={{ fontSize: 18, color: activeTab === tab.id ? "var(--color-accent)" : "inherit" }}></i>
                {tab.label}
              </button>
            ))}
          </div>

          {/* Document view tab */}
          {activeTab === "overview" && (
            <div className="glass-panel fade-in" style={{ borderRadius: "var(--border-radius-xl)", padding: "2rem" }}>
              <div style={{ display: "flex", gap: 24, marginBottom: 24, fontSize: 13, flexWrap: "wrap", padding: "12px 16px", background: "var(--color-background-glass)", borderRadius: "100px", border: "1px solid var(--color-border-primary)", display: "inline-flex" }}>
                {[
                  { color: "var(--color-text-danger)", label: "Plagiarized" },
                  { color: "var(--color-text-warning)", label: "Suspicious" },
                  { color: "var(--color-text-tertiary)", label: "Clean" },
                ].map((l) => (
                  <span key={l.label} style={{ display: "flex", alignItems: "center", gap: 8, color: "var(--color-text-primary)", fontWeight: 500 }}>
                    <span style={{ display: "inline-block", width: 10, height: 10, borderRadius: "50%", background: l.color, boxShadow: `0 0 8px ${l.color}80` }}></span>
                    {l.label}
                  </span>
                ))}
              </div>
              
              <div style={{ 
                fontSize: 16, lineHeight: 2, color: "var(--color-text-primary)", 
                fontFamily: "var(--font-sans)", letterSpacing: "0.2px",
                background: "rgba(0,0,0,0.2)", padding: "2rem", borderRadius: "var(--border-radius-lg)", border: "1px solid var(--color-border-primary)"
              }}>
                {result.sentences?.map((s, i) => (
                  <span
                    key={i}
                    style={{
                      position: "relative",
                      display: "inline",
                      background: s.status !== "clean" ? sentenceHighlight(s) : "transparent",
                      color: s.status === "plagiarized" ? "#fca5a5" : s.status === "suspicious" ? "#fcd34d" : "inherit",
                      borderRadius: 4,
                      padding: s.status !== "clean" ? "2px 4px" : 0,
                      cursor: s.status !== "clean" ? "pointer" : "default",
                      marginRight: 4,
                      transition: "all 0.2s ease",
                      borderBottom: s.status === "plagiarized" ? "2px solid rgba(239, 68, 68, 0.5)" : s.status === "suspicious" ? "2px solid rgba(245, 158, 11, 0.5)" : "none"
                    }}
                    onMouseEnter={() => s.status !== "clean" && setHoveredSentence(i)}
                    onMouseLeave={() => setHoveredSentence(null)}
                  >
                    {s.text}{" "}
                    {hoveredSentence === i && s.status !== "clean" && (
                      <span className="fade-in" style={{
                        position: "absolute", bottom: "100%", left: "50%", transform: "translateX(-50%)", zIndex: 50,
                        background: "rgba(15, 17, 21, 0.95)", border: "1px solid var(--color-border-secondary)",
                        backdropFilter: "blur(12px)",
                        borderRadius: "var(--border-radius-lg)", padding: "12px 16px",
                        fontSize: 13, lineHeight: 1.5,
                        boxShadow: "0 10px 25px rgba(0,0,0,0.5)", whiteSpace: "normal", minWidth: 260, maxWidth: 320,
                        marginBottom: 10, color: "var(--color-text-primary)"
                      }}>
                        <div style={{ fontWeight: 600, marginBottom: 6, fontSize: 15, display: "flex", alignItems: "center", gap: 8, color: s.status === "plagiarized" ? "var(--color-text-danger)" : "var(--color-text-warning)" }}>
                          <i className="ti ti-percentage"></i> {s.similarity}% Similarity
                        </div>
                        {s.source && (
                          <div style={{ color: "var(--color-text-secondary)", fontSize: 12, display: "flex", flexDirection: "column", gap: 4 }}>
                            <span style={{ textTransform: "uppercase", fontSize: 10, letterSpacing: 1, color: "var(--color-text-tertiary)", fontWeight: 600 }}>Matched Source</span>
                            <span style={{ background: "rgba(255,255,255,0.05)", padding: "6px 8px", borderRadius: 6, border: "1px solid rgba(255,255,255,0.1)" }}>{s.source}</span>
                          </div>
                        )}
                        <div style={{ position: "absolute", bottom: -6, left: "50%", transform: "translateX(-50%) rotate(45deg)", width: 12, height: 12, background: "rgba(15, 17, 21, 0.95)", borderBottom: "1px solid var(--color-border-secondary)", borderRight: "1px solid var(--color-border-secondary)" }}></div>
                      </span>
                    )}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Sources tab */}
          {activeTab === "sources" && (
            <div className="fade-in" style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
              {(!result.sources || result.sources.length === 0) && (
                <div className="glass-panel" style={{ textAlign: "center", padding: "4rem 2rem", borderRadius: "var(--border-radius-xl)" }}>
                  <div style={{ width: 80, height: 80, borderRadius: "50%", background: "rgba(16, 185, 129, 0.1)", display: "flex", alignItems: "center", justifyContent: "center", margin: "0 auto 16px" }}>
                    <i className="ti ti-shield-check" style={{ fontSize: 40, color: "var(--color-text-success)" }} aria-hidden="true"></i>
                  </div>
                  <h3 style={{ fontSize: 20, margin: "0 0 8px", color: "var(--color-text-primary)" }}>No Matched Sources</h3>
                  <p style={{ color: "var(--color-text-secondary)", margin: 0 }}>This document appears to be 100% original.</p>
                </div>
              )}
              {result.sources?.sort((a, b) => b.similarity - a.similarity).map((src, i) => (
                <div key={i} className="glass-card" style={{ borderRadius: "var(--border-radius-xl)", padding: "1.5rem", position: "relative", overflow: "hidden" }}>
                  <div style={{ position: "absolute", top: 0, left: 0, width: 4, height: "100%", background: src.similarity >= threshold ? "var(--color-text-danger)" : "var(--color-text-warning)" }}></div>
                  
                  <div style={{ display: "flex", alignItems: "flex-start", justifyContent: "space-between", gap: 16, marginBottom: 16 }}>
                    <div style={{ flex: 1 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
                        <div style={{ padding: "4px 10px", borderRadius: 100, background: "rgba(255,255,255,0.05)", border: "1px solid var(--color-border-primary)", fontSize: 11, fontWeight: 600, color: "var(--color-text-tertiary)", textTransform: "uppercase", letterSpacing: 1, display: "inline-flex", alignItems: "center", gap: 6 }}>
                          <i className="ti ti-database"></i> Source {i + 1}
                        </div>
                      </div>
                      <h4 style={{ fontSize: 16, fontWeight: 600, color: "var(--color-text-primary)", margin: 0 }}>{src.title}</h4>
                    </div>
                    
                    <div style={{ textAlign: "right", flexShrink: 0, background: "rgba(0,0,0,0.2)", padding: "10px 16px", borderRadius: "var(--border-radius-lg)", border: "1px solid var(--color-border-primary)" }}>
                      <div style={{
                        fontSize: 24, fontWeight: 700,
                        color: src.similarity >= threshold ? "var(--color-text-danger)" : "var(--color-text-warning)"
                      }}>{src.similarity}%</div>
                      <div style={{ fontSize: 11, color: "var(--color-text-secondary)", fontWeight: 500, textTransform: "uppercase", letterSpacing: 0.5, marginTop: 4 }}>{src.matchedSentences} sentence{src.matchedSentences !== 1 ? "s" : ""} match</div>
                    </div>
                  </div>
                  
                  {src.excerpt && (
                    <div style={{ background: "rgba(0,0,0,0.3)", borderRadius: "var(--border-radius-md)", padding: "12px 16px", fontSize: 13, color: "var(--color-text-secondary)", lineHeight: 1.7, border: "1px solid var(--color-border-secondary)" }}>
                      <div style={{ fontSize: 11, color: "var(--color-text-tertiary)", fontWeight: 600, textTransform: "uppercase", letterSpacing: 1, marginBottom: 6 }}>Matched Excerpt</div>
                      <span style={{ fontStyle: "italic" }}>"{src.excerpt}"</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        .sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); border: 0; }
      `}</style>
    </div>
  );
}
