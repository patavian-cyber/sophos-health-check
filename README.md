# Sophos Central Health Check

A Python toolkit for retrieving and visualising account health scores from the Sophos Central API.

---

## Files

| File | Description |
|---|---|
| `sophos_health_score.py` | CLI script — fetches and prints health scores in the terminal |
| `sophos_dashboard_app.py` | Web dashboard — Flask app with a browser-based UI |
| `requirements.txt` | Python dependencies |

---

## Requirements

- Python 3.8+
- A Sophos Central account with API credentials

### Install dependencies

```bash
pip install -r requirements.txt
```

---

## Setup — API Credentials

1. Log in to [Sophos Central Admin](https://central.sophos.com)
2. Go to **Global Settings → API Credentials**
3. Click **Add** and note your **Client ID** and **Client Secret**

Set them as environment variables before running either script:

**Windows (Command Prompt)**
```cmd
set SOPHOS_CLIENT_ID=your-client-id
set SOPHOS_CLIENT_SECRET=your-client-secret
```

**Windows (PowerShell)**
```powershell
$env:SOPHOS_CLIENT_ID="your-client-id"
$env:SOPHOS_CLIENT_SECRET="your-client-secret"
```

**Mac / Linux**
```bash
export SOPHOS_CLIENT_ID="your-client-id"
export SOPHOS_CLIENT_SECRET="your-client-secret"
```

---

## Usage

### CLI Script

Prints a formatted health score table directly in your terminal.

```bash
python sophos_health_score.py
```

Example output:

```
  Authenticating... done.
  Fetching tenant info... done.
  Fetching health check... done.

╔══════════════════════════════════════════════════════════════════════╗
║            SOPHOS CENTRAL — ACCOUNT HEALTH CHECK                    ║
║                      2026-03-04  14:22:01                           ║
╠══════════════════════════════════════════════════════════════════════╣
║  Computer                     100/100  [████████████████████]  GOOD     ✓  ║
║  Server                       100/100  [████████████████████]  GOOD     ✓  ║
║  Computer                      75/100  [███████████████░░░░░]  FAIR     !  ║
╠══════════════════════════════════════════════════════════════════════╣
║  Tenant: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx                       ║
╚══════════════════════════════════════════════════════════════════════╝
```

---

### Web Dashboard

Launches a local web server and serves an interactive dashboard at `http://localhost:5000`.

```bash
python sophos_dashboard_app.py
```

Then open your browser to **http://localhost:5000**, enter your Client ID and Secret, and click **Run Health Check**.

Features:
- Overall health score gauge
- Per-category score breakdown with progress bars
- Color-coded status badges (Good / Fair / Critical)
- Step-by-step request log

---

## How Scores Work

Both tools use the same logic to extract scores from the API response:

- The API returns a deeply nested JSON object with a `score` field at each category level
- Every `score` field is extracted recursively and displayed with its full breadcrumb path (e.g. `Endpoint / Tamper Protection / Computer`)
- The **overall score** is the lowest of all individual scores

---

## Security Notes

- Never commit your Client ID or Secret to this repository
- Use environment variables or a `.env` file (add `.env` to `.gitignore`)
- Consider setting your GitHub repository to **Private**

---

## License

MIT
