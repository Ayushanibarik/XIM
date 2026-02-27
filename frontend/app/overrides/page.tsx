"use client";

import { useEffect, useState } from "react";
import { getOverrides, getOverrideMetrics, getReasonCodes } from "../lib/api";
import type { OverrideData } from "../lib/types";

export default function OverridesPage() {
    const [overrides, setOverrides] = useState<OverrideData[]>([]);
    const [metrics, setMetrics] = useState<any>(null);
    const [reasonCodes, setReasonCodes] = useState<string[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        Promise.all([getOverrides(100), getOverrideMetrics(), getReasonCodes()]).then(([o, m, r]) => {
            setOverrides(o || []);
            setMetrics(m);
            setReasonCodes(r?.reason_codes || []);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    if (loading) return <div className="loading-overlay"><div className="loading-spinner" /><span>Loading overrides...</span></div>;

    return (
        <div>
            <div className="page-header">
                <h2>🔄 Override Management</h2>
                <p>Human override feedback loop and analytics</p>
            </div>

            {/* Override Metrics */}
            <div className="metrics-row">
                <div className="metric-card">
                    <div className="label">Total Overrides</div>
                    <div className="value">{metrics?.total_overrides || 0}</div>
                </div>
                <div className="metric-card">
                    <div className="label">Override Rate</div>
                    <div className="value">{((metrics?.override_rate || 0) * 100).toFixed(1)}%</div>
                </div>
                <div className="metric-card">
                    <div className="label">Escalated</div>
                    <div className="value">{metrics?.by_direction?.escalated || 0}</div>
                    <div className="sub-value">Reviewer raised risk</div>
                </div>
                <div className="metric-card">
                    <div className="label">De-escalated</div>
                    <div className="value">{metrics?.by_direction?.de_escalated || 0}</div>
                    <div className="sub-value">Reviewer lowered risk</div>
                </div>
            </div>

            {/* Uncertainty Zone */}
            {metrics?.uncertainty_zone_overrides > 0 && (
                <div className="card" style={{ marginBottom: 24 }}>
                    <div className="card-header"><h3>⚠️ Uncertainty Zone Analysis</h3></div>
                    <p style={{ fontSize: 13, color: "var(--text-secondary)" }}>
                        {metrics.uncertainty_zone_overrides} overrides occurred in the uncertainty zone (P=0.45-0.60).
                        This represents {(metrics.uncertainty_zone_rate * 100).toFixed(0)}% of all overrides.
                    </p>
                    <p style={{ fontSize: 13, color: "var(--text-accent)", marginTop: 8 }}>
                        Consider adding a &quot;human review required&quot; band for this probability range.
                    </p>
                </div>
            )}

            {/* Override Reasons */}
            {metrics?.by_reason && Object.keys(metrics.by_reason).length > 0 && (
                <div className="card" style={{ marginBottom: 24 }}>
                    <div className="card-header"><h3>📊 Override Reasons</h3></div>
                    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                        {Object.entries(metrics.by_reason).map(([reason, count]) => (
                            <div key={reason} className="sim-bar-container">
                                <span style={{ fontSize: 12, color: "var(--text-secondary)", width: 220, textTransform: "capitalize" }}>{reason.replace(/_/g, " ")}</span>
                                <div className="sim-bar-track">
                                    <div className="sim-bar-fill" style={{
                                        width: `${(Number(count) / Math.max(metrics.total_overrides, 1)) * 100}%`,
                                        background: "var(--accent-primary)"
                                    }} />
                                </div>
                                <span className="sim-bar-value">{String(count)}</span>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Override History */}
            <div className="card">
                <div className="card-header"><h3>📋 Override History</h3></div>
                {overrides.length === 0 ? (
                    <div className="empty-state"><div className="icon">✅</div><div className="message">No overrides recorded yet.</div></div>
                ) : (
                    <div className="table-container">
                        <table>
                            <thead><tr><th>App ID</th><th>Model Decision</th><th>Model Prob</th><th>Reviewer Decision</th><th>Reason</th><th>Date</th></tr></thead>
                            <tbody>
                                {overrides.map((o) => (
                                    <tr key={o.id}>
                                        <td>#{o.application_id}</td>
                                        <td>{o.model_decision}</td>
                                        <td style={{ fontFamily: "var(--font-mono)" }}>{(o.model_probability * 100).toFixed(1)}%</td>
                                        <td>{o.reviewer_decision}</td>
                                        <td style={{ textTransform: "capitalize" }}>{o.reason_code.replace(/_/g, " ")}</td>
                                        <td style={{ fontSize: 12, color: "var(--text-muted)" }}>{new Date(o.created_at).toLocaleDateString()}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                )}
            </div>
        </div>
    );
}
