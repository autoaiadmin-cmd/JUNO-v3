# Client Tray App Server URL Fix - Bugfix Design

## Overview

The CLIENT tray app (`tray_app.py`) contains hardcoded localhost URLs (`http://localhost:5173` and `http://127.0.0.1:8765`) that prevent it from connecting to the correct central server when deployed to remote client machines. This causes connection failures when users attempt operations like uploading PDFs for autonomous ERP entry. The fix involves replacing these hardcoded URLs with dynamic configuration values from `settings.central_server_url`, following the existing pattern already implemented in `shadow_learner.py`.

**Impact:** When deployed to remote client machines, the tray app fails to connect to the central server, resulting in `[WinError 10061] No connection could be made because the target machine actively refused it` errors.

**Fix Strategy:** Replace all hardcoded localhost URLs with `settings.central_server_url` for backend API calls. For frontend URLs, derive the frontend URL from the backend URL by changing the port (8765 → 5173).

## Glossary

- **Bug_Condition (C)**: The condition that triggers the bug - when the tray app attempts to connect to a server using hardcoded localhost URLs instead of the configured server URL
- **Property (P)**: The desired behavior - tray app should connect to the server URL specified in `settings.central_server_url` (from `config.env`)
- **Preservation**: Existing tray app functionality (menu actions, notifications, event handling) that must remain unchanged by the fix
- **`tray_app.py`**: The Windows system tray application in `CLIENT/juno_core/shadow/tray_app.py` that provides the desktop UI for Shadow Learner operations
- **`settings.central_server_url`**: The configuration property loaded from `config.env` file's `JUNO_SERVER_URL` environment variable, containing the central server's base URL
- **Frontend URL**: The React/Vue development server URL (port 5173) for the JunoAgent Control Center web interface
- **Backend API URL**: The FastAPI server URL (port 8765) for API endpoints like `/api/shadow/upload-and-execute`

## Bug Details

### Bug Condition

The bug manifests when a user on a remote client machine attempts to use tray app features that require server communication (uploading PDFs, opening the control center, synthesizing policies). The tray app uses hardcoded localhost URLs instead of reading the configured server URL from `settings.central_server_url`, causing connection failures to the actual remote server.

**Formal Specification:**
```
FUNCTION isBugCondition(input)
  INPUT: input of type TrayAppAction (menu click, file upload, etc.)
  OUTPUT: boolean
  
  RETURN input.action IN ['open_studio', 'open_shadow_hub', 'upload_and_execute', 'synthesize_policy']
         AND settings.central_server_url IS_NOT 'localhost' OR '127.0.0.1'
         AND tray_app uses hardcoded localhost URL for server connection
         AND connection_attempt FAILS with WinError 10061
END FUNCTION
```

### Examples

**Example 1: PDF Upload Failure**
- **Trigger:** User clicks "Upload Document & Run Entry..." from tray menu
- **Current Behavior:** Attempts to POST to `http://127.0.0.1:8765/api/shadow/upload-and-execute`
- **Actual Server:** `http://192.168.173.46:8765` (from config.env)
- **Result:** Connection refused error: `[WinError 10061] No connection could be made because the target machine actively refused it`
- **Expected Behavior:** Should POST to `http://192.168.173.46:8765/api/shadow/upload-and-execute` using `settings.central_server_url`

**Example 2: Control Center Launch Failure**
- **Trigger:** User clicks "Open JunoAgent Control Center" from tray menu
- **Current Behavior:** Opens `http://localhost:5173` in browser
- **Actual Server:** Frontend at `http://192.168.173.46:5173`
- **Result:** Browser shows "can't reach this page" or localhost connection error
- **Expected Behavior:** Should open `http://192.168.173.46:5173` derived from `settings.central_server_url`

**Example 3: Shadow Hub Launch Failure**
- **Trigger:** User clicks "Open Shadow Learning Studio" from tray menu
- **Current Behavior:** Opens `http://localhost:5173`
- **Actual Server:** Frontend at `http://192.168.173.46:5173`
- **Result:** Browser shows connection error
- **Expected Behavior:** Should open `http://192.168.173.46:5173`

**Example 4: Policy Synthesis Navigation Failure**
- **Trigger:** User clicks "Synthesize Autonomous Policy" from tray menu
- **Current Behavior:** Opens `http://localhost:5173` before triggering synthesis
- **Actual Server:** Frontend at `http://192.168.173.46:5173`
- **Result:** Browser connection error, though background synthesis may still work
- **Expected Behavior:** Should open `http://192.168.173.46:5173`

**Edge Case: Localhost Development**
- **Trigger:** Developer running on local machine with `JUNO_SERVER_URL=http://127.0.0.1:8765`
- **Current Behavior:** Works correctly because hardcoded localhost matches actual server
- **Expected Behavior:** Should continue working correctly using `settings.central_server_url`

## Expected Behavior

### Preservation Requirements

**Unchanged Behaviors:**
- All tray menu items and their structure must continue to work exactly as before
- Desktop notifications must continue to display correctly with the same messages
- Tray icon appearance and state changes (active/paused) must remain unchanged
- Background Shadow Learner daemon operations must continue unaffected
- Recording mode switching and status display must work identically
- Event handling callbacks and broadcast functionality must remain unchanged
- All keyboard shortcuts and user interactions must work the same way

**Scope:**
All tray app functionality that does NOT involve connecting to the server should be completely unaffected by this fix. This includes:
- Tray icon rendering and status updates
- Menu building and dynamic menu item updates
- Desktop notification system
- Shadow Learner daemon start/stop/pause controls
- Recording mode selection and configuration
- Local event callbacks and threading operations
- Tray app lifecycle (startup, shutdown, exit)

## Hypothesized Root Cause

Based on the bug description and code analysis, the most likely issues are:

1. **Copy-Paste Development Pattern**: The tray_app.py was likely created by copying from a template or earlier version that used hardcoded localhost URLs for local development, and these were never updated to use the configuration system.

2. **Missing Configuration Import Pattern**: The developer may not have been aware that `shadow_learner.py` already implements the correct pattern using `getattr(settings, 'central_server_url', '')`, or this pattern was added later to shadow_learner.py but not propagated to tray_app.py.

3. **Two Different URL Types**: The code needs both backend API URLs (port 8765) and frontend URLs (port 5173), and there may have been uncertainty about how to derive the frontend URL from the backend configuration, leading to hardcoding as a shortcut.

4. **Development vs Deployment Oversight**: During local development, the hardcoded localhost URLs work perfectly, masking the deployment issue. The bug only manifests when deployed to remote client machines, which may not have been tested during initial development.

## Correctness Properties

Property 1: Bug Condition - Server Connection Uses Configured URL

_For any_ tray app action that requires server communication (opening control center, uploading PDFs, synthesizing policies), the fixed tray_app SHALL use `settings.central_server_url` from the config.env file to construct server URLs, and SHALL successfully connect to the configured remote server instead of failing with connection refused errors.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4**

Property 2: Preservation - Non-Server Actions Unchanged

_For any_ tray app action that does NOT require server communication (tray icon rendering, menu building, notifications, daemon controls, recording mode switching), the fixed code SHALL produce exactly the same behavior as the original code, preserving all existing local functionality and user interactions.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 3.7**

## Fix Implementation

### Changes Required

Assuming our root cause analysis is correct:

**File**: `CLIENT/juno_core/shadow/tray_app.py`

**Function**: Multiple methods in `ShadowTrayApp` class

**Specific Changes**:

1. **Add Helper Method for URL Construction**: Create a private method `_get_server_url()` that returns the backend API URL from settings, and `_get_frontend_url()` that derives the frontend URL by replacing the port.

```python
def _get_server_url(self) -> str:
    """Get the configured central server URL, falling back to localhost for development."""
    from juno_core.config import settings
    server_url = getattr(settings, 'central_server_url', '').strip()
    # Fall back to localhost if not configured (development mode)
    if not server_url or server_url == '':
        return "http://127.0.0.1:8765"
    return server_url

def _get_frontend_url(self) -> str:
    """Derive frontend URL from backend URL by changing port 8765 -> 5173."""
    backend_url = self._get_server_url()
    # Replace port 8765 with 5173 for frontend
    return backend_url.replace(':8765', ':5173')
```

2. **Fix `_open_studio` Method (Line 234)**: Replace hardcoded `http://localhost:5173` with `self._get_frontend_url()`

```python
def _open_studio(self, icon=None, item=None):
    webbrowser.open(self._get_frontend_url())
```

3. **Fix `_open_shadow_hub` Method (Line 237)**: Replace hardcoded `http://localhost:5173` with `self._get_frontend_url()`

```python
def _open_shadow_hub(self, icon=None, item=None):
    webbrowser.open(self._get_frontend_url())
```

4. **Fix `_run_upload_and_execute` Method (Line 271)**: Replace hardcoded `http://127.0.0.1:8765` with `self._get_server_url()`

```python
# Inside _run_upload_and_execute method, around line 271:
server_url = self._get_server_url()
response = httpx.post(f"{server_url}/api/shadow/upload-and-execute", files=files, timeout=60.0)
```

5. **Fix `_synthesize_policy` Method (Line 298)**: Replace hardcoded `http://localhost:5173` with `self._get_frontend_url()`

```python
def _synthesize_policy(self, icon=None, item=None):
    webbrowser.open(self._get_frontend_url())
    # Trigger background synthesis
    threading.Thread(target=self._async_synthesize).start()
```

6. **Add Import Statement**: Ensure `settings` is imported at the module level or within the helper methods.

## Testing Strategy

### Validation Approach

The testing strategy follows a two-phase approach: first, surface counterexamples that demonstrate the bug on unfixed code using a remote server configuration, then verify the fix works correctly for remote servers and preserves existing behavior for localhost development.

### Exploratory Bug Condition Checking

**Goal**: Surface counterexamples that demonstrate the bug BEFORE implementing the fix. Confirm or refute the root cause analysis. If we refute, we will need to re-hypothesize.

**Test Plan**: Configure a CLIENT installation with a remote server URL in config.env (e.g., `JUNO_SERVER_URL=http://192.168.173.46:8765`). Run the UNFIXED tray app and attempt each server-connected action. Observe connection failures and confirm they are caused by hardcoded localhost URLs.

**Test Cases**:
1. **PDF Upload Test**: Configure remote server, click "Upload Document & Run Entry...", observe connection refused error (will fail on unfixed code)
2. **Control Center Launch Test**: Configure remote server, click "Open JunoAgent Control Center", observe browser fails to connect to localhost (will fail on unfixed code)
3. **Shadow Hub Launch Test**: Configure remote server, click "Open Shadow Learning Studio", observe browser connection failure (will fail on unfixed code)
4. **Policy Synthesis Launch Test**: Configure remote server, click "Synthesize Autonomous Policy", observe browser fails to open correct URL (will fail on unfixed code)

**Expected Counterexamples**:
- Connection refused errors when attempting API calls to localhost instead of configured remote server
- Browser "can't reach this page" errors when opening localhost:5173 instead of remote frontend
- Possible causes: hardcoded URLs not reading from settings, missing configuration propagation, incorrect URL construction

### Fix Checking

**Goal**: Verify that for all inputs where the bug condition holds (remote server configured), the fixed function produces the expected behavior (connects to configured server).

**Pseudocode:**
```
FOR ALL tray_action WHERE isBugCondition(tray_action) DO
  result := tray_action_fixed(tray_action, remote_server_config)
  ASSERT result connects to configured_remote_server
  ASSERT NOT result connects to localhost
END FOR
```

**Test Plan**: After implementing the fix, configure various remote server URLs and verify all server-connected actions use the configured URL correctly.

**Test Cases**:
1. **Remote Server PDF Upload**: Set `JUNO_SERVER_URL=http://192.168.173.46:8765`, upload PDF, verify POST goes to `192.168.173.46:8765/api/shadow/upload-and-execute`
2. **Remote Server Control Center**: Set remote URL, click control center, verify browser opens `http://192.168.173.46:5173`
3. **Remote Server Shadow Hub**: Set remote URL, click shadow hub, verify browser opens correct remote frontend URL
4. **Different Port Configuration**: Set `JUNO_SERVER_URL=http://10.0.0.5:8765`, verify frontend URL correctly derives as `http://10.0.0.5:5173`
5. **HTTPS Configuration**: Set `JUNO_SERVER_URL=https://juno.example.com:8765`, verify all URLs use HTTPS correctly

### Preservation Checking

**Goal**: Verify that for all inputs where the bug condition does NOT hold (localhost development, non-server actions), the fixed function produces the same result as the original function.

**Pseudocode:**
```
FOR ALL tray_action WHERE NOT isBugCondition(tray_action) DO
  ASSERT tray_action_original(tray_action) = tray_action_fixed(tray_action)
END FOR
```

**Testing Approach**: Property-based testing is recommended for preservation checking because:
- It generates many test cases automatically across the input domain
- It catches edge cases that manual unit tests might miss
- It provides strong guarantees that behavior is unchanged for all non-buggy inputs

**Test Plan**: Observe behavior on UNFIXED code first for localhost development and all non-server actions, then write property-based tests capturing that behavior.

**Test Cases**:
1. **Localhost Development Preservation**: Configure `JUNO_SERVER_URL=http://127.0.0.1:8765`, verify all actions work identically to unfixed code
2. **Empty URL Fallback Preservation**: Configure `JUNO_SERVER_URL=""` (empty), verify tray app falls back to localhost gracefully
3. **Tray Icon Rendering Preservation**: Verify icon appearance, title updates, and state changes work identically
4. **Menu Building Preservation**: Verify all menu items render correctly with dynamic text and radio button states
5. **Notification System Preservation**: Verify all desktop notifications display with correct titles and messages
6. **Daemon Control Preservation**: Verify start/stop/pause/resume controls work identically
7. **Recording Mode Preservation**: Verify recording mode switching updates state correctly
8. **Event Callback Preservation**: Verify shadow event callbacks trigger notifications identically

### Unit Tests

- Test `_get_server_url()` method with various config.env settings (remote URL, localhost, empty, HTTPS)
- Test `_get_frontend_url()` correctly derives frontend URL from backend URL
- Test each modified method (_open_studio, _open_shadow_hub, _run_upload_and_execute, _synthesize_policy) with remote server config
- Test fallback behavior when settings.central_server_url is empty or not configured
- Test URL construction edge cases (trailing slashes, different ports, HTTPS)

### Property-Based Tests

- Generate random valid server URLs (IP addresses, hostnames, ports) and verify tray app constructs correct API and frontend URLs
- Generate random tray app action sequences and verify non-server actions produce identical behavior between fixed and unfixed code
- Generate random config.env configurations and verify server URLs are correctly read and applied
- Test that localhost configurations continue to work across many scenarios

### Integration Tests

- Test full workflow: Configure remote server → Start tray app → Upload PDF → Verify API call to remote server
- Test browser launching: Configure remote server → Click control center → Verify correct frontend URL opens
- Test mixed operations: Perform server and non-server actions in sequence, verify all work correctly
- Test configuration changes: Change config.env while tray app is running, verify new URL is used (may require restart)
- Test error handling: Configure invalid server URL, verify graceful error messages instead of crashes
