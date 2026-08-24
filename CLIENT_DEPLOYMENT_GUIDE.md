# JunoAgent 3.0 - Client/Server Deployment Guide

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    YOUR SERVER PC                           │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  start_juno.bat (Full Stack)                          │  │
│  │  - FastAPI Backend (Port 8765) ← Client connections   │  │
│  │  - React Dashboard (Port 5173) ← Manager access       │  │
│  │  - SQLite Database (stores ALL recordings)            │  │
│  │  - Ollama LLM/Vision AI                               │  │
│  └───────────────────────────────────────────────────────┘  │
│         ▲                        ▲                          │
│         │ HTTP POST              │ View Dashboard           │
│         │ /api/shadow/           │ (Optional)               │
│         │ report-session         │                          │
└─────────┼────────────────────────┼──────────────────────────┘
          │                        │
   ┌──────┴────────┬───────────────┴────────┬─────────────────┐
   │               │                        │                 │
┌──▼───────┐  ┌───▼──────┐          ┌──────▼───┐      ┌─────▼────┐
│ Client 1 │  │ Client 2 │   ...    │ Client N │      │ Manager  │
│ Workst.  │  │ Workst.  │          │ Workst.  │      │ Browser  │
│          │  │          │          │          │      │          │
│ Shadow   │  │ Shadow   │          │ Shadow   │      │ Reviews  │
│ Agent    │  │ Agent    │          │ Agent    │      │ Sessions │
│ Only     │  │ Only     │          │ Only     │      │ Dashboard│
└──────────┘  └──────────┘          └──────────┘      └──────────┘
 Port 8765      Port 8765             Port 8765         Port 5173
 (API only)     (API only)            (API only)        (Web UI)
```

## Components

### Server (Your PC)
- **Full JunoAgent installation**
- Runs `start_juno.bat` (Backend + Frontend)
- Collects observations from all clients
- Performs AI extraction and policy synthesis
- Provides dashboard for reviewing all sessions

### Clients (User Workstations)
- **Lightweight Shadow Agent only**
- Runs `start_shadow_agent.bat`
- Records human actions in system tray
- Sends completed sessions to server
- No Ollama, no frontend, minimal dependencies

---

## Step 1: Server Setup (Your PC)

### 1.1 Get Your Server IP Address

```powershell
# Run this on YOUR PC to find IP address
ipconfig
```

Look for **IPv4 Address** on your network adapter (e.g., `192.168.1.100`)

### 1.2 Configure Server to Accept Remote Connections

Edit `juno_core\config.py`:

```python
# Change from:
host: str = "127.0.0.1"  # Localhost only

# To:
host: str = "0.0.0.0"     # Accept from all network IPs
```

### 1.3 Start Server

```batch
start_juno.bat
```

Server will be accessible at:
- **Backend API**: `http://YOUR_SERVER_IP:8765`
- **Dashboard**: `http://YOUR_SERVER_IP:5173`

### 1.4 Configure Firewall (Windows)

Allow incoming connections on both backend (8765) and frontend (5173) ports:

```powershell
# Run as Administrator - Allow Backend API
New-NetFirewallRule -DisplayName "JunoAgent Backend" -Direction Inbound -LocalPort 8765 -Protocol TCP -Action Allow

# Allow Frontend Dashboard
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow
```

Or use GUI:
- Windows Defender Firewall → Advanced Settings
- Inbound Rules → New Rule
- Port → TCP → 8765,5173 → Allow

---

## Step 2: Client Distribution Package

### 2.1 Create Client Distribution Folder

Run this script on YOUR SERVER to create a client package:

```batch
create_client_package.bat
```

This creates: `JunoAgent_Client_Package.zip`

### 2.2 What's in the Client Package

```
JunoAgent_Client/
├── juno_core/              (Shadow learner modules only)
├── .venv/                  (Minimal Python environment)
├── requirements_client.txt (Reduced dependencies)
├── run_shadow_agent.py
├── start_shadow_agent.bat
├── setup_client.bat
└── config.env             (SERVER_URL pre-configured)
```

### 2.3 Install on Client Machines

1. **Extract** `JunoAgent_Client_Package.zip` to `C:\JunoAgent`
2. **Edit** `config.env`:
   ```ini
   JUNO_SERVER_URL=http://192.168.1.100:8765
   JUNO_MACHINE_ID=WORKSTATION-01
   JUNO_OPERATOR_NAME=John_Doe
   ```
3. **Run** `setup_client.bat` (installs Python dependencies)
4. **Run** `start_shadow_agent.bat` (starts tray agent)

---

## Step 3: Client Configuration

### 3.1 Setting the Server URL

Each client needs to know where your server is.

**Method 1: Edit `config.env`**
```ini
JUNO_SERVER_URL=http://192.168.1.100:8765
```

**Method 2: Set Environment Variable**
```batch
setx JUNO_SERVER_URL "http://192.168.1.100:8765"
```

**Method 3: Edit `juno_core\config.py` directly**
```python
central_server_url: str = "http://192.168.1.100:8765"
```

### 3.2 Machine Identity

Each client should have unique IDs:

```ini
JUNO_MACHINE_ID=SALES_DESK_01
JUNO_OPERATOR_NAME=Sarah_Williams
```

---

## Step 4: Testing the Setup

### 4.1 Test Server Connectivity from Client

```powershell
# From client machine, test if server is reachable
Invoke-WebRequest http://192.168.1.100:8765/api/health
```

Should return: `{"status":"online",...}`

### 4.2 Test Recording & Upload

1. **On Client**: Start `start_shadow_agent.bat`
2. **Perform a test ERP entry** (any desktop app)
3. **Check tray notification**: "Session Completed"
4. **On Server**: Open dashboard at `http://localhost:5173`
5. **Navigate to**: Shadow Learning → Observations
6. **Verify**: You see the session from the client machine

---

## File Structure

### Server Files (Keep on YOUR PC)
```
JunoAgent3.0/
├── start_juno.bat          ← Server startup (KEEP)
├── juno_app/               ← React frontend (KEEP)
├── juno_core/              ← Full backend (KEEP)
├── data/                   ← All recordings stored here (KEEP)
├── requirements.txt        ← Full dependencies (KEEP)
└── .venv/                  ← Full Python env (KEEP)
```

### Client Files (Distribute to Users)
```
JunoAgent_Client/
├── start_shadow_agent.bat  ← Client startup (DISTRIBUTE)
├── juno_core/shadow/       ← Shadow learner only (DISTRIBUTE)
├── juno_core/config.py     ← Configuration (DISTRIBUTE)
├── requirements_client.txt ← Minimal deps (DISTRIBUTE)
├── run_shadow_agent.py     ← Client entry (DISTRIBUTE)
├── config.env              ← Server URL config (DISTRIBUTE)
└── setup_client.bat        ← Client installer (DISTRIBUTE)
```

---

## Troubleshooting

### Client Cannot Connect to Server

**Symptom**: Recordings stay local, not sent to server

**Check**:
1. Server IP correct in `config.env`?
2. Firewall allows port 8765?
3. Both machines on same network?
4. Server actually running? (`http://SERVER_IP:8765/api/health`)

**Test connectivity**:
```powershell
# From client
Test-NetConnection -ComputerName 192.168.1.100 -Port 8765
```

### Recordings Not Appearing on Server Dashboard

**Check**:
1. Open Server Dashboard: `http://localhost:5173`
2. Go to: Shadow Learning → Machines
3. Verify client machine appears in list
4. Check client logs for upload errors

### Client Shadow Agent Crashes

**Check**:
1. Dependencies installed? Run `setup_client.bat`
2. Python version 3.9+?
3. Check error in console window

---

## Network Security Considerations

### For Production Deployment

1. **HTTPS**: Use reverse proxy (nginx/IIS) with SSL
2. **Authentication**: Add API key validation to `/api/shadow/report-session`
3. **VPN**: Run over company VPN for security
4. **Firewall**: Restrict port 8765 to internal network only

### Basic API Key Protection (Optional)

Edit server `juno_core\main.py`:
```python
API_KEY = os.getenv("JUNO_API_KEY", "your-secret-key")

@app.post("/api/shadow/report-session")
async def report_shadow_session(req: Dict[str, Any], api_key: str = Header(None)):
    if api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")
    # ... rest of code
```

Edit client `config.env`:
```ini
JUNO_API_KEY=your-secret-key
```

---

## Scaling Considerations

| Clients | Recommendations |
|---------|----------------|
| 1-5     | Single server PC, no changes needed |
| 5-20    | Dedicated server PC, consider PostgreSQL |
| 20-50   | Linux server, Docker, load balancer |
| 50+     | Kubernetes cluster, distributed database |

---

## Next Steps

1. ✅ Set up server (your PC)
2. ✅ Get server IP address
3. ✅ Run `create_client_package.bat`
4. ✅ Distribute ZIP to client PCs
5. ✅ Configure `config.env` on each client
6. ✅ Test with 1 client first
7. ✅ Roll out to remaining users

---

## Quick Reference Commands

### Server (Your PC)
```batch
# Start server
start_juno.bat

# View logs
type data\logs\backend.log

# Check active sessions
curl http://localhost:8765/api/shadow/observations
```

### Client (User Workstations)
```batch
# Install/setup
setup_client.bat

# Start shadow agent
start_shadow_agent.bat

# Test server connection
curl http://SERVER_IP:8765/api/health
```

---

## Support

For issues:
1. Check server logs: `data\logs\`
2. Check client console window for errors
3. Verify network connectivity
4. Review firewall settings
