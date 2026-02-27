"use client";

import { useEffect, useState } from "react";
import { getHistory } from "../lib/api";
import type { HistoryItem } from "../lib/types";

export default function HistoryPage() {
    const [items, setItems] = useState<HistoryItem[]>([]);
    const [loading, setLoading] = useState(true);
    const [total, setTotal] = useState(0);

    useEffect(() => {
        getHistory(50, 0).then((data) => {
            setItems(data.items || []);
            setTotal(data.total || 0);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    const getRiskClass = (band: string) => {
        const map: Record<string, string> = { safe: "safe", moderate: "moderate", high: "high", critical: "critical" };
        return map[band] || "safe";
    };

    return (
        <div>
            <div className="page-header">
                <h2>📊 Evaluation History</h2>
                <p>{total} total evaluations</p>
            </div>

            {loading ? (
                <div className="loading-overlay"><div className="loading-spinner" /><span>Loading history...</span></div>
            ) : items.length === 0 ? (
                <div className="empty-state"><div className="icon">📭</div><div className="message">No evaluations yet. Submit a title to get started.</div></div>
            ) : (
                <div className="card animate-in" style={{ padding: 0, overflowX: "auto" }}>
                    <table style={{ width: "100%", borderCollapse: "collapse", tableLayout: "fixed" }}>
                        <thead>
                            <tr style={{ borderBottom: "1px solid var(--border-default)", background: "var(--bg-secondary)" }}>
                                <th style={{ width: "6%", padding: "12px 10px", textAlign: "left", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>ID</th>
                                <th style={{ width: "20%", padding: "12px 10px", textAlign: "left", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Title</th>
                                <th style={{ width: "8%", padding: "12px 10px", textAlign: "left", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Lang</th>
                                <th style={{ width: "13%", padding: "12px 10px", textAlign: "left", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Decision</th>
                                <th style={{ width: "10%", padding: "12px 10px", textAlign: "right", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Prob</th>
                                <th style={{ width: "10%", padding: "12px 10px", textAlign: "right", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Max Sim</th>
                                <th style={{ width: "10%", padding: "12px 10px", textAlign: "right", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Time</th>
                                <th style={{ width: "13%", padding: "12px 10px", textAlign: "center", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Status</th>
                                <th style={{ width: "10%", padding: "12px 10px", textAlign: "right", fontSize: 11, fontWeight: 600, color: "var(--text-secondary)", textTransform: "uppercase" }}>Date</th>
                            </tr>
                        </thead>
                        <tbody>
                            {items.map((item) => (
                                <tr key={item.application_id} style={{ borderBottom: "1px solid var(--border-default)" }}>
                                    <td style={{ padding: "12px 10px", fontFamily: "var(--font-mono)", fontSize: 12, color: "var(--text-muted)" }}>#{item.application_id}</td>
                                    <td style={{ padding: "12px 10px", fontWeight: 500, color: "var(--text-primary)", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={item.submitted_title}>{item.submitted_title}</td>
                                    <td style={{ padding: "12px 10px", fontSize: 12, color: "var(--text-secondary)" }}>{item.language === "english" ? "Eng" : item.language === "hindi" ? "Hin" : item.language === "unknown" ? "Unk" : item.language}</td>
                                    <td style={{ padding: "12px 10px" }}>
                                        {item.evaluation ? (
                                            <span className={`risk-badge ${getRiskClass(item.evaluation.risk_band)}`} style={{ whiteSpace: "nowrap", display: "inline-block" }}>{item.evaluation.decision}</span>
                                        ) : "—"}
                                    </td>
                                    <td style={{ padding: "12px 10px", textAlign: "right", fontFamily: "var(--font-mono)", fontSize: 13, color: "var(--text-primary)" }}>{item.evaluation ? `${(item.evaluation.probability * 100).toFixed(1)}%` : "—"}</td>
                                    <td style={{ padding: "12px 10px", textAlign: "right", fontFamily: "var(--font-mono)", fontSize: 13, color: "var(--text-primary)" }}>{item.evaluation ? `${(item.evaluation.max_similarity * 100).toFixed(0)}%` : "—"}</td>
                                    <td style={{ padding: "12px 10px", textAlign: "right", fontFamily: "var(--font-mono)", fontSize: 12, color: "var(--text-muted)" }}>{item.evaluation?.processing_time_ms || 0}ms</td>
                                    <td style={{ padding: "12px 10px", textAlign: "center" }}><span className={`risk-badge ${item.status === "overridden" ? "moderate" : "safe"}`} style={{ fontSize: 10, padding: "2px 6px" }}>{item.status}</span></td>
                                    <td style={{ padding: "12px 10px", textAlign: "right", fontSize: 12, color: "var(--text-muted)", whiteSpace: "nowrap" }}>{new Date(item.created_at).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: '2-digit' })}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}
