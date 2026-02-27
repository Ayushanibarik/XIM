"use client";

import { useEffect, useState } from "react";
import { getDrift, getHealth } from "../lib/api";
import type { DriftMetrics } from "../lib/types";

export default function MonitoringPage() {
    const [drift, setDrift] = useState<DriftMetrics | null>(null);
    const [health, setHealth] = useState<any>(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        Promise.all([getDrift(30), getHealth()]).then(([d, h]) => {
            setDrift(d);
            setHealth(h);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    if (loading) return <div className="loading-overlay"><div className="loading-spinner" /><span>Loading monitoring data...</span></div>;

    return (
        <div>
            <div className="page-header">
                <h2>📈 System Monitoring</h2>
                <p>Drift detection, performance tracking, and system health</p>
            </div>

            {/* System Health */}
            <div className="metrics-row">
                <div className="metric-card">
                    <div className="label">System Status</div>
                    <div><span className={`risk-badge ${health?.status === "healthy" ? "safe" : "high"}`}>{health?.status || "unknown"}</span></div>
                </div>
                <div className="metric-card">
                    <div className="label">Titles Indexed</div>
                    <div className="value">{health?.titles_loaded || 0}</div>
                </div>
                <div className="metric-card">
                    <div className="label">Drift Detected</div>
                    <div><span className={`risk-badge ${drift?.drift_detected ? "high" : "safe"}`}>{drift?.drift_detected ? "Yes — Action Needed" : "No Drift"}</span></div>
                </div>
            </div>

            {/* Drift Indicators */}
            {drift?.indicators && (
                <div className="card" style={{ marginBottom: 24 }}>
                    <div className="card-header"><h3>🔬 Drift Indicators (Last {drift.period_days} days)</h3></div>
                    <div className="grid-3">
                        <div style={{ padding: 16, background: "var(--bg-tertiary)", borderRadius: "var(--radius-md)" }}>
                            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Approval Rate</div>
                            <div style={{ fontSize: 20, fontWeight: 700 }}>{(drift.indicators.approval_rate.recent * 100).toFixed(1)}%</div>
                            <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                                Previous: {(drift.indicators.approval_rate.previous * 100).toFixed(1)}% | Shift: {(drift.indicators.approval_rate.shift * 100).toFixed(1)}%
                            </div>
                            {drift.indicators.approval_rate.alert && <span className="risk-badge high" style={{ marginTop: 8, display: "inline-flex" }}>Alert</span>}
                        </div>
                        <div style={{ padding: 16, background: "var(--bg-tertiary)", borderRadius: "var(--radius-md)" }}>
                            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Similarity Distribution</div>
                            <div style={{ fontSize: 20, fontWeight: 700 }}>{(drift.indicators.similarity_distribution.recent_mean * 100).toFixed(1)}%</div>
                            <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>
                                Previous: {(drift.indicators.similarity_distribution.previous_mean * 100).toFixed(1)}% | Shift: {(drift.indicators.similarity_distribution.shift * 100).toFixed(1)}%
                            </div>
                            {drift.indicators.similarity_distribution.alert && <span className="risk-badge high" style={{ marginTop: 8, display: "inline-flex" }}>Alert</span>}
                        </div>
                        <div style={{ padding: 16, background: "var(--bg-tertiary)", borderRadius: "var(--radius-md)" }}>
                            <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 8 }}>Override Rate</div>
                            <div style={{ fontSize: 20, fontWeight: 700 }}>{(drift.indicators.override_rate.rate * 100).toFixed(1)}%</div>
                            <div style={{ fontSize: 12, color: "var(--text-secondary)", marginTop: 4 }}>{drift.indicators.override_rate.count} overrides</div>
                            {drift.indicators.override_rate.alert && <span className="risk-badge high" style={{ marginTop: 8, display: "inline-flex" }}>Alert</span>}
                        </div>
                    </div>
                    <div style={{ marginTop: 16, fontSize: 14, fontWeight: 600, color: drift.drift_detected ? "var(--risk-high)" : "var(--risk-safe)" }}>
                        Recommendation: {drift.recommendation}
                    </div>
                </div>
            )}

            {/* Summary */}
            <div className="card">
                <div className="card-header"><h3>📊 Period Summary</h3></div>
                <div className="grid-2">
                    <div>
                        <div style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 4 }}>Recent Evaluations</div>
                        <div style={{ fontSize: 24, fontWeight: 700 }}>{drift?.recent_count || 0}</div>
                    </div>
                    <div>
                        <div style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 4 }}>Average Probability</div>
                        <div style={{ fontSize: 24, fontWeight: 700 }}>{((drift?.indicators?.average_probability || 0) * 100).toFixed(1)}%</div>
                    </div>
                </div>
            </div>
        </div>
    );
}
