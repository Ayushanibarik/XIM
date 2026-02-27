"""
PRAMANIKA — Latency Profiler
Tests the live server at localhost:8000 via HTTP.
Ensures the full pipeline (including auth bypass) is measured accurately.
"""
import time
import requests

BASE_URL = "http://localhost:8000"

def get_auth_token():
    for password in ["admin123", "admin", "password"]:
        resp = requests.post(f"{BASE_URL}/api/auth/login", data={
            "username": "admin",
            "password": password,
        })
        if resp.status_code == 200:
            return resp.json().get("access_token")
    print(f"[WARN] Auth failed: {resp.status_code} {resp.text[:200]}")
    return None

def run_profile():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    titles_to_test = [
        "Daily Sun",
        "Hindustan Times",
        "Times of India",
        "Dainik Bhaskar",
        "The Morning Herald",
    ]

    print("--- WARMUP RUN ---")
    start = time.time()
    requests.post(f"{BASE_URL}/api/evaluate", json={"title": "Warmup Run"}, headers=headers)
    print(f"Warmup took {int((time.time() - start) * 1000)} ms\n")

    print("--- MEASURING LATENCY ---")
    times = []
    for title in titles_to_test:
        start = time.time()
        resp = requests.post(f"{BASE_URL}/api/evaluate", json={"title": title}, headers=headers)
        elapsed = int((time.time() - start) * 1000)
        times.append(elapsed)
        if resp.status_code == 200:
            server_ms = resp.json().get("processing_time_ms", "?")
            print(f"  '{title}' → {elapsed}ms total (server: {server_ms}ms)")
        else:
            print(f"  '{title}' → ERROR {resp.status_code}: {resp.text[:100]}")

    if times:
        print(f"\n--- SUMMARY ---")
        print(f"  Min:  {min(times)}ms")
        print(f"  Max:  {max(times)}ms")
        print(f"  Avg:  {int(sum(times)/len(times))}ms")

if __name__ == "__main__":
    run_profile()
