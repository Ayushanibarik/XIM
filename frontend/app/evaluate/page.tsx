"use client";

import { useState } from "react";
import { evaluateTitle, evaluateFile } from "../lib/api";
import type { EvaluationResponse } from "../lib/types";
import RadarChart from "../components/RadarChart";

export default function EvaluatePage() {
    const [title, setTitle] = useState("");
    const [applicant, setApplicant] = useState("");
    const [periodicity, setPeriodicity] = useState("");
    const [state, setState] = useState("");
    const [file, setFile] = useState<File | null>(null);
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState<EvaluationResponse | null>(null);
    const [error, setError] = useState("");

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!title.trim() && !file) return;
        setLoading(true);
        setError("");
        setResult(null);

        try {
            let data;
            if (file) {
                data = await evaluateFile(file);
            } else {
                data = await evaluateTitle({
                    title: title.trim(),
                    applicant_name: applicant || undefined,
                    periodicity: periodicity || undefined,
                    state: state || undefined,
                });
            }
            setResult(data);
        } catch (err: any) {
            setError(err.message || "Evaluation failed");
        } finally {
            setLoading(false);
        }
    };

    const getRiskClass = (band: string) => {
        const map: Record<string, string> = { safe: "safe", moderate: "moderate", high: "high", critical: "critical" };
        return map[band] || "safe";
    };

    const getSimBarColor = (score: number) => {
        if (score >= 0.8) return "var(--risk-critical)";
        if (score >= 0.6) return "var(--risk-high)";
        if (score >= 0.4) return "var(--risk-moderate)";
        return "var(--risk-safe)";
    };

    const handleResubmit = () => {
        setResult(null);
        setError("");
        setFile(null);
        window.scrollTo({ top: 0, behavior: "smooth" });
    };

    return (
        <div>
            <div className="page-header">
                <h2>📝 Evaluate Title</h2>
                <p>Submit a publication title for regulatory conflict analysis</p>
            </div>

            {/* Evaluation Form */}
            <div className="card animate-in" style={{ maxWidth: 720, marginBottom: 24 }}>
                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label>Publication Title {file ? "" : "*"}</label>
                        <input
                            id="eval-title"
                            className="form-input"
                            type="text"
                            value={title}
                            onChange={(e) => setTitle(e.target.value)}
                            placeholder="e.g. The Daily Tribune of India"
                            required={!file}
                            disabled={!!file}
                            style={{ fontSize: 16, padding: "12px 16px" }}
                        />
                    </div>
                    <div className="grid-3">
                        <div className="form-group">
                            <label>Applicant Name</label>
                            <input className="form-input" type="text" value={applicant} onChange={(e) => setApplicant(e.target.value)} placeholder="Optional" />
                        </div>
                        <div className="form-group">
                            <label>Periodicity</label>
                            <select className="form-input" value={periodicity} onChange={(e) => setPeriodicity(e.target.value)}>
                                <option value="">Select...</option>
                                <option value="Daily">Daily</option>
                                <option value="Weekly">Weekly</option>
                                <option value="Fortnightly">Fortnightly</option>
                                <option value="Monthly">Monthly</option>
                                <option value="Quarterly">Quarterly</option>
                                <option value="Annual">Annual</option>
                            </select>
                        </div>
                        <div className="form-group">
                            <label>State</label>
                            <input className="form-input" type="text" value={state} onChange={(e) => setState(e.target.value)} placeholder="Optional" />
                        </div>
                    </div>
                    <div className="form-group" style={{ marginTop: 16, marginBottom: 16 }}>
                        <label>Or Upload PRGI File (CSV/PDF)</label>
                        <input
                            type="file"
                            accept=".csv,.pdf"
                            onChange={(e) => {
                                const f = e.target.files?.[0] || null;
                                setFile(f);
                                if (f) setTitle(""); // Clear title if file is selected
                            }}
                            className="form-input"
                            style={{ padding: "8px" }}
                        />
                        {file && <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>Selected: {file.name}</div>}
                    </div>
                    <button id="eval-submit" className="btn btn-primary" type="submit" disabled={loading || (!title.trim() && !file)}>
                        {loading ? <><span className="loading-spinner" /> Evaluating...</> : "🔍 Evaluate Title"}
                    </button>
                </form>
            </div>

            {error && <div className="login-error" style={{ maxWidth: 720 }}>{error}</div>}

            {/* Results */}
            {result && (
                <div className="animate-in">

                    {/* ── VERDICT BANNER (Req 4a / 6a / 6b) ─────────────────── */}
                    <div style={{
                        maxWidth: 900,
                        marginBottom: 24,
                        borderRadius: 16,
                        padding: "20px 28px",
                        display: "flex",
                        alignItems: "center",
                        gap: 20,
                        background: (result as any).verdict === "ACCEPTED"
                            ? "linear-gradient(135deg, rgba(16,185,129,0.18), rgba(16,185,129,0.06))"
                            : "linear-gradient(135deg, rgba(239,68,68,0.18), rgba(239,68,68,0.06))",
                        border: `2px solid ${(result as any).verdict === "ACCEPTED" ? "var(--risk-safe)" : "var(--risk-critical)"
                            }`,
                    }}>
                        <span style={{ fontSize: 44 }}>
                            {(result as any).verdict === "ACCEPTED" ? "✅" : "❌"}
                        </span>
                        <div style={{ flex: 1 }}>
                            <div style={{
                                fontSize: 26,
                                fontWeight: 800,
                                letterSpacing: 2,
                                color: (result as any).verdict === "ACCEPTED" ? "var(--risk-safe)" : "var(--risk-critical)",
                                marginBottom: 4,
                            }}>
                                {(result as any).verdict ?? result.decision}
                            </div>
                            <div style={{ fontSize: 14, color: "var(--text-secondary)" }}>
                                &ldquo;{result.submitted_title}&rdquo; — {result.decision_text}
                            </div>
                        </div>
                        <div style={{ textAlign: "right", minWidth: 140 }}>
                            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 4 }}>VERIFICATION PROBABILITY</div>
                            <div style={{
                                fontSize: 32,
                                fontWeight: 800,
                                color: (result as any).verdict === "ACCEPTED" ? "var(--risk-safe)" : "var(--risk-critical)",
                            }}>
                                {(((result as any).verification_probability ?? (1 - result.probability)) * 100).toFixed(1)}%
                            </div>
                            <div style={{ fontSize: 11, color: "var(--text-muted)" }}>chance of being registered</div>
                        </div>
                    </div>

                    {/* Decision Summary Metrics */}
                    <div className="metrics-row" style={{ maxWidth: 900 }}>
                        <div className="metric-card animate-in animate-delay-1">
                            <div className="label">Risk Level</div>
                            <div><span className={`risk-badge ${getRiskClass(result.risk_band)}`}>{result.decision}</span></div>
                            <div className="sub-value" style={{ marginTop: 8 }}>Policy: {result.policy_version}</div>
                        </div>
                        <div className="metric-card animate-in animate-delay-2">
                            <div className="label">Conflict Probability</div>
                            <div className="value">{(result.probability * 100).toFixed(1)}%</div>
                            <div className="sub-value">±{((result.uncertainty_upper - result.uncertainty_lower) / 2 * 100).toFixed(1)}% uncertainty</div>
                        </div>
                        <div className="metric-card animate-in animate-delay-3">
                            <div className="label">Confidence</div>
                            <div className="value" style={{ fontSize: 22 }}>{result.confidence_band}</div>
                        </div>
                        <div className="metric-card animate-in animate-delay-4">
                            <div className="label">Processing</div>
                            <div className="value">{result.processing_time_ms}<span style={{ fontSize: 14, fontWeight: 400 }}>ms</span></div>
                            <div className="sub-value">Language: {result.detected_language}</div>
                        </div>
                    </div>

                    <div className="grid-2" style={{ maxWidth: 900 }}>
                        {/* Explanation Trace */}
                        <div className="card animate-in animate-delay-2">
                            <div className="card-header"><h3>🔍 Explanation Trace</h3></div>
                            <div className="trace-timeline">
                                {result.explanation_trace.map((step, i) => (
                                    <div className="trace-step" key={i}>
                                        <div className="trace-dot">{i + 1}</div>
                                        <div className="trace-content">
                                            <div className="step-name">{step.step}</div>
                                            <div className="step-detail">{step.detail}</div>
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>

                        {/* Top Conflicts */}
                        <div className="card animate-in animate-delay-3">
                            <div className="card-header"><h3>⚠️ Top Conflicts</h3></div>
                            {result.top_conflicts.length === 0 ? (
                                <div className="empty-state"><div className="icon">✅</div><div className="message">No conflicts found</div></div>
                            ) : (
                                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                                    {result.top_conflicts.slice(0, 8).map((conflict, i) => (
                                        <div key={i} style={{ padding: "16px", borderRadius: 12, border: "1px solid var(--border-default)", display: "flex", gap: 20, alignItems: "center" }}>
                                            <div style={{ flex: 1 }}>
                                                <div style={{ fontSize: 15, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>{conflict.title}</div>
                                                <div className="sim-bar-container" style={{ marginBottom: 16 }}>
                                                    <span style={{ fontSize: 11, color: "var(--text-muted)", width: 60 }}>Risk</span>
                                                    <div className="sim-bar-track">
                                                        <div className="sim-bar-fill" style={{ width: `${conflict.combined_score * 100}%`, background: getSimBarColor(conflict.combined_score) }} />
                                                    </div>
                                                    <span className="sim-bar-value" style={{ width: 50 }}>{(conflict.combined_score * 100).toFixed(1)}%</span>
                                                </div>
                                                <div style={{ display: "flex", gap: 8, marginTop: 4, flexWrap: "wrap" }}>
                                                    {[
                                                        { label: "String", value: conflict.string_similarity },
                                                        { label: "Phonetic", value: conflict.phonetic_similarity },
                                                        { label: "Semantic", value: conflict.semantic_similarity },
                                                        { label: "Structural", value: conflict.structural_similarity },
                                                    ].map((s) => (
                                                        <span key={s.label} style={{ fontSize: 11, color: "var(--text-muted)", background: "var(--bg-tertiary)", padding: "4px 8px", borderRadius: 4 }}>
                                                            {s.label}: {(s.value * 100).toFixed(0)}%
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>

                                            <div style={{ flexShrink: 0, width: 140, height: 140, display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg-tertiary)", borderRadius: "50%", border: "1px solid var(--border-hover)", boxShadow: "0 4px 12px rgba(0,0,0,0.2)" }}>
                                                <RadarChart
                                                    size={120}
                                                    color={getSimBarColor(conflict.combined_score)}
                                                    fillColor={`${getSimBarColor(conflict.combined_score)}40`}
                                                    data={{
                                                        string: conflict.string_similarity,
                                                        phonetic: conflict.phonetic_similarity,
                                                        semantic: conflict.semantic_similarity,
                                                        structural: conflict.structural_similarity,
                                                        crossLang: conflict.cross_language_similarity || 0
                                                    }}
                                                />
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>
                    </div>

                    {/* Rules */}
                    {result.rule_summary.triggered_count > 0 && (
                        <div className="card animate-in animate-delay-4" style={{ maxWidth: 900, marginTop: 16 }}>
                            <div className="card-header"><h3>🚨 Rule Triggers</h3></div>
                            {result.rule_summary.triggered.map((rule, i) => (
                                <div key={i} style={{ padding: "8px 0", borderBottom: "1px solid var(--border-default)", display: "flex", gap: 12, alignItems: "center" }}>
                                    <span className={`risk-badge ${rule.severity === "critical" ? "critical" : rule.severity === "high" ? "high" : "moderate"}`}>{rule.severity}</span>
                                    <span style={{ fontSize: 13, color: "var(--text-primary)" }}>{rule.rule}</span>
                                    <span style={{ fontSize: 12, color: "var(--text-secondary)", flex: 1 }}>{rule.message}</span>
                                </div>
                            ))}
                        </div>
                    )}

                    {/* Disclaimer */}
                    <div className="disclaimer-bar" style={{ maxWidth: 900 }}>{result.disclaimer}</div>

                    {/* ── Modify & Resubmit (Req 6c) ───────────── */}
                    <div style={{ maxWidth: 900, marginTop: 20, display: "flex", gap: 12 }}>
                        <button
                            className="btn btn-primary"
                            onClick={handleResubmit}
                            style={{ background: "var(--bg-tertiary)", color: "var(--text-primary)", border: "1px solid var(--border-default)" }}
                        >
                            ✏️ Modify &amp; Resubmit
                        </button>
                        <button
                            className="btn btn-primary"
                            onClick={() => setResult(null)}
                        >
                            🔍 New Evaluation
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
}
