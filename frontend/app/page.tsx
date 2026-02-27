"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { getStoredUser } from "./lib/api";

export default function HomePage() {
  const router = useRouter();

  useEffect(() => {
    // Check if we already have an active session
    // This runs immediately upon visiting the root url /
    const stored = getStoredUser();

    if (stored) {
      router.push("/evaluate");
    } else {
      router.push("/login"); // Immediately route anonymous sessions to login
    }
  }, [router]);

  return (
    <div className="loading-overlay">
      <div className="loading-spinner" />
      <span>Loading PRAMANIKA...</span>
    </div>
  );
}
