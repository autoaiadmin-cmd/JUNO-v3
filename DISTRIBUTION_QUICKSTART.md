# JunoAgent 3.0 - Distribution Quick Start Guide

## 🎯 Goal
Set up a **server** (your PC) that collects recordings from multiple **client** workstations.

---

## 📋 Overview

```
┌─────────────────────────────────────────────────────────┐
│  YOUR PC (Server)                                       │
│  ├── Backend API (collects all recordings)             │
│  ├── Dashboard (view all sessions)                     │
│  └── Database (stores everything)                      │
└──────────────▲──────────────────────────────────────────┘
               │ HTTP POST recordings
               │
       ┌───────┴────────┬──────────────┬─────────────┐
       │                │              │             │
   ┌───▼────┐      ┌────▼───┐     ┌───▼────┐   ┌───▼────┐
   │ Client │      │ Client │     │ Client │   │ Client │
   │   #1   │      │   #2   │     │   #3   │   │   #4   │
   └────────┘      └────────┘     └────────┘   └────────┘
   Shadow Agent    Shadow Agent   Shadow Agent  Shadow Agent
   (Tray App)      (Tray App)     (Tray App)   (Tray App)
```

---

## 🚀 Server Setup (5 Minutes)

### Step 1: Find Your Server IP

```powershell
ipconfig
```

Note your **IPv4 Address** (e.g., `192.168.1.100`)

### Step 2: Configure Firewall

Allow incoming connections on both ports:

```powershell
# Run as Administrator
New-NetFirewallRule -DisplayName "JunoAgent Backend" -Direction Inbound -LocalPort 8765 -Protocol TCP -Action Allow
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow
```

Or manually:
- Windows Defender Firewall → Advanced Settings
- Inbound Rules → New Rule
- Port → TCP → 8765,5173 → Allow

### Step 3: Verify Configuration

Check `juno_core\config.py`:
```python
host: str = "0.0.0.0"  # ✓ Correct (accepts network connections)
```

### Step 4: Start Server

```batch
start_juno.bat
```

Wait 10-15 seconds for services to start.

### Step 5: Test Server

From your PC:
```powershell
Invoke-WebRequest http://localhost:8765/api/health
```

Should return: `{"status":"online"}`

From another PC:
```powershell
Invoke-WebRequest http://YOUR_SERVER_IP:8765/api/health
```

**✅ Server is now ready!**

---

## 📦 Create Client Package (2 Minutes)

### Step 1: Generate Package

```batch
create_client_package.bat
```

This creates: `JunoAgent_Client_Package.zip`

Output shows:
```
Package: JunoAgent_Client_Package.zip
Size: ~500 KB
Server IP: 192.168.1.100 (auto-detected)
```

### Step 2: Verify Package

Check that `JunoAgent_Client_Package.zip` exists in your folder.

**✅ Client package ready to distribute!**

---

## 👥 Client Installation (5 Minutes per PC)

### Step 1: Copy Package to Client PC

Transfer `JunoAgent_Client_Package.zip` via:
- USB drive
- Network share
- Email
- Cloud storage

### Step 2: Extract Package

Extract to: `C:\JunoAgent` (or any folder)

### Step 3: Configure Client

Edit `config.env`:

```ini
# Server connection
JUNO_SERVER_URL=http://192.168.1.100:8765

# Unique machine ID
JUNO_MACHINE_ID=SALES-DESK-01

# Operator name
JUNO_OPERATOR_NAME=John_Smith
```

**Important:**
- Use your actual server IP
- Give each PC a unique `JUNO_MACHINE_ID`
- Use underscore instead of spaces in names

### Step 4: Install Dependencies

Double-click: `setup_client.bat`

This installs Python dependencies (~2 minutes).

### Step 5: Test Connection

Double-click: `test_server_connection.bat`

Should show:
```
✓ Network connectivity OK
✓ Port 8765 is open
✓ Backend is responding
✓ Report endpoint is accessible
```

### Step 6: Start Shadow Agent

Double-click: `start_shadow_agent.bat`

A system tray icon appears: 🟢

**✅ Client is now recording and sending to server!**

---

## 🧪 Test Recording End-to-End

### On Client PC:

1. **Open any application** (Excel, ERP, web browser)
2. **Type some data** in a form
3. **Close or switch apps** (completes session)
4. **Check tray notification:** "Session Completed!"

### On Server PC:

1. **Open dashboard:** `http://localhost:5173`
2. **Navigate to:** Shadow Learning → Observations
3. **Look for:** Client machine ID in the list
4. **Click session:** View recorded actions

**✅ If you see the session, distribution is working!**

---

## 📊 Monitoring & Management

### View All Clients

Dashboard → Shadow Learning → **Machines**

Shows all connected workstations with:
- Machine ID
- Operator name
- Last seen
- Total sessions

### Review Recordings

Dashboard → Shadow Learning → **Observations**

Filter by:
- Machine ID
- Date range
- Workflow type

### Synthesize Policy

After collecting 3-5 sessions:

Dashboard → Shadow Learning → **Synthesize Policy**

Creates autonomous automation recipe.

---

## 🔧 Common Issues & Fixes

### Issue: Client Can't Connect

**Symptoms:**
- Sessions don't appear on server
- Test connection fails

**Fix:**
```powershell
# On client, test connectivity
Test-NetConnection -ComputerName 192.168.1.100 -Port 8765
```

If fails:
- ✓ Check server IP in `config.env`
- ✓ Verify server is running
- ✓ Check firewall on server
- ✓ Ensure same network

### Issue: Server Not Accessible

**Symptoms:**
- Dashboard won't load
- API health check fails

**Fix:**
```batch
# Restart server
start_juno.bat
```

Check:
- ✓ Port 8765 not used by another app
- ✓ Python dependencies installed
- ✓ No antivirus blocking

### Issue: Python Not Found

**Symptoms:**
- "Python not found" error

**Fix:**
- Download Python 3.9+ from https://python.org
- During install, check "Add Python to PATH"
- Restart PC

### Issue: Dependencies Won't Install

**Symptoms:**
- `setup_client.bat` fails

**Fix:**
```batch
# Manual install
.venv\Scripts\pip.exe install -r requirements_client.txt
```

If still fails:
- Check internet connection
- Disable antivirus temporarily
- Run as Administrator

---

## 📁 File Reference

### Server Files (Keep on your PC):

| File | Purpose |
|------|---------|
| `start_juno.bat` | Start full server |
| `create_client_package.bat` | Generate client package |
| `data\juno_database.sqlite` | All recordings stored here |
| `SERVER_SETUP.md` | Server setup guide |

### Client Files (In package):

| File | Purpose |
|------|---------|
| `start_shadow_agent.bat` | Start tray agent |
| `setup_client.bat` | Install dependencies |
| `config.env` | Configuration |
| `test_server_connection.bat` | Test connectivity |
| `requirements_client.txt` | Python dependencies |

---

## 🔐 Security Best Practices

### For Internal Network:
✅ No additional setup needed
✅ Firewall rules protect from external access

### For Production:
1. Use **VPN** for remote offices
2. Add **API key authentication**
3. Enable **HTTPS** with SSL certificate
4. Restrict firewall to **specific IPs only**

See `CLIENT_DEPLOYMENT_GUIDE.md` for details.

---

## 📈 Scaling Guidelines

| # Clients | Hardware | Notes |
|-----------|----------|-------|
| 1-5 | Your current PC | No changes needed |
| 5-20 | 8GB RAM, SSD | Current setup OK |
| 20-50 | 16GB RAM, dedicated PC | Consider PostgreSQL |
| 50+ | Server hardware | Load balancer, clustering |

---

## 📞 Support Checklist

Before asking for help, verify:

- [ ] Server running: `start_juno.bat`
- [ ] Firewall port 8765 open
- [ ] Client config.env has correct server IP
- [ ] Test connection script passes
- [ ] Both on same network
- [ ] Python 3.9+ installed on clients

---

## ✅ Deployment Checklist

### Server (Your PC):
- [ ] Found server IP address
- [ ] Opened firewall port 8765
- [ ] Verified `host: "0.0.0.0"` in config.py
- [ ] Started server with `start_juno.bat`
- [ ] Tested `/api/health` endpoint
- [ ] Created client package
- [ ] Dashboard accessible

### Each Client:
- [ ] Extracted package to folder
- [ ] Edited config.env with server IP
- [ ] Set unique JUNO_MACHINE_ID
- [ ] Set JUNO_OPERATOR_NAME
- [ ] Ran setup_client.bat
- [ ] Tested connection
- [ ] Started shadow agent
- [ ] Verified tray icon appears
- [ ] Performed test recording
- [ ] Session appears on server dashboard

---

## 🎉 Success Criteria

You know it's working when:

1. ✅ Server dashboard shows all connected machines
2. ✅ Client recordings appear in real-time
3. ✅ Each session has correct machine ID and operator
4. ✅ Tray agent shows notifications on clients
5. ✅ You can synthesize policies from collected sessions

---

## 📚 Additional Resources

- **Full Guide:** `CLIENT_DEPLOYMENT_GUIDE.md`
- **Server Setup:** `SERVER_SETUP.md`
- **Troubleshooting:** Check server logs in `data\logs\`

---

**That's it! You now have a distributed JunoAgent fleet recording human workflows across multiple workstations. 🚀**
