"use client";

import { useEffect, useState } from "react";
import { getPolicies, createPolicy, simulatePolicy, reloadModel, getHealth } from "../lib/api";
import type { PolicyData } from "../lib/types";

export default function AdminPage() {
    const [policies, setPolicies] = useState<PolicyData[]>([]);
    const [health, setHealth] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [showCreate, setShowCreate] = useState(false);
    const [simResult, setSimResult] = useState<any>(null);

    // Policy form
    const [form, setForm] = useState({
        policy_version: "", min_accept_probability: 0.3, max_similarity_allowed: 0.6,
        density_penalty_weight: 1.0, semantic_weight: 0.35, phonetic_weight: 0.25,
        structural_weight: 0.2, string_weight: 0.2, justification: "",
    });

    useEffect(() => {
        Promise.all([getPolicies(), getHealth()]).then(([p, h]) => {
            setPolicies(p || []);
            setHealth(h);
            setLoading(false);
        }).catch(() => setLoading(false));
    }, []);

    const handleCreate = async (e: React.FormEvent) => {
        e.preventDefault();
        try {
            await createPolicy(form);
            const p = await getPolicies();
            setPolicies(p);
            setShowCreate(false);
        } catch (err: any) {
            alert(err.message);
        }
    };

    const handleSimulate = async () => {
        try {
            const result = await simulatePolicy({ min_probability: form.min_accept_probability, max_similarity: form.max_similarity_allowed });
            setSimResult(result);
        } catch (err: any) {
            alert(err.message);
        }
    };

    const handleReload = async () => {
        try {
            const result = await reloadModel();
            alert(`Reloaded: ${result.title_count} titles indexed`);
            setHealth(await getHealth());
        } catch (err: any) {
            alert(err.message);
        }
    };

    if (loading) return <div className="loading-overlay"><div className="loading-spinner" /></div>;

    return (
        <div>
            <div className="page-header">
                <h2>⚙️ Admin Panel</h2>
                <p>Policy management, model lifecycle, and system configuration</p>
            </div>

            {/* System Health */}
            <div className="metrics-row">
                <div className="metric-card">
                    <div className="label">Titles Indexed</div>
                    <div className="value">{health?.titles_loaded || 0}</div>
                </div>
                <div className="metric-card">
                    <div className="label">Model Status</div>
                    <div className="value" style={{ fontSize: 16 }}>{health?.model_fitted ? "Trained" : "Heuristic"}</div>
                </div>
                <div className="metric-card">
                    <div className="label">Actions</div>
                    <button className="btn btn-primary btn-sm" onClick={handleReload} style={{ marginTop: 4 }}>🔄 Reload Index</button>
                </div>
            </div>

            {/* Policy Management */}
            <div className="card" style={{ marginBottom: 24 }}>
                <div className="card-header">
                    <h3>📜 Decision Policies</h3>
                    <button className="btn btn-primary btn-sm" onClick={() => setShowCreate(!showCreate)}>+ New Policy</button>
                </div>

                {showCreate && (
                    <form onSubmit={handleCreate} style={{ marginBottom: 20, padding: 16, background: "var(--bg-tertiary)", borderRadius: "var(--radius-md)" }}>
                        <div className="grid-3">
                            <div className="form-group">
                                <label>Version</label>
                                <input className="form-input" value={form.policy_version} onChange={(e) => setForm({ ...form, policy_version: e.target.value })} placeholder="v2.0.0" required />
                            </div>
                            <div className="form-group">
                                <label>Min Accept Probability</label>
                                <input className="form-input" type="number" step="0.01" value={form.min_accept_probability} onChange={(e) => setForm({ ...form, min_accept_probability: +e.target.value })} />
                            </div>
                            <div className="form-group">
                                <label>Max Similarity Allowed</label>
                                <input className="form-input" type="number" step="0.01" value={form.max_similarity_allowed} onChange={(e) => setForm({ ...form, max_similarity_allowed: +e.target.value })} />
                            </div>
                        </div>
                        <div className="grid-3">
                            <div className="form-group">
                                <label>Semantic Weight</label>
                                <input className="form-input" type="number" step="0.01" value={form.semantic_weight} onChange={(e) => setForm({ ...form, semantic_weight: +e.target.value })} />
                            </div>
                            <div className="form-group">
                                <label>Phonetic Weight</label>
                                <input className="form-input" type="number" step="0.01" value={form.phonetic_weight} onChange={(e) => setForm({ ...form, phonetic_weight: +e.target.value })} />
                            </div>
                            <div className="form-group">
                                <label>Density Penalty</label>
                                <input className="form-input" type="number" step="0.1" value={form.density_penalty_weight} onChange={(e) => setForm({ ...form, density_penalty_weight: +e.target.value })} />
                            </div>
                        </div>
                        <div className="form-group">
                            <label>Justification</label>
                            <textarea className="form-input" value={form.justification} onChange={(e) => setForm({ ...form, justification: e.target.value })} placeholder="Reason for policy change..." />
                        </div>
                        <div style={{ display: "flex", gap: 8 }}>
                            <button className="btn btn-primary" type="submit">Create Policy</button>
                            <button className="btn btn-secondary" type="button" onClick={handleSimulate}>📊 Simulate Impact</button>
                        </div>
                        {simResult && (
                            <div style={{ marginTop: 12, fontSize: 13, color: "var(--text-secondary)" }}>
                                Impact: {simResult.would_change}/{simResult.total_evaluations} decisions would change ({simResult.change_percentage}%)
                            </div>
                        )}
                    </form>
                )}

                <div className="table-container">
                    <table>
                        <thead><tr><th>Version</th><th>Min Prob</th><th>Max Sim</th><th>Status</th><th>Approved By</th><th>Effective</th></tr></thead>
                        <tbody>
                            {policies.map((p) => (
                                <tr key={p.id}>
                                    <td style={{ fontWeight: 600 }}>{p.policy_version}</td>
                                    <td>{p.min_accept_probability}</td>
                                    <td>{p.max_similarity_allowed}</td>
                                    <td><span className={`risk-badge ${p.is_active ? "safe" : "moderate"}`}>{p.is_active ? "Active" : "Archived"}</span></td>
                                    <td>{p.approved_by}</td>
                                    <td style={{ fontSize: 12 }}>{new Date(p.effective_from).toLocaleDateString()}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    );
}
