"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { getStoredUser, clearToken } from "./lib/api";
import "./globals.css";

const NAV_ITEMS = [
  {
    section: "Operations", items: [
      { label: "Evaluate Title", icon: "📝", path: "/evaluate" },
      { label: "History", icon: "📊", path: "/history" },
      { label: "Workflows", icon: "⏱️", path: "/workflow" },
    ]
  },
  {
    section: "Review", items: [
      { label: "Overrides", icon: "🔄", path: "/overrides" },
    ]
  },
  {
    section: "Governance", items: [
      { label: "Audit Trail", icon: "📋", path: "/audit" },
      { label: "Fairness", icon: "⚖️", path: "/fairness" },
      { label: "Monitoring", icon: "📈", path: "/monitoring" },
    ]
  },
  {
    section: "Administration", items: [
      { label: "Admin Panel", icon: "⚙️", path: "/admin" },
      { label: "Dashboard", icon: "📊", path: "/dashboard" },
    ]
  },
];

export default function RootLayout({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<{ username: string; role: string } | null>(null);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    // Only run this logic entirely in the browser.
    if (typeof window !== "undefined") {
      const stored = getStoredUser();

      if (stored) {
        // Authenticated — Proceed
        setUser(stored);
        setIsCheckingAuth(false);
      } else {
        // Not authenticated
        setIsCheckingAuth(false); // Make sure we finish checking
        if (pathname !== "/login") {
          // Wait a tick to push if not already to prevent rendering protected pages
          router.push("/login");
        }
      }
    }
  }, [pathname, router]);

  const handleLogout = () => {
    clearToken();
    setUser(null);
    router.push("/login");
  };

  const isLoginPage = pathname === "/login";

  return (
    <html lang="en">
      <head>
        <title>PRAMANIKA — Publication Title Verification System</title>
        <meta name="description" content="Production-grade regulatory decision support platform for publication title verification" />
        <meta name="theme-color" content="#080c18" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
      </head>
      <body>
        {/* If we are still checking auth and it's NOT the login page, render a full-screen loading guard. */}
        {isCheckingAuth && !isLoginPage ? (
          <div className="loading-overlay">
            <div className="loading-spinner" />
            <span>Verifying Session...</span>
          </div>
        ) : isLoginPage ? (
          /* Render the bare login page structure. */
          children
        ) : (
          /* Render the protected application structure. */
          <>
            <div className="app-mesh-bg"><div className="glow" /></div>
            <div className="app-layout">
              {/* Sidebar */}
              <aside className="sidebar">
                <div className="sidebar-logo">
                  <h1>PRAMANIKA</h1>
                </div>

                <nav className="sidebar-nav">
                  {NAV_ITEMS.map((section) => (
                    <div key={section.section}>
                      <div className="nav-section-label">{section.section}</div>
                      {section.items.map((item) => {
                        const isAdmin = item.path === "/admin" || item.path === "/fairness" || item.path === "/monitoring" || item.path === "/dashboard";
                        if (isAdmin && user?.role === "reviewer") return null;
                        const isOverride = item.path === "/overrides";
                        if (isOverride && user?.role !== "supervisor" && user?.role !== "admin") return null;

                        return (
                          <a
                            key={item.path}
                            href={item.path}
                            className={`nav-link ${pathname === item.path ? "active" : ""}`}
                            onClick={(e) => {
                              e.preventDefault();
                              router.push(item.path);
                            }}
                          >
                            <span className="nav-icon">{item.icon}</span>
                            {item.label}
                          </a>
                        );
                      })}
                    </div>
                  ))}
                </nav>

                <div className="sidebar-footer">
                  <div className="user-info">
                    <div className="user-avatar">
                      {user?.username?.charAt(0).toUpperCase() || "?"}
                    </div>
                    <div className="user-details">
                      <div className="name">{user?.username || "..."}</div>
                      <div className="role">{user?.role || "..."}</div>
                    </div>
                    <button
                      className="btn btn-sm btn-secondary"
                      onClick={handleLogout}
                      style={{ marginLeft: "auto" }}
                    >
                      ↪
                    </button>
                  </div>
                </div>
              </aside>

              {/* Main Content */}
              <main className="main-content">
                {children}
              </main>
            </div>
          </>
        )}
      </body>
    </html>
  );
}
