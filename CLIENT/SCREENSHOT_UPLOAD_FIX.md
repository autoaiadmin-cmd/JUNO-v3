# Screenshot Upload Fix

## Problem Description

When users performed actions on the client-side Shadow Agent, the session data was being saved to the local database, but the screenshot files were not being uploaded to the server dashboard. This caused the server dashboard to show session metadata without the corresponding screenshots.

## Root Causes

### 1. Missing Path Import
The `Path` class from `pathlib` was not imported in the client-side `shadow_learner.py` file, causing errors when trying to resolve screenshot file paths.

### 2. Incorrect Path Resolution
The screenshot path resolution logic had a bug:

**Buggy Code:**
```python
local_file = SCREENSHOTS_DIR.parent.parent / rel  # BASE_DIR / rel
```

This went too far up the directory tree and looked in the wrong location:
- `SCREENSHOTS_DIR` = `BASE_DIR / "data" / "screenshots"`
- `SCREENSHOTS_DIR.parent.parent` = `BASE_DIR`
- Result: Looking for `BASE_DIR / "screenshots/sessions/..."` (WRONG)

**Fixed Code:**
```python
local_file = SCREENSHOTS_DIR.parent / rel  # DATA_DIR / rel
```

Now it correctly resolves to:
- `SCREENSHOTS_DIR.parent` = `DATA_DIR`
- Result: Looking for `DATA_DIR / "screenshots/sessions/..."` (CORRECT)

## Files Modified

1. **CLIENT/juno_core/shadow/shadow_learner.py**
   - Added `from pathlib import Path` import
   - Fixed path resolution from `SCREENSHOTS_DIR.parent.parent` to `SCREENSHOTS_DIR.parent`
   - Improved fallback path resolution logic

2. **juno_core/shadow/shadow_learner.py** (Server)
   - Applied the same fixes for consistency

## Testing the Fix

### For Existing Sessions (Upload Missing Screenshots)

If you have existing sessions that were recorded but screenshots weren't uploaded:

1. Make sure your server is running
2. Navigate to the CLIENT folder
3. Run the upload script:
   ```
   upload_missing_screenshots.bat
   ```
   Or manually:
   ```
   python upload_missing_screenshots.py
   ```

This will:
- Connect to your configured server
- Find all session folders with screenshots
- Upload all screenshots to the server
- Display progress and results

### For New Sessions

After the fix is applied:

1. Restart the Shadow Agent client
2. Perform a new test transaction
3. Complete the session (click Save or press Ctrl+S)
4. Check the server dashboard - you should now see both:
   - Session metadata (machine ID, operator, actions count)
   - Screenshot thumbnails for each step

## Configuration Requirements

For screenshot uploads to work, ensure your `config.env` has:

```env
JUNO_SERVER_URL=http://YOUR_SERVER_IP:8765
JUNO_MACHINE_ID=YOUR_MACHINE_ID
JUNO_OPERATOR_NAME=Your_Name
```

**Important:** The `JUNO_SERVER_URL` must NOT be:
- Empty
- `http://127.0.0.1:8765`
- `http://localhost:8765`

It must point to your actual server IP address.

## Verification Checklist

- [ ] Client `shadow_learner.py` has `from pathlib import Path` import
- [ ] Path resolution uses `SCREENSHOTS_DIR.parent` (not `.parent.parent`)
- [ ] `config.env` has valid server URL (not localhost)
- [ ] Server is running and accessible from client
- [ ] Firewall allows port 8765 traffic
- [ ] After recording a session, screenshots appear on server dashboard

## Troubleshooting

### Screenshots still not uploading?

1. **Check server connectivity:**
   ```bash
   ping YOUR_SERVER_IP
   ```

2. **Check server logs** for upload errors:
   ```
   Look in data/logs/ folder on server
   ```

3. **Check client logs** for details:
   ```python
   # In shadow_learner.py, set logging level to DEBUG
   logger.setLevel(logging.DEBUG)
   ```

4. **Verify screenshot files exist locally:**
   ```
   CLIENT/data/screenshots/sessions/session_XXXXXXX/
   ```

5. **Check network/firewall:**
   - Ensure port 8765 is open
   - Server must accept connections from client IP
   - No proxy blocking the connection

### Server not receiving uploads?

1. Check server endpoint is running:
   ```
   http://YOUR_SERVER_IP:8765/health
   ```

2. Check server has upload endpoint:
   ```
   POST http://YOUR_SERVER_IP:8765/api/shadow/upload-screenshot
   ```

3. Check server disk space for saving files

## Future Prevention

When creating new client packages:
1. Always use the updated `create_client_package.bat`
2. Include the `upload_missing_screenshots` utility
3. Test screenshot upload on a sample client before distribution

## Support

If issues persist:
1. Check client local database has session data
2. Check client screenshots exist in local folder
3. Check server database has session metadata
4. Check server screenshots folder for uploaded files
5. Review logs on both client and server for error messages
