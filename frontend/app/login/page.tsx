"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { login as apiLogin, setToken, setStoredUser } from "../lib/api";

export default function LoginPage() {
    const [username, setUsername] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);
    const router = useRouter();

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);

        try {
            const data = await apiLogin(username, password);
            setToken(data.access_token);
            setStoredUser({ username: data.username, role: data.role });
            router.push("/evaluate");
        } catch (err: any) {
            setError(err.message || "Incorrect username or password.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="login-page-wrapper">
            {/* Top-left branding — outside the card */}
            <div className="login-page-brand">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#4f46e5" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                </svg>
                <span>PRAMANIKA</span>
            </div>

            <div className="login-card">
                {/* Icon */}
                <div className="login-icon-wrap">
                    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                    </svg>
                </div>

                <h1 className="login-title">Sign in</h1>

                {error && (
                    <div className="login-error">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                            <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
                        </svg>
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit}>
                    <div className="form-group">
                        <label htmlFor="login-username">Username</label>
                        <input
                            id="login-username"
                            className="form-input"
                            type="text"
                            value={username}
                            onChange={(e) => setUsername(e.target.value)}
                            autoComplete="username"
                            autoFocus
                            required
                        />
                    </div>
                    <div className="form-group">
                        <label htmlFor="login-password">Password</label>
                        <input
                            id="login-password"
                            className="form-input"
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            autoComplete="current-password"
                            required
                        />
                    </div>
                    <button
                        id="login-submit"
                        className="btn btn-primary login-btn"
                        type="submit"
                        disabled={loading}
                    >
                        {loading ? <span className="loading-spinner" /> : "Sign in"}
                    </button>
                </form>
            </div>

            {/* Footer — outside the card */}
            <p className="login-page-footer">
                PRAMANIKA · Press Registrar General of India · v1.0
            </p>
        </div>
    );
}
