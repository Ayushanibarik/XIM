"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

interface WorkflowApp {
    id: number;
    title: string;
    status: string;
    applicant_name: string;
    created_at: string;
    deadline: string | null;
    is_overdue: boolean;
}

function StatusBadge({ status, isOverdue }: { status: string; isOverdue: boolean }) {
    if (status === "PENDING" || status === "EVALUATED")
        return <span className="risk-badge moderate">Review Pending</span>;
    if (status === "CORRECTION_REQUIRED_5_DAY")
        return <span className={`risk-badge ${isOverdue ? "critical" : "high"}`}>5-Day Notice Sent</span>;
    if (status === "REPLY_PENDING_10_DAY")
        return <span className={`risk-badge ${isOverdue ? "critical" : "moderate"}`}>10-Day Reply Awaiting</span>;
    return <span className="risk-badge safe">{status}</span>;
}

export default function WorkflowPage() {
    const router = useRouter();
    const [apps, setApps] = useState<WorkflowApp[]>([]);
    const [loading, setLoading] = useState(true);

    const fetchWorkflows = async () => {
        try {
            const token = localStorage.getItem("pramanika_token");
            if (!token) return router.push("/login");

            const res = await fetch("http://localhost:8000/api/applications/workflow/pending", {
                headers: { Authorization: `Bearer ${token}` },
            });
            if (res.status === 401 || res.status === 403) return router.push("/login");

            const json = await res.json();
            setApps(json);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchWorkflows(); }, []);

    const handleAction = async (appId: number, action: string) => {
        const token = localStorage.getItem("pramanika_token");
        const res = await fetch(`http://localhost:8000/api/applications/${appId}/workflow`, {
            method: "POST",
            headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
            body: JSON.stringify({ action }),
        });
        if (res.ok) fetchWorkflows();
        else { const err = await res.json(); alert(`Error: ${err.detail}`); }
    };

    if (loading) return <div className="loading-overlay"><div className="loading-spinner" /><span>Loading workflows...</span></div>;

    return (
        <div>
            <div className="page-header">
                <h2>⏱️ PRP Act Workflows</h2>
                <p>Manage official 5-day correction and 10-day reply notices</p>
            </div>

            <div className="card">
                <div className="card-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <h3>Pending Applications</h3>
                    <button className="btn btn-sm btn-secondary" onClick={fetchWorkflows}>↺ Refresh</button>
                </div>

                {apps.length === 0 ? (
                    <div className="empty-state">
                        <div className="icon">📭</div>
                        <div className="message">No pending workflows. All applications are up to date.</div>
                    </div>
                ) : (
                    <div className="table-container">
                        <table>
                            <thead>
                                <tr>
                                    <th>Title</th>
                                    <th>Applicant</th>
                                    <th>Submitted</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {apps.map((app) => (
                                    <tr key={app.id}>
                                        <td style={{ fontWeight: 600 }}>{app.title}</td>
                                        <td style={{ color: "var(--text-secondary)" }}>{app.applicant_name || "—"}</td>
                                        <td style={{ fontFamily: "var(--font-mono)", fontSize: 12, color: "var(--text-muted)" }}>
                                            {new Date(app.created_at).toLocaleDateString()}
                                            {app.deadline && (
                                                <div style={{ color: app.is_overdue ? "var(--risk-critical)" : "var(--text-muted)" }}>
                                                    Deadline: {new Date(app.deadline).toLocaleDateString()}
                                                </div>
                                            )}
                                        </td>
                                        <td><StatusBadge status={app.status} isOverdue={app.is_overdue} /></td>
                                        <td>
                                            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                                                {(app.status === "PENDING" || app.status === "EVALUATED") && (
                                                    <button className="btn btn-sm btn-secondary" onClick={() => handleAction(app.id, "REQUIRE_CORRECTION")}>
                                                        Issue 5-Day Notice
                                                    </button>
                                                )}
                                                {app.status === "CORRECTION_REQUIRED_5_DAY" && (
                                                    <button className="btn btn-sm btn-secondary" onClick={() => handleAction(app.id, "RECEIVE_REPLY")}>
                                                        Acknowledge Reply
                                                    </button>
                                                )}
                                                <button className="btn btn-sm btn-primary" onClick={() => handleAction(app.id, "APPROVE")}>
                                                    Approve
                                                </button>
                                                <button className="btn btn-sm btn-danger" onClick={() => handleAction(app.id, "REJECT")}>
                                                    Reject
                                                </button>
                                            </div>
                                        </td>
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
