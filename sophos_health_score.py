#!/usr/bin/env python3
"""
Sophos Central - Account Health Check
Fetches and displays health scores for a Sophos Central tenant.

Requirements:
    pip install requests

Setup:
    export SOPHOS_CLIENT_ID="your-client-id"
    export SOPHOS_CLIENT_SECRET="your-client-secret"
"""

import os
import sys
import re
import requests
from datetime import datetime

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────
CLIENT_ID     = os.environ.get("SOPHOS_CLIENT_ID",     "YOUR_CLIENT_ID_HERE")
CLIENT_SECRET = os.environ.get("SOPHOS_CLIENT_SECRET", "YOUR_CLIENT_SECRET_HERE")

SOPHOS_AUTH_URL   = "https://id.sophos.com/api/v2/oauth2/token"
SOPHOS_WHOAMI_URL = "https://api.central.sophos.com/whoami/v1"
# ──────────────────────────────────────────────

WIDTH = 70

def bar(score, width=20):
    filled = int((score / 100) * width)
    return f"[{'█' * filled}{'░' * (width - filled)}]"

def rating(score):
    if score >= 80: return "GOOD     ✓"
    if score >= 50: return "FAIR     !"
    return "CRITICAL ✗"

def format_key(key):
    """Convert camelCase/kebab-case to Title Case."""
    key = key.replace("-", " ")
    key = re.sub(r'([A-Z])', r' \1', key)
    return key.strip().title()

def extract_scores(data, path=""):
    """
    Recursively walk the response and yield (label, score) for every
    dict that contains a 'score' key.
    """
    if isinstance(data, dict):
        if "score" in data and isinstance(data["score"], (int, float)):
            yield (path.strip(" /"), data["score"])
        else:
            for key, value in data.items():
                if key == "tenant":
                    continue  # skip tenant metadata
                segment = format_key(key)
                new_path = f"{path} / {segment}" if path else segment
                yield from extract_scores(value, new_path)
    # Non-dict values (lists, strings, etc.) are ignored

def print_header():
    print()
    print("╔" + "═" * WIDTH + "╗")
    print("║" + " SOPHOS CENTRAL — ACCOUNT HEALTH CHECK".center(WIDTH) + "║")
    print("║" + datetime.now().strftime("%Y-%m-%d  %H:%M:%S").center(WIDTH) + "║")
    print("╠" + "═" * WIDTH + "╣")

def print_score_row(label, score):
    score_str  = f"{score:>3}/100"
    bar_str    = bar(score)
    rating_str = rating(score)
    line = f"  {label:<30} {score_str}  {bar_str}  {rating_str}"
    # Truncate label if too long to fit
    if len(line) > WIDTH - 1:
        label = label[:27] + "..."
        line = f"  {label:<30} {score_str}  {bar_str}  {rating_str}"
    print(f"║ {line:<{WIDTH - 1}}║")

def print_footer(tenant_id):
    print("╠" + "═" * WIDTH + "╣")
    print("║" + f"  Tenant: {tenant_id}".ljust(WIDTH) + "║")
    print("╚" + "═" * WIDTH + "╝")
    print()

def get_access_token():
    response = requests.post(
        SOPHOS_AUTH_URL,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        data={
            "grant_type":    "client_credentials",
            "client_id":     CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "scope":         "token",
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("errorCode") != "success":
        raise RuntimeError(f"Authentication failed: {data}")
    return data["access_token"]

def get_whoami(token):
    response = requests.get(
        SOPHOS_WHOAMI_URL,
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()

def get_health_check(token, tenant_id, api_host):
    response = requests.get(
        f"{api_host}/account-health-check/v1/health-check",
        headers={
            "Authorization": f"Bearer {token}",
            "X-Tenant-ID":   tenant_id,
            "Content-Type":  "application/json",
        },
        timeout=30,
    )
    if not response.ok:
        print(f"  [ERROR] Status: {response.status_code}")
        print(f"  [ERROR] Body:   {response.text}")
        response.raise_for_status()
    return response.json()

def main():
    if "YOUR_CLIENT_ID_HERE" in CLIENT_ID or "YOUR_CLIENT_SECRET_HERE" in CLIENT_SECRET:
        print("ERROR: Set SOPHOS_CLIENT_ID and SOPHOS_CLIENT_SECRET as environment variables.")
        sys.exit(1)

    print("  Authenticating...", end="", flush=True)
    token = get_access_token()
    print(" done.")

    print("  Fetching tenant info...", end="", flush=True)
    whoami    = get_whoami(token)
    tenant_id = whoami["id"]
    api_hosts = whoami.get("apiHosts", {})
    api_host  = api_hosts.get("dataRegion") or api_hosts.get("global", "https://api.central.sophos.com")
    print(" done.")

    print("  Fetching health check...", end="", flush=True)
    data = get_health_check(token, tenant_id, api_host)
    print(" done.")

    scores = list(extract_scores(data))

    if not scores:
        print("\n  No scores found in the response.")
        print(f"  Raw response: {data}\n")
        sys.exit(0)

    print_header()
    for label, score in scores:
        print_score_row(label, score)
    print_footer(tenant_id)

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.HTTPError as e:
        print(f"\n  [ERROR] HTTP {e.response.status_code}: {e.response.text}")
        sys.exit(1)
    except requests.exceptions.RequestException as e:
        print(f"\n  [ERROR] {e}")
        sys.exit(1)
