"use client";

import { useEffect, useState } from "react";
import { getAnalytics } from "../lib/api";
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid,
    Tooltip as RechartsTooltip, ResponsiveContainer,
    LineChart, Line, PieChart, Pie, Cell,
} from "recharts";

export default function Dashboard() {
    const [data, setData] = useState<any>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        getAnalytics()
            .then(setData)
            .catch((err) => setError(err.message || "Failed to load dashboard"))
            .finally(() => setLoading(false));
    }, []);

    if (loading) return <div className="loading-overlay"><div className="loading-spinner" /><span>Loading dashboard...</span></div>;

    if (error) return (
        <div>
            <div className="page-header">
                <h2>📊 Dashboard</h2>
                <p>System analytics and risk distribution</p>
            </div>
            <div className="card">
                <div className="empty-state">
                    <div className="icon">⚠️</div>
                    <div className="message">{error}</div>
                </div>
            </div>
        </div>
    );

    const kpis = [
        { label: "Total Applications", value: data.kpis.total_submitted, color: "var(--accent-primary)" },
        { label: "Pending Actions", value: data.kpis.pending_verifications, color: "#f59e0b" },
        { label: "Critical Flags", value: data.kpis.critical_flags, color: "var(--risk-critical)" },
        { label: "Approval Rate", value: `${data.kpis.approval_rate}%`, color: "var(--risk-safe)" },
    ];

    return (
        <div>
            <div className="page-header">
                <h2>📊 Dashboard</h2>
                <p>System analytics and risk distribution</p>
            </div>

            {/* KPI row */}
            <div className="metrics-row" style={{ marginBottom: 24 }}>
                {kpis.map((k) => (
                    <div className="metric-card" key={k.label}>
                        <div className="label">{k.label}</div>
                        <div className="value" style={{ color: k.color }}>{k.value}</div>
                    </div>
                ))}
            </div>

            {/* Charts row */}
            <div className="grid-2" style={{ marginBottom: 24 }}>
                {/* Application trend */}
                <div className="card">
                    <div className="card-header"><h3>Application Influx — Last 7 Days</h3></div>
                    <div style={{ height: 220 }}>
                        <ResponsiveContainer width="100%" height="100%">
                            <LineChart data={data.influx_trend} margin={{ top: 4, right: 16, left: -20, bottom: 0 }}>
                                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-default)" vertical={false} />
                                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "var(--text-muted)" }} axisLine={false} tickLine={false} />
                                <YAxis tick={{ fontSize: 11, fill: "var(--text-muted)" }} axisLine={false} tickLine={false} allowDecimals={false} />
                                <RechartsTooltip contentStyle={{ borderRadius: 8, border: "1px solid var(--border-default)", boxShadow: "var(--shadow-md)", fontSize: 12 }} />
                                <Line type="monotone" dataKey="applications" stroke="var(--accent-primary)" strokeWidth={2.5} dot={{ fill: "var(--accent-primary)", r: 4 }} activeDot={{ r: 6 }} />
                            </LineChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Risk distribution */}
                <div className="card">
                    <div className="card-header"><h3>Risk Classification</h3></div>
                    <div style={{ height: 220 }}>
                        <ResponsiveContainer width="100%" height="100%">
                            <PieChart>
                                <Pie data={data.risk_distribution} cx="45%" cy="50%" innerRadius={60} outerRadius={90} paddingAngle={4} dataKey="value">
                                    {data.risk_distribution.map((entry: any, i: number) => (
                                        <Cell key={i} fill={entry.fill} />
                                    ))}
                                </Pie>
                                <RechartsTooltip contentStyle={{ borderRadius: 8, border: "1px solid var(--border-default)", fontSize: 12 }} />
                            </PieChart>
                        </ResponsiveContainer>
                    </div>
                    <div style={{ display: "flex", gap: 16, flexWrap: "wrap", padding: "0 8px 8px", justifyContent: "center" }}>
                        {data.risk_distribution.map((entry: any) => (
                            <div key={entry.name} style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 12, color: "var(--text-secondary)" }}>
                                <div style={{ width: 10, height: 10, borderRadius: "50%", background: entry.fill, flexShrink: 0 }} />
                                {entry.name}
                            </div>
                        ))}
                    </div>
                </div>
            </div>

            {/* Top violations */}
            {data.top_rules?.length > 0 && (
                <div className="card">
                    <div className="card-header"><h3>Top PRGI Rule Violations</h3></div>
                    <div style={{ height: 260 }}>
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={data.top_rules} layout="vertical" margin={{ top: 4, right: 24, left: 220, bottom: 4 }}>
                                <CartesianGrid strokeDasharray="3 3" horizontal stroke="var(--border-default)" vertical={false} />
                                <XAxis type="number" tick={{ fontSize: 11, fill: "var(--text-muted)" }} axisLine={false} tickLine={false} allowDecimals={false} />
                                <YAxis dataKey="name" type="category" tick={{ fontSize: 11, fill: "var(--text-secondary)", width: 210 }} axisLine={false} tickLine={false} />
                                <RechartsTooltip contentStyle={{ borderRadius: 8, border: "1px solid var(--border-default)", fontSize: 12 }} />
                                <Bar dataKey="count" fill="var(--accent-primary)" radius={[0, 4, 4, 0]} barSize={20} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>
            )}
        </div>
    );
}
