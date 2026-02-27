"use client";

import { useEffect, useState } from "react";
import { getAuditLogs, getAuditReconstruction } from "../lib/api";

export default function AuditPage() {
    const [logs, setLogs] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [reconstruction, setReconstruction] = useState<any>(null);
    const [evalId, setEvalId] = useState("");

    useEffect(() => {
        getAuditLogs(undefined, 100).then((data) => {
            setLogs(data || []);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    const handleReconstruct = async () => {
        if (!evalId) return;
        try {
            const data = await getAuditReconstruction(parseInt(evalId));
            setReconstruction(data);
        } catch (err: any) {
            alert(err.message);
        }
    };

    return (
        <div>
            <div className="page-header">
                <h2>📋 Audit Trail</h2>
                <p>Full decision reconstruction and event logging</p>
            </div>

            {/* Decision Reconstruction */}
            <div className="card" style={{ marginBottom: 24 }}>
                <div className="card-header"><h3>🔍 Decision Reconstruction</h3></div>
                <div style={{ display: "flex", gap: 8, alignItems: "end" }}>
                    <div className="form-group" style={{ flex: 1, marginBottom: 0 }}>
                        <label>Evaluation ID</label>
                        <input className="form-input" type="number" value={evalId} onChange={(e) => setEvalId(e.target.value)} placeholder="Enter evaluation ID" />
                    </div>
                    <button className="btn btn-primary" onClick={handleReconstruct}>Reconstruct</button>
                </div>

                {reconstruction && (
                    <div style={{ marginTop: 16 }}>
                        <div className="trace-timeline">
                            <div className="trace-step">
                                <div className="trace-dot">1</div>
                                <div className="trace-content">
                                    <div className="step-name">Input</div>
                                    <div className="step-detail">Title: &quot;{reconstruction.application.submitted_title}&quot; → Normalized: &quot;{reconstruction.application.normalized_title}&quot;</div>
                                </div>
                            </div>
                            <div className="trace-step">
                                <div className="trace-dot">2</div>
                                <div className="trace-content">
                                    <div className="step-name">Similarity Scores</div>
                                    <div className="step-detail">{reconstruction.similarity_details.length} candidates scored. Max: {Math.max(...reconstruction.similarity_details.map((d: any) => d.combined_score), 0).toFixed(3)}</div>
                                </div>
                            </div>
                            <div className="trace-step">
                                <div className="trace-dot">3</div>
                                <div className="trace-content">
                                    <div className="step-name">Rule Triggers</div>
                                    <div className="step-detail">{JSON.stringify(reconstruction.evaluation.rule_triggers?.length || 0)} rules triggered</div>
                                </div>
                            </div>
                            <div className="trace-step">
                                <div className="trace-dot">4</div>
                                <div className="trace-content">
                                    <div className="step-name">Feature Vector</div>
                                    <div className="step-detail" style={{ fontFamily: "var(--font-mono)", fontSize: 11 }}>
                                        {Object.entries(reconstruction.evaluation.feature_vector || {}).map(([k, v]) => `${k}: ${Number(v).toFixed(4)}`).join(" | ")}
                                    </div>
                                </div>
                            </div>
                            <div className="trace-step">
                                <div className="trace-dot">5</div>
                                <div className="trace-content">
                                    <div className="step-name">Decision</div>
                                    <div className="step-detail">
                                        {reconstruction.evaluation.decision} (P={reconstruction.evaluation.probability}) | Model: {reconstruction.evaluation.model_version} | Policy: {reconstruction.evaluation.policy_version}
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                )}
            </div>

            {/* Audit Logs */}
            <div className="card">
                <div className="card-header"><h3>📜 Event Logs</h3></div>
                {loading ? (
                    <div className="loading-overlay"><div className="loading-spinner" /></div>
                ) : (
                    <div className="table-container">
                        <table>
                            <thead><tr><th>ID</th><th>Event</th><th>Action</th><th>Entity</th><th>User</th><th>Time</th></tr></thead>
                            <tbody>
                                {logs.map((log) => (
                                    <tr key={log.id}>
                                        <td style={{ fontFamily: "var(--font-mono)", fontSize: 12 }}>#{log.id}</td>
                                        <td><span className="risk-badge safe" style={{ fontSize: 10 }}>{log.event_type}</span></td>
                                        <td style={{ maxWidth: 300, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{log.action}</td>
                                        <td>{log.entity_type} #{log.entity_id}</td>
                                        <td>{log.user_id}</td>
                                        <td style={{ fontSize: 12, color: "var(--text-muted)" }}>{new Date(log.created_at).toLocaleString()}</td>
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
