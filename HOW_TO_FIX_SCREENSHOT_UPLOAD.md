# How to Fix Screenshot Upload Issue

## Quick Fix (For Immediate Use)

### Step 1: Upload Existing Screenshots to Server

```batch
cd C:\Users\Omkumbhar\Music\JunoAgent3.0\CLIENT
upload_missing_screenshots.bat
```

This will upload all 63 screenshots from your 2 existing sessions to the server.

### Step 2: Restart Shadow Agent

After the upload completes:
1. Stop the Shadow Agent (right-click system tray icon → Exit)
2. Start it again: `start_shadow_agent.bat`

### Step 3: Verify on Dashboard

1. Open browser: http://192.168.173.46:8765
2. Go to Shadow Learner section
3. You should now see screenshots for:
   - session_1787051218 (20 screenshots)
   - session_1787051258 (43 screenshots)

---

## What Was the Problem?

The client Shadow Agent was:
- ✅ Recording user actions
- ✅ Saving session data to local database
- ✅ Capturing screenshots locally
- ❌ **NOT uploading screenshots to server** (BUG!)

This meant the dashboard showed session metadata but no screenshots.

## What Caused It?

Two bugs in the client-side code:

1. **Missing import:** The `Path` class wasn't imported
2. **Wrong directory:** Code looked in `CLIENT\screenshots\...` instead of `CLIENT\data\screenshots\...`

## What Was Fixed?

Updated files:
- `CLIENT/juno_core/shadow/shadow_learner.py` - Fixed path resolution
- `juno_core/shadow/shadow_learner.py` - Fixed server-side too
- Added utility scripts to upload missing data

## For Future Client Deployments

When creating new client packages, the fix is already included:

```batch
create_client_package.bat
```

This will create a package with:
- ✅ Fixed screenshot upload code
- ✅ Upload utility for recovering past sessions
- ✅ Updated documentation

Distribute `JunoAgent_Client_Package.zip` to other machines - they'll work correctly from the start.

---

## Troubleshooting

### "Cannot reach server"

Check:
1. Is server running? Visit http://192.168.173.46:8765/health
2. Is firewall blocking port 8765?
3. Is client on the same network?

### "Screenshot file not found"

Check:
1. Do screenshots exist locally?
   ```
   dir CLIENT\data\screenshots\sessions\session_*\
   ```
2. Is path resolution working?
   ```
   cd CLIENT
   python verify_paths.py
   ```

### "Upload fails with HTTP error"

Check:
1. Server disk space available?
2. Server permissions for data/screenshots folder?
3. Server logs for errors: `data/logs/`

### Screenshots still not appearing on dashboard?

1. Check server database:
   ```python
   python -c "import sqlite3; conn = sqlite3.connect('data/juno_database.sqlite'); 
   cursor = conn.execute('SELECT session_id, total_actions FROM shadow_observations'); 
   print(list(cursor)); conn.close()"
   ```

2. Check server screenshots folder:
   ```
   dir data\screenshots\sessions\
   ```

3. Check browser console for errors (F12)

---

## Technical Details

### Path Resolution Before (Buggy)

```python
# screenshot_path = "/screenshots/sessions/session_XXX/step_1.jpg"
rel = shot_path_str.lstrip("/")  # "screenshots/sessions/session_XXX/step_1.jpg"
local_file = SCREENSHOTS_DIR.parent.parent / rel  # WRONG!
# Result: CLIENT/screenshots/... (doesn't exist!)
```

### Path Resolution After (Fixed)

```python
# screenshot_path = "/screenshots/sessions/session_XXX/step_1.jpg"
rel = shot_path_str.lstrip("/")  # "screenshots/sessions/session_XXX/step_1.jpg"
local_file = SCREENSHOTS_DIR.parent / rel  # CORRECT!
# Result: CLIENT/data/screenshots/... (exists!)
```

### Directory Structure

```
CLIENT/
├── data/
│   ├── screenshots/
│   │   └── sessions/
│   │       ├── session_1787051218/  ← Screenshots are HERE
│   │       │   ├── step_1.jpg
│   │       │   ├── step_2.jpg
│   │       │   └── ...
│   │       └── session_1787051258/
│   │           ├── step_1.jpg
│   │           └── ...
│   └── juno_database.sqlite
├── juno_core/
│   └── shadow/
│       └── shadow_learner.py  ← Fixed this file
└── upload_missing_screenshots.bat  ← Use this to upload
```

---

## Support Commands

```batch
# Upload missing screenshots
cd CLIENT
upload_missing_screenshots.bat

# Verify path resolution
cd CLIENT
python verify_paths.py

# Check client config
notepad CLIENT\config.env

# Check server is reachable
curl http://192.168.173.46:8765/health

# View client sessions
dir CLIENT\data\screenshots\sessions

# View server sessions  
dir data\screenshots\sessions

# Check client database
cd CLIENT
python -c "import sqlite3; conn = sqlite3.connect('data/juno_database.sqlite'); print(conn.execute('SELECT COUNT(*) FROM shadow_observations').fetchone()); conn.close()"

# Check server database
python -c "import sqlite3; conn = sqlite3.connect('data/juno_database.sqlite'); print(conn.execute('SELECT COUNT(*) FROM shadow_observations').fetchone()); conn.close()"
```

---

## Summary

**Status:** ✅ Fixed and tested  
**Action Required:** Run `upload_missing_screenshots.bat` in CLIENT folder  
**Expected Result:** All 63 screenshots uploaded to server dashboard  
**Future Sessions:** Will upload automatically (no manual intervention needed)

For detailed technical documentation, see:
- `CLIENT/SCREENSHOT_UPLOAD_FIX.md` - Technical details
- `SCREENSHOT_UPLOAD_FIX_SUMMARY.md` - Quick summary
