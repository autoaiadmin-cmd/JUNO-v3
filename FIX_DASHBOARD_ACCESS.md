# Fix Dashboard Network Access

## Problem
Dashboard works on server PC (`http://localhost:5173`) but **not accessible from other PCs** using server IP.

---

## Root Causes

This happens when:
1. ❌ Vite is bound to `127.0.0.1` (localhost only) instead of `0.0.0.0` (all interfaces)
2. ❌ Windows Firewall is blocking port 5173
3. ❌ Frontend wasn't restarted after config change
4. ❌ Different network/subnet (not on same LAN)

---

## Quick Fix (5 Minutes)

### Step 1: Stop All Services

Close **both** cmd windows:
- "Juno Backend"
- "Juno Frontend UI"

Or run:
```batch
taskkill /FI "WindowTitle eq Juno*" /F
```

### Step 2: Run Fix Script

**Right-click → Run as Administrator:**
```batch
fix_network_access.bat
```

This will:
- ✓ Add firewall rules for ports 8765 and 5173
- ✓ Verify vite.config.ts has `host: '0.0.0.0'`
- ✓ Show your server IP

### Step 3: Start Server

```batch
start_juno.bat
```

Wait 15-20 seconds for both services to start.

### Step 4: Verify on Server PC

Open browser:
```
http://localhost:5173
```

Should load the dashboard ✓

### Step 5: Test from Another PC

On a **different PC on same network**, run:
```batch
test_from_client.bat
```

Or manually test:
```
http://YOUR_SERVER_IP:5173
```

---

## Manual Troubleshooting

### Check 1: Is Vite Bound to Correct Interface?

```powershell
Get-NetTCPConnection -LocalPort 5173 | Select LocalAddress,State
```

**Good output:**
```
LocalAddress   State
------------   -----
0.0.0.0        Listen    ← Bound to all interfaces ✓
```

**Bad output:**
```
LocalAddress   State
------------   -----
127.0.0.1      Listen    ← Bound to localhost only ✗
```

**Fix if bad:**
1. Verify `juno_app\vite.config.ts` has `host: '0.0.0.0'`
2. Close frontend window
3. Restart `start_juno.bat`

### Check 2: Is Firewall Blocking Port 5173?

```powershell
Get-NetFirewallRule -DisplayName "*Juno*" | Format-Table DisplayName,Enabled,Action
```

**Good output:**
```
DisplayName                      Enabled  Action
-----------                      -------  ------
JunoAgent Backend API            True     Allow
JunoAgent Frontend Dashboard     True     Allow
```

**Fix if missing:**
```powershell
# Run as Administrator
New-NetFirewallRule -DisplayName "JunoAgent Frontend Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow
```

### Check 3: Can Other PC Reach Port?

**From client PC:**
```powershell
Test-NetConnection -ComputerName 192.168.1.100 -Port 5173
```

**Good output:**
```
TcpTestSucceeded : True    ← Port is reachable ✓
```

**Bad output:**
```
TcpTestSucceeded : False   ← Port blocked or service not listening ✗
```

### Check 4: Is Frontend Even Running?

```powershell
Get-Process node | Where-Object {$_.MainWindowTitle -like "*Vite*"}
```

If nothing shows, frontend isn't running.

**Fix:**
```batch
cd juno_app
npm run dev
```

---

## Common Scenarios

### Scenario 1: Works Locally, Not on Network

**Symptom:**
- ✓ `http://localhost:5173` works
- ✗ `http://192.168.1.100:5173` doesn't work (from other PC)

**Cause:** Vite bound to localhost only

**Fix:**
1. Edit `juno_app\vite.config.ts`:
   ```typescript
   server: {
     host: '0.0.0.0',  // Add this line
     port: 5173
   }
   ```
2. Restart frontend

### Scenario 2: Connection Refused

**Symptom:**
- Error: "Connection refused" when accessing from other PC

**Causes:**
- Port 5173 blocked by firewall
- Service not running
- Bound to wrong interface

**Fix:**
```batch
# 1. Open firewall
open_firewall_ports.bat (as Admin)

# 2. Verify service running
Get-NetTCPConnection -LocalPort 5173

# 3. Restart with correct config
start_juno.bat
```

### Scenario 3: Connection Timeout

**Symptom:**
- Request times out (no response)

**Causes:**
- Not on same network
- Router blocking traffic
- Wrong IP address

**Fix:**
1. Verify both PCs on same network:
   ```powershell
   ipconfig | findstr IPv4
   ```
   Should have similar IPs (e.g., 192.168.1.x)

2. Verify server IP is correct

3. Try pinging:
   ```powershell
   ping 192.168.1.100
   ```

### Scenario 4: Works, Then Stops Working

**Symptom:**
- Worked before, now doesn't

**Causes:**
- Server IP changed (DHCP)
- Firewall rules removed
- Service crashed

**Fix:**
```batch
# Check server IP (may have changed)
ipconfig

# Restart services
start_juno.bat

# Re-add firewall rules
open_firewall_ports.bat
```

---

## Verification Checklist

Run through this checklist:

### On Server PC:

- [ ] `juno_app\vite.config.ts` has `host: '0.0.0.0'`
- [ ] Frontend restarted after config change
- [ ] Port 5173 listening: `Get-NetTCPConnection -LocalPort 5173`
- [ ] Bound to `0.0.0.0` not `127.0.0.1`
- [ ] Firewall rule exists: `Get-NetFirewallRule -DisplayName "*Dashboard*"`
- [ ] Dashboard loads locally: `http://localhost:5173`
- [ ] Know server IP: `ipconfig | findstr IPv4`

### On Client PC:

- [ ] Can ping server: `ping SERVER_IP`
- [ ] Port 5173 reachable: `Test-NetConnection -ComputerName SERVER_IP -Port 5173`
- [ ] Dashboard URL correct: `http://SERVER_IP:5173`
- [ ] On same network as server
- [ ] No proxy interfering with connection

---

## Advanced Diagnostics

### Full Network Test

**On Server:**
```batch
diagnose_network.bat
```

Checks:
- Services running
- Ports listening
- Firewall rules
- Network binding
- Local access

**On Client:**
```batch
test_from_client.bat
```

Tests:
- Ping server
- Port 8765 access
- Port 5173 access
- API health
- Dashboard access

### Check Vite Dev Server Output

When you run `npm run dev`, you should see:

**Good (accessible):**
```
➜  Local:   http://localhost:5173/
➜  Network: http://192.168.1.100:5173/  ← Shows your actual IP
```

**Bad (localhost only):**
```
➜  Local:   http://localhost:5173/
➜  Network: use --host to expose  ← NOT showing network URL
```

If bad, add `host: '0.0.0.0'` to vite.config.ts and restart.

---

## Alternative: Use npm Command Directly

If vite.config.ts changes don't work, force it via command:

```batch
cd juno_app
npm run dev -- --host 0.0.0.0
```

This overrides config and binds to all interfaces.

---

## Still Not Working?

### Last Resort Checks:

1. **Antivirus blocking?**
   - Temporarily disable and test
   - Add exception for ports 8765 and 5173

2. **Corporate network restrictions?**
   - Some networks block non-standard ports
   - IT may need to allow ports

3. **VPN interference?**
   - Disconnect VPN and test
   - VPN may route traffic differently

4. **Different subnets?**
   - Server: 192.168.1.x
   - Client: 192.168.2.x ← Different subnet
   - Need router config or VPN

5. **Double-check IP:**
   ```powershell
   # Get all network adapters
   Get-NetIPAddress -AddressFamily IPv4
   ```
   Use the IP of your active network adapter

---

## Success Criteria

✅ You know it's working when:

1. `http://localhost:5173` loads on server PC
2. `http://SERVER_IP:5173` loads on client PC
3. Both show the same JunoAgent dashboard
4. No firewall prompts or connection errors

---

## Quick Reference

| Issue | Fix |
|-------|-----|
| Localhost only | Add `host: '0.0.0.0'` to vite.config.ts |
| Connection refused | Open firewall port 5173 |
| Not restarted | Close frontend, run start_juno.bat |
| Wrong IP | Run `ipconfig` to get correct IP |
| Timeout | Check same network, ping test |

---

## Support Commands

```powershell
# Get server IP
ipconfig | findstr IPv4

# Check if port listening
Get-NetTCPConnection -LocalPort 5173

# Test from client
Test-NetConnection -ComputerName SERVER_IP -Port 5173

# Open firewall (as Admin)
New-NetFirewallRule -DisplayName "JunoAgent Dashboard" -Direction Inbound -LocalPort 5173 -Protocol TCP -Action Allow

# Force Vite to bind to all interfaces
npm run dev -- --host 0.0.0.0
```
