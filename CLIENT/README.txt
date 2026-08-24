================================================================
   JunoAgent 3.0 - Shadow Agent Client Installation
================================================================

QUICK START:
  1. Edit config.env - Set your server IP, machine ID, and name
  2. Run setup_client.bat - Installs Python dependencies
  3. Run start_shadow_agent.bat - Starts tray agent

REQUIREMENTS:
  - Python 3.9 or higher
  - Windows 10 or higher
  - Network access to server

SERVER CONNECTION:
  Your server URL: http://192.168.56.1:8765
  (Change in config.env if incorrect)

CONFIGURATION:
  Edit config.env before first run:
  - JUNO_SERVER_URL: Your server address
  - JUNO_MACHINE_ID: Unique identifier for this PC
  - JUNO_OPERATOR_NAME: Your name

TESTING:
  After starting agent, perform a test ERP entry.
  Check system tray for notifications.
  Verify session appears on server dashboard.

TROUBLESHOOTING:
  - Cannot connect: Check firewall and server IP
  - Dependencies error: Rerun setup_client.bat
  - Python not found: Install from python.org

For full documentation, see CLIENT_DEPLOYMENT_GUIDE.md
================================================================
