#!/usr/bin/env python3
"""
Sophos Health Check Dashboard — Flask backend
Run: python sophos_dashboard_app.py
Then open http://localhost:5000

Requirements:
    pip install flask requests
"""

from flask import Flask, request, jsonify, render_template_string
import requests as req
import re

app = Flask(__name__)

SOPHOS_AUTH_URL   = "https://id.sophos.com/api/v2/oauth2/token"
SOPHOS_WHOAMI_URL = "https://api.central.sophos.com/whoami/v1"

# ── Shared score extraction logic (mirrors sophos_health_score.py) ──

def format_key(key):
    key = key.replace("-", " ")
    key = re.sub(r'([A-Z])', r' \1', key)
    return key.strip().title()

def extract_scores(data, path=""):
    """Recursively walk the response and yield (label, score) for every
    dict that contains a 'score' key."""
    if isinstance(data, dict):
        if "score" in data and isinstance(data["score"], (int, float)):
            yield (path.strip(" /"), data["score"])
        else:
            for key, value in data.items():
                if key == "tenant":
                    continue
                segment = format_key(key)
                new_path = f"{path} / {segment}" if path else segment
                yield from extract_scores(value, new_path)

# ── HTML Dashboard ───────────────────────────────────────────────────

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Sophos Health Check</title>
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet"/>
<style>
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:#070e1a;font-family:'Syne',sans-serif;color:#c8d8e8;min-height:100vh;padding:40px 24px}
  @keyframes fadeUp{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
  @keyframes spin{to{transform:rotate(360deg)}}
  .container{max-width:960px;margin:0 auto}

  /* Header */
  .header{margin-bottom:40px;animation:fadeUp .4s ease both}
  .header-row{display:flex;align-items:center;gap:12px;margin-bottom:6px}
  .shield{width:38px;height:38px;border-radius:9px;background:linear-gradient(135deg,#00e5a0,#00b4d8);display:flex;align-items:center;justify-content:center;font-size:20px}
  h1{font-size:26px;font-weight:800;color:#e8f4ff;letter-spacing:-.02em}
  .subtitle{font-size:12px;color:#2a4a6a;font-family:'DM Mono',monospace;letter-spacing:.1em}

  /* Credentials card */
  .card{background:linear-gradient(135deg,#0f1829,#0a1322);border:1px solid #1e2d42;border-radius:14px;padding:24px;margin-bottom:20px;animation:fadeUp .4s ease both}
  .section-label{font-size:11px;color:#3a5a7a;font-family:'DM Mono',monospace;letter-spacing:.12em;margin-bottom:16px}
  .fields{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:16px}
  label{font-size:11px;color:#5a7a9a;font-family:'DM Mono',monospace;display:block;margin-bottom:6px}
  input{background:#0a1020;border:1px solid #1e2d42;border-radius:8px;color:#c8d8e8;font-family:'DM Mono',monospace;font-size:13px;padding:10px 14px;outline:none;width:100%;transition:border-color .2s}
  input:focus{border-color:#00e5a0}
  button{background:linear-gradient(135deg,#00e5a0,#00b4d8);border:none;border-radius:8px;color:#070e1a;font-family:'Syne',sans-serif;font-size:14px;font-weight:700;padding:11px 28px;cursor:pointer;display:flex;align-items:center;gap:8px;transition:opacity .2s;letter-spacing:.02em}
  button:disabled{opacity:.5;cursor:not-allowed;background:#1e2d42;color:#3a5a7a}
  .spinner{width:14px;height:14px;border:2px solid #1e2d4270;border-top-color:#00e5a0;border-radius:50%;animation:spin .7s linear infinite}

  /* Log & error */
  .log{background:#070e1a;border:1px solid #1e2d42;border-radius:12px;padding:14px 18px;margin-bottom:20px;font-family:'DM Mono',monospace;font-size:12px;display:none}
  .log-line{padding:2px 0;display:flex;gap:8px}
  .log-idx{color:#1e2d42}
  .log-info{color:#3a5a7a}.log-ok{color:#00e5a0}.log-err{color:#ff4d6d}
  .error-box{background:#1a0a10;border:1px solid #ff4d6d40;border-radius:12px;padding:16px 20px;margin-bottom:20px;color:#ff4d6d;font-family:'DM Mono',monospace;font-size:13px;display:none}

  /* Results */
  .results{display:none}

  /* Overall banner */
  .overall-card{background:linear-gradient(135deg,#0f1829,#0a1322);border:1px solid #1e2d42;border-radius:14px;padding:32px;margin-bottom:20px;display:flex;align-items:center;gap:40px;position:relative;overflow:hidden;animation:fadeUp .4s ease both}
  .overall-glow{position:absolute;inset:0;pointer-events:none}
  .gauge-wrap{position:relative;flex-shrink:0}
  .gauge-label{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px}
  .gauge-num{font-size:42px;font-weight:800;font-family:'Syne',sans-serif;line-height:1}
  .gauge-denom{font-size:12px;color:#5a7a9a;font-family:'DM Mono',monospace}
  .status-badge{font-size:13px;font-weight:600;font-family:'DM Mono',monospace;letter-spacing:.12em;text-transform:uppercase;border-radius:20px;padding:4px 14px;display:inline-block;margin-top:10px}
  .overall-meta{font-size:11px;color:#2a4a6a;font-family:'DM Mono',monospace;margin-top:10px;line-height:2}

  /* Score rows table */
  .scores-table{width:100%;border-collapse:collapse;animation:fadeUp .4s ease .1s both}
  .scores-table th{font-size:10px;color:#2a4a6a;font-family:'DM Mono',monospace;letter-spacing:.12em;text-align:left;padding:0 12px 10px;border-bottom:1px solid #1e2d42}
  .scores-table th.right{text-align:right}
  .scores-table td{padding:11px 12px;border-bottom:1px solid #0f1829;vertical-align:middle}
  .scores-table tr:last-child td{border-bottom:none}
  .scores-table tr{transition:background .15s}
  .scores-table tr:hover td{background:#0f1829}

  .score-label{font-size:13px;color:#c8d8e8;font-family:'DM Mono',monospace}
  .score-section{font-size:10px;color:#2a4a6a;font-family:'DM Mono',monospace;margin-top:2px}
  .score-val{font-size:15px;font-weight:700;font-family:'DM Mono',monospace;text-align:right;white-space:nowrap}
  .bar-cell{width:160px}
  .bar-bg{background:#0a1020;border-radius:4px;height:6px;overflow:hidden}
  .bar-fill{height:6px;border-radius:4px;transition:width 1s cubic-bezier(.4,0,.2,1)}
  .badge{font-size:10px;font-family:'DM Mono',monospace;letter-spacing:.08em;border-radius:10px;padding:3px 10px;white-space:nowrap;text-align:center}

  ::-webkit-scrollbar{width:4px}
  ::-webkit-scrollbar-track{background:#0a1020}
  ::-webkit-scrollbar-thumb{background:#1e2d42;border-radius:2px}
</style>
</head>
<body>
<div class="container">

  <div class="header">
    <div class="header-row">
      <div class="shield">🛡</div>
      <h1>Sophos Central</h1>
    </div>
    <div class="subtitle">ACCOUNT HEALTH CHECK DASHBOARD</div>
  </div>

  <div class="card" style="animation-delay:.05s">
    <div class="section-label">API CREDENTIALS</div>
    <div class="fields">
      <div>
        <label>CLIENT ID</label>
        <input id="clientId" type="text" placeholder="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"/>
      </div>
      <div>
        <label>CLIENT SECRET</label>
        <input id="clientSecret" type="password" placeholder="••••••••••••••••"/>
      </div>
    </div>
    <button id="runBtn" onclick="runCheck()">▶ Run Health Check</button>
  </div>

  <div class="error-box" id="errorBox"></div>
  <div class="log" id="logBox"></div>
  <div class="results" id="results"></div>

</div>
<script>
function scoreColor(s){
  if(s===null||s===undefined)return"#4a5568";
  if(s>=80)return"#00e5a0";
  if(s>=50)return"#f6c90e";
  return"#ff4d6d";
}
function scoreLabel(s){
  if(s===null||s===undefined)return"—";
  if(s>=80)return"GOOD";
  if(s>=50)return"FAIR";
  return"CRITICAL";
}
function gaugeSVG(score,size,stroke){
  const r=(size-stroke)/2,cx=size/2,cy=size/2;
  const circ=2*Math.PI*r;
  const dash=score!==null?(score/100)*circ:0;
  const col=scoreColor(score);
  return `<svg width="${size}" height="${size}" style="transform:rotate(-90deg)">
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="#1a2235" stroke-width="${stroke}"/>
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="${col}" stroke-width="${stroke}"
      stroke-dasharray="${dash} ${circ}" stroke-linecap="round"
      style="transition:stroke-dasharray 1.2s cubic-bezier(.4,0,.2,1)"/>
  </svg>`;
}

let logCount=0;
function addLog(msg,type="info"){
  const box=document.getElementById("logBox");
  box.style.display="block";
  logCount++;
  box.innerHTML+=`<div class="log-line"><span class="log-idx">[${String(logCount).padStart(2,"0")}]</span><span class="log-${type}">${msg}</span></div>`;
}

async function runCheck(){
  const clientId=document.getElementById("clientId").value.trim();
  const clientSecret=document.getElementById("clientSecret").value.trim();
  const btn=document.getElementById("runBtn");
  const errBox=document.getElementById("errorBox");
  const logBox=document.getElementById("logBox");
  const results=document.getElementById("results");

  if(!clientId||!clientSecret){
    errBox.textContent="✕ Please enter your Client ID and Client Secret.";
    errBox.style.display="block";return;
  }
  btn.disabled=true;
  btn.innerHTML='<div class="spinner"></div> Running Check...';
  errBox.style.display="none";
  logBox.innerHTML="";logBox.style.display="none";
  results.style.display="none";logCount=0;

  try{
    addLog("Sending request to backend...");
    const res=await fetch("/run",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({client_id:clientId,client_secret:clientSecret})
    });
    const data=await res.json();
    if(data.log)data.log.forEach(l=>addLog(l.msg,l.type));
    if(!data.ok){errBox.textContent="✕ "+data.error;errBox.style.display="block";return;}

    const scores=data.scores;   // [ [label, score], ... ]
    const overall=data.overall;
    const col=scoreColor(overall);
    const heading=overall>=80?"Tenant is healthy":overall>=50?"Attention required":"Immediate action needed";

    let html=`
    <div class="overall-card">
      <div class="overall-glow" style="background:radial-gradient(ellipse at 20% 50%,${col}08,transparent 60%)"></div>
      <div class="gauge-wrap">
        ${gaugeSVG(overall,180,14)}
        <div class="gauge-label">
          <div class="gauge-num" style="color:${col}">${overall??'—'}</div>
          <div class="gauge-denom">/ 100</div>
        </div>
      </div>
      <div>
        <div class="section-label">OVERALL HEALTH</div>
        <div style="font-size:26px;font-weight:800;color:#e8f4ff;letter-spacing:-.02em">${heading}</div>
        <span class="status-badge" style="color:${col};background:${col}18;border:1px solid ${col}40">${scoreLabel(overall)}</span>
        <div class="overall-meta">
          ${data.tenant_id?"TENANT &nbsp;"+data.tenant_id+"<br>":""}
          CHECKED &nbsp;${new Date().toLocaleString()}
        </div>
      </div>
    </div>

    <div class="card" style="padding:0;overflow:hidden">
      <table class="scores-table">
        <thead>
          <tr>
            <th>CATEGORY</th>
            <th class="right">SCORE</th>
            <th>PROGRESS</th>
            <th>STATUS</th>
          </tr>
        </thead>
        <tbody>`;

    scores.forEach(([label,score])=>{
      const c=scoreColor(score);
      // Split "Section / Sub / Detail" into top-level and rest
      const parts=label.split(" / ");
      const main=parts[parts.length-1];
      const crumb=parts.slice(0,-1).join(" / ");
      html+=`
        <tr>
          <td>
            <div class="score-label">${main}</div>
            ${crumb?`<div class="score-section">${crumb}</div>`:""}
          </td>
          <td><div class="score-val" style="color:${c}">${score}</div></td>
          <td class="bar-cell">
            <div class="bar-bg">
              <div class="bar-fill" style="width:${score}%;background:${c}"></div>
            </div>
          </td>
          <td>
            <span class="badge" style="color:${c};background:${c}18;border:1px solid ${c}30">${scoreLabel(score)}</span>
          </td>
        </tr>`;
    });

    html+=`</tbody></table></div>`;
    results.innerHTML=html;
    results.style.display="block";

  }catch(e){
    errBox.textContent="✕ Request failed: "+e.message;
    errBox.style.display="block";
    addLog(e.message,"error");
  }finally{
    btn.disabled=false;
    btn.innerHTML="▶ Run Health Check";
  }
}
</script>
</body>
</html>
"""

# ── Flask routes ─────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/run", methods=["POST"])
def run_check():
    body          = request.get_json()
    client_id     = body.get("client_id", "")
    client_secret = body.get("client_secret", "")
    log = []

    def ok_log(msg):   log.append({"msg": msg, "type": "ok"})
    def info_log(msg): log.append({"msg": msg, "type": "info"})
    def err_log(msg):  log.append({"msg": msg, "type": "error"})

    try:
        # Step 1 — Auth
        info_log("Authenticating with Sophos ID...")
        auth_res = req.post(
            SOPHOS_AUTH_URL,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            data={"grant_type": "client_credentials", "client_id": client_id,
                  "client_secret": client_secret, "scope": "token"},
            timeout=30,
        )
        auth_data = auth_res.json()
        if not auth_res.ok or auth_data.get("errorCode") != "success":
            raise Exception(auth_data.get("message") or auth_data.get("error") or "Authentication failed")
        token = auth_data["access_token"]
        ok_log("Authentication successful.")

        # Step 2 — Whoami
        info_log("Fetching tenant identity...")
        whoami_res = req.get(SOPHOS_WHOAMI_URL, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        if not whoami_res.ok:
            raise Exception(f"Whoami failed: {whoami_res.status_code}")
        whoami    = whoami_res.json()
        tenant_id = whoami["id"]
        api_hosts = whoami.get("apiHosts", {})
        api_host  = api_hosts.get("dataRegion") or api_hosts.get("global", "https://api.central.sophos.com")
        ok_log(f"Tenant identified. Host: {api_host}")

        # Step 3 — Health check
        info_log("Fetching account health check...")
        hc_res = req.get(
            f"{api_host}/account-health-check/v1/health-check",
            headers={"Authorization": f"Bearer {token}", "X-Tenant-ID": tenant_id,
                     "Content-Type": "application/json"},
            timeout=30,
        )
        if not hc_res.ok:
            raise Exception(f"Health check failed ({hc_res.status_code}): {hc_res.text}")
        data = hc_res.json()
        ok_log("Health check data received.")

        # Extract scores using the same recursive logic as the CLI script
        scores = list(extract_scores(data))
        overall = int(min(s for _, s in scores)) if scores else None

        return jsonify({"ok": True, "scores": scores, "overall": overall,
                        "tenant_id": tenant_id, "log": log})

    except Exception as e:
        err_log(str(e))
        return jsonify({"ok": False, "error": str(e), "log": log})


if __name__ == "__main__":
    print("Starting Sophos Health Check Dashboard...")
    print("Open http://localhost:5000 in your browser")
    app.run(debug=False, port=5000)
