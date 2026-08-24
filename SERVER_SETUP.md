# JunoAgent 3.0 - Server Setup (Your PC)

## Quick Setup Steps

### 1. Find Your Server IP Address

```powershell
ipconfig
```

Look for **IPv4 Address** (e.g., `192.168.1.100`) - write this down!

### 2. Configure Firewall

Allow incoming connections on both backend (8765) and frontend (5173) ports:

```powershell
# Run as Administrator
New-NetFirewallRule -DisplayName "JunoAgent Backend" -Direction Inbound -LocalPort 8765 -Protocol TCP -Action Allow
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow
```

Or manually:
- Windows Defender Firewall → Advanced Settings
- Inbound Rules → New Rule
- Port → TCP → 8765,5173 → Allow the connection the connection

### 3. Verify Server Configuration

Check that `juno_core\config.py` has:

```python
host: str = "0.0.0.0"  # Accept from all network IPs
```

**NOT** `host: str = "127.0.0.1"` (localhost only)

### 4. Start Server

```batch
start_juno.bat
```

Server runs at:
- **Backend**: `http://YOUR_IP:8765`
- **Dashboard**: `http://YOUR_IP:5173`

### 5. Test Server Accessibility

From another PC on your network:

```powershell
Invoke-WebRequest http://YOUR_SERVER_IP:8765/api/health
```

Should return: `{"status":"online",...}`

### 6. Create Client Package

```batch
create_client_package.bat
```

This creates `JunoAgent_Client_Package.zip` with your server IP pre-configured.

### 7. Distribute to Users

1. Copy `JunoAgent_Client_Package.zip` to each user's PC
2. They extract and run `setup_client.bat`
3. They edit `config.env` with their name/machine ID
4. They run `start_shadow_agent.bat`

---

## Viewing Client Recordings

1. Open dashboard: `http://localhost:5173`
2. Navigate to: **Shadow Learning → Observations**
3. Filter by machine: Use the **Machines** dropdown
4. Review sessions: Click any session to view details

---

## Server Maintenance

### View All Connected Machines

Dashboard → Shadow Learning → Machines

Shows all clients that have sent recordings.

### Check Server Logs

```powershell
Get-Content data\logs\backend.log -Tail 50
```

### Restart Server

Close the cmd windows running backend and frontend, then:

```batch
start_juno.bat
```

### Backup Recordings

All data is in:
```
data\juno_database.sqlite    (All sessions, observations)
data\screenshots\            (Screenshots from all clients)
```

**Backup regularly!**

---

## Network Topology

### Same Office Network
✅ Direct connection works fine
- Clients: `http://192.168.1.100:8765`
- No additional setup needed

### Different Subnets / Remote Offices
⚠️ Requires VPN or port forwarding
- Set up company VPN
- Or use cloud server instead

### Home Network (Testing)
✅ Works if on same WiFi
- Find server IP: `ipconfig`
- Clients use local IP: `192.168.x.x`

---

## Security Considerations

### For Production Use

1. **Use HTTPS** (not HTTP)
   - Set up reverse proxy with SSL certificate
   - Use nginx or IIS

2. **Add Authentication**
   - API key validation
   - User login system

3. **Use VPN**
   - Tunnel all traffic through company VPN
   - Don't expose port 8765 to internet

4. **Firewall Rules**
   - Only allow specific client IPs
   - Block all external IPs

### Basic Protection (Add API Key)

Edit `juno_core\main.py`:

```python
import os
from fastapi import Header, HTTPException

API_KEY = os.getenv("JUNO_API_KEY", "change-this-secret-key")

@app.post("/api/shadow/report-session")
async def report_shadow_session(
    req: Dict[str, Any],
    x_api_key: str = Header(None)
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    # ... rest of code
```

Set on server:
```powershell
setx JUNO_API_KEY "your-secret-key-here"
```

Set on each client `config.env`:
```ini
JUNO_API_KEY=your-secret-key-here
```

---

## Troubleshooting

### Clients Can't Connect

**Check 1: Server Running?**
```powershell
Get-NetTCPConnection -LocalPort 8765
```
Should show a LISTENING connection.

**Check 2: Firewall Allows Port?**
```powershell
Get-NetFirewallRule -DisplayName "JunoAgent*"
```

**Check 3: Server IP Correct?**
```powershell
ipconfig
```
Verify your IP hasn't changed (DHCP).

**Check 4: Test from Client**
```powershell
Test-NetConnection -ComputerName YOUR_SERVER_IP -Port 8765
```

### Recordings Not Appearing

**Check Dashboard:**
- Shadow Learning → Observations
- Check "All Machines" dropdown
- Look for client machine ID

**Check Server Logs:**
```powershell
Select-String "report-session" data\logs\backend.log | Select-Object -Last 10
```

**Check Client Config:**
- Open client's `config.env`
- Verify `JUNO_SERVER_URL` is correct

---

## Performance Tips

### For Many Clients (10+)

1. **Use SSD** for `data\` directory
2. **Increase RAM** (8GB minimum, 16GB recommended)
3. **Consider PostgreSQL** instead of SQLite:
   - Edit `juno_core\config.py`
   - Change database connection string
4. **Regular cleanup**:
   - Archive old sessions monthly
   - Keep only recent 30 days active

### Database Maintenance

```powershell
# Vacuum SQLite database (compress)
sqlite3 data\juno_database.sqlite "VACUUM;"

# Backup database
Copy-Item data\juno_database.sqlite data\juno_database_backup_$(Get-Date -Format 'yyyyMMdd').sqlite
```

---

## Monitoring Dashboard

Access real-time stats at:

```
http://localhost:5173
```

Shows:
- ✅ Active clients
- 📊 Total sessions recorded
- 🤖 AI model status
- 💾 Storage usage
- 🔄 Recent activity

---

## Next Steps

✅ Server is now ready to receive recordings from clients
✅ Create client package: `create_client_package.bat`
✅ Distribute to users
✅ Monitor dashboard for incoming sessions
