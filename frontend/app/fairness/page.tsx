"use client";

import { useEffect, useState } from "react";
import { getFairness } from "../lib/api";
import type { FairnessMetrics } from "../lib/types";

export default function FairnessPage() {
    const [metrics, setMetrics] = useState<FairnessMetrics | null>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        getFairness().then((data) => { setMetrics(data); setLoading(false); }).catch(() => setLoading(false));
    }, []);

    if (loading) return <div className="loading-overlay"><div className="loading-spinner" /><span>Loading fairness metrics...</span></div>;

    return (
        <div>
            <div className="page-header">
                <h2>⚖️ Fairness Monitor</h2>
                <p>Bias detection and approval rate parity across languages</p>
            </div>

            {/* Overall Status */}
            <div className="metrics-row">
                <div className="metric-card">
                    <div className="label">Overall Fairness</div>
                    <div><span className={`risk-badge ${metrics?.overall_fair ? "safe" : "high"}`}>{metrics?.overall_fair ? "Fair" : "Alert"}</span></div>
                </div>
                <div className="metric-card">
                    <div className="label">Approval Rate Gap</div>
                    <div className="value">{((metrics?.approval_rate_gap || 0) * 100).toFixed(1)}%</div>
                    <div className="sub-value">Threshold: 10%</div>
                </div>
                <div className="metric-card">
                    <div className="label">Languages Tracked</div>
                    <div className="value">{Object.keys(metrics?.by_language || {}).length}</div>
                </div>
            </div>

            {/* Alerts */}
            {(metrics?.alerts || []).length > 0 && (
                <div className="card" style={{ marginBottom: 24 }}>
                    <div className="card-header"><h3>🚨 Active Alerts</h3></div>
                    {metrics!.alerts.map((alert, i) => (
                        <div key={i} style={{ padding: "10px 0", borderBottom: "1px solid var(--border-default)", display: "flex", gap: 12, alignItems: "center" }}>
                            <span className={`risk-badge ${alert.severity === "high" ? "high" : "moderate"}`}>{alert.severity}</span>
                            <span style={{ fontSize: 13 }}>{alert.message}</span>
                        </div>
                    ))}
                </div>
            )}

            {/* Per Language */}
            <div className="card">
                <div className="card-header"><h3>📊 Metrics by Language</h3></div>
                {Object.keys(metrics?.by_language || {}).length === 0 ? (
                    <div className="empty-state"><div className="icon">📭</div><div className="message">No evaluation data yet. Submit evaluations to see fairness metrics.</div></div>
                ) : (
                    <div className="table-container">
                        <table>
                            <thead><tr><th>Language</th><th>Evaluations</th><th>Approval Rate</th><th>Avg Probability</th><th>False Rejection Rate</th></tr></thead>
                            <tbody>
                                {Object.entries(metrics!.by_language).map(([lang, stats]) => (
                                    <tr key={lang}>
                                        <td style={{ fontWeight: 600, textTransform: "capitalize" }}>
                                            {lang === "other" ? "Hindi" : lang}
                                        </td>
                                        <td>{stats.total_evaluations}</td>
                                        <td>
                                            <div className="sim-bar-container">
                                                <div className="sim-bar-track" style={{ maxWidth: 100 }}>
                                                    <div className="sim-bar-fill" style={{ width: `${stats.approval_rate * 100}%`, background: "var(--risk-safe)" }} />
                                                </div>
                                                <span className="sim-bar-value">{(stats.approval_rate * 100).toFixed(1)}%</span>
                                            </div>
                                        </td>
                                        <td style={{ fontFamily: "var(--font-mono)" }}>{(stats.avg_probability * 100).toFixed(1)}%</td>
                                        <td style={{ fontFamily: "var(--font-mono)" }}>{(stats.false_rejection_rate * 100).toFixed(1)}%</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>

            <div className="disclaimer-bar">
                Fairness metrics are computed across linguistic dimensions (language, script type, transliteration presence). These are not demographic traits.
            </div>
        </div>
    );
}
