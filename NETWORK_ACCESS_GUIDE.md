# JunoAgent 3.0 - Network Access Configuration

## Port Overview

JunoAgent uses **two ports** for different purposes:

| Port | Service | Purpose | Who Needs Access |
|------|---------|---------|------------------|
| **8765** | Backend API | Client shadow agents send recordings | ✅ All client PCs |
| **5173** | Frontend Dashboard | Web UI to view/manage sessions | ⚠️ Managers only (optional for clients) |

---

## Quick Setup

### 1. Find Your Server IP

```powershell
ipconfig
```

Look for **IPv4 Address** (e.g., `192.168.1.100`)

### 2. Open Firewall Ports

**Easy way - Run as Administrator:**
```batch
open_firewall_ports.bat
```

**Or manually:**
```powershell
# Run as Administrator
New-NetFirewallRule -DisplayName "JunoAgent Backend" -Direction Inbound -LocalPort 8765 -Protocol TCP -Action Allow
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow
```

### 3. Update Vite Configuration

**Already done!** The `juno_app/vite.config.ts` now has:
```typescript
server: {
  host: '0.0.0.0',  // Expose to network
  port: 5173
}
```

### 4. Restart Server

```batch
# Stop current server (close cmd windows)
# Then restart
start_juno.bat
```

You should now see:
```
➜  Local:   http://localhost:5173/
➜  Network: http://192.168.1.100:5173/  ← Now visible!
```

---

## Access URLs

### On Server PC (You):
- Backend API: `http://localhost:8765`
- Dashboard: `http://localhost:5173`

### From Client PCs (Users):
- Backend API: `http://192.168.1.100:8765` (for shadow agent)
- Dashboard: `http://192.168.1.100:5173` (optional viewing)

### From Manager PC (Review Only):
- Dashboard: `http://192.168.1.100:5173`

---

## Client Configuration

### What Clients NEED:

**Minimum (Shadow Agent Only):**
```ini
# config.env
JUNO_SERVER_URL=http://192.168.1.100:8765  ← Port 8765 only
```

Clients will:
- ✅ Record actions
- ✅ Send to server
- ❌ Won't access dashboard (not needed for recording)

### What Clients CAN ACCESS (Optional):

If you want clients to view their own recordings:
- Give them: `http://192.168.1.100:5173`
- They can open in browser
- View their sessions, review data

---

## Security Configurations

### Configuration 1: Open Access (Development/Small Team)

**Firewall:**
- Port 8765: Open to all local network
- Port 5173: Open to all local network

**Best for:** 5-10 people, same office, trusted network

### Configuration 2: Restricted Dashboard (Production)

**Firewall:**
- Port 8765: Open to all client IPs (required)
- Port 5173: Restrict to specific manager IPs

```powershell
# Backend - Allow all local network
New-NetFirewallRule -DisplayName "JunoAgent Backend" -Direction Inbound -LocalPort 8765 -Protocol TCP -Action Allow

# Dashboard - Restrict to manager PC only
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -RemoteAddress 192.168.1.50 -Action Allow
```

**Best for:** 10+ users, want centralized control

### Configuration 3: Server-Only Dashboard (High Security)

**Firewall:**
- Port 8765: Open to client network
- Port 5173: **Block external** (localhost only)

```powershell
# Backend - Allow clients
New-NetFirewallRule -DisplayName "JunoAgent Backend" -Direction Inbound -LocalPort 8765 -Protocol TCP -Action Allow

# Dashboard - No firewall rule (localhost only)
# Managers use Remote Desktop to server PC to view dashboard
```

**Best for:** Sensitive data, compliance requirements

---

## Testing Access

### Test from Server:

```powershell
# Backend
Invoke-WebRequest http://localhost:8765/api/health

# Dashboard
Start-Process http://localhost:5173
```

### Test from Client PC:

```powershell
# Backend (must work for shadow agent)
Invoke-WebRequest http://192.168.1.100:8765/api/health

# Dashboard (optional)
Start-Process http://192.168.1.100:5173
```

### Test Connectivity:

```powershell
# From client, test both ports
Test-NetConnection -ComputerName 192.168.1.100 -Port 8765
Test-NetConnection -ComputerName 192.168.1.100 -Port 5173
```

---

## Troubleshooting

### "Network: use --host to expose"

**Problem:** Vite not exposing to network

**Solution:** Already fixed in `vite.config.ts`:
```typescript
server: {
  host: '0.0.0.0',  // ✓ This line enables network access
}
```

Restart frontend:
```batch
cd juno_app
npm run dev
```

### Dashboard Shows "Network: use --host"

Means it's **working correctly** but showing help text.

The actual URL is still `http://localhost:5173`

To access from network: `http://YOUR_IP:5173`

### Port 5173 Blocked

**Check firewall:**
```powershell
Get-NetFirewallRule -DisplayName "*Juno*" | Format-List DisplayName,Enabled,Action
```

**Manually allow:**
```powershell
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow
```

### Cannot Access from Other PC

**Check these:**

1. **Server IP correct?**
   ```powershell
   ipconfig | findstr IPv4
   ```

2. **Firewall rules exist?**
   ```powershell
   Get-NetFirewallRule | Where-Object DisplayName -like "*Juno*"
   ```

3. **Services running?**
   ```powershell
   Get-NetTCPConnection -LocalPort 8765,5173
   ```

4. **Same network?**
   - Both PCs on same WiFi/LAN?
   - Check subnet masks match

5. **Windows Firewall on?**
   ```powershell
   Get-NetFirewallProfile | Select Name,Enabled
   ```

---

## Network Topology Examples

### Same Office Network
```
Router (192.168.1.1)
  ├── Server PC: 192.168.1.100
  ├── Client 1:  192.168.1.101
  ├── Client 2:  192.168.1.102
  └── Manager:   192.168.1.50
```

**Config:**
- Clients: `JUNO_SERVER_URL=http://192.168.1.100:8765`
- Manager: Opens `http://192.168.1.100:5173` in browser

### Multiple Subnets (VPN Required)
```
HQ Office (192.168.1.x)
  └── Server PC: 192.168.1.100

Branch Office (192.168.2.x) → VPN tunnel → HQ
  └── Client PC: 192.168.2.50
```

**Config:**
- VPN connects subnets
- Client: `JUNO_SERVER_URL=http://192.168.1.100:8765`
- Works over VPN

### Cloud Hosting (Advanced)
```
Cloud Server (public IP: 203.0.113.50)
  ├── Reverse Proxy (nginx) → Port 443 (HTTPS)
  │   ├── /api → Backend :8765
  │   └── /    → Frontend :5173
  └── Firewall: Only 443 open
```

**Config:**
- Clients: `JUNO_SERVER_URL=https://juno.company.com/api`
- Dashboard: `https://juno.company.com`

---

## Production Deployment Recommendations

### Small Team (5-20 users)
- ✅ Current setup works great
- ✅ Keep server on local network
- ✅ Open both ports 8765 and 5173
- ⚠️ Regular backups of `data/` folder

### Medium Team (20-100 users)
- ✅ Dedicated server PC or VM
- ✅ VPN for remote offices
- ✅ Restrict port 5173 to managers
- ✅ Consider PostgreSQL instead of SQLite
- ⚠️ Daily automated backups

### Large Enterprise (100+ users)
- ✅ Linux server with Docker
- ✅ Load balancer for multiple instances
- ✅ HTTPS with SSL certificates
- ✅ Central authentication (LDAP/AD)
- ✅ Distributed database cluster
- ⚠️ Real-time replication & disaster recovery

---

## Quick Reference

| Task | Command/Action |
|------|----------------|
| Find server IP | `ipconfig` |
| Open firewall | Run `open_firewall_ports.bat` as Admin |
| Check if ports open | `Get-NetTCPConnection -LocalPort 8765,5173` |
| Test from client | `Test-NetConnection -ComputerName SERVER_IP -Port 8765` |
| Access dashboard | `http://SERVER_IP:5173` |
| Client config | `JUNO_SERVER_URL=http://SERVER_IP:8765` |

---

## Summary

**Port 8765 (Backend API):**
- ✅ **Must** be accessible to all client PCs
- Required for shadow agents to send recordings
- Open firewall for this port

**Port 5173 (Dashboard):**
- ⚠️ Optional for clients
- Useful for managers/reviewers
- Can be restricted or blocked if not needed

**Both ports are already configured correctly after following setup!** 🎉
