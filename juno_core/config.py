import getpass
import os
import platform
from pathlib import Path
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
RECIPES_DIR = DATA_DIR / "recipes"
LOGS_DIR = DATA_DIR / "logs"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"

for d in [DATA_DIR, UPLOADS_DIR, RECIPES_DIR, LOGS_DIR, SCREENSHOTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)


class Settings(BaseModel):
    app_name: str = "JunoAgent 3.0"
    app_version: str = "3.0.0"
    
    # Machine & Fleet Identity
    machine_id: str = os.getenv("JUNO_MACHINE_ID", platform.node() or os.environ.get("COMPUTERNAME", "WORKSTATION-01"))
    operator_name: str = os.getenv("JUNO_OPERATOR_NAME", getpass.getuser() if hasattr(getpass, 'getuser') else "operator")
    central_server_url: str = os.getenv("JUNO_SERVER_URL", "    ")
    
    # Server settings
    host: str = "0.0.0.0"     # Accept connections from all network interfaces (change to "127.0.0.1" for localhost only)
    port: int = 8765
    debug: bool = True
    
    # Database
    db_path: str = str(DATA_DIR / "juno_database.sqlite")
    
    # Ollama / Local LLM settings
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5-vl:latest")
    ollama_text_model: str = os.getenv("OLLAMA_TEXT_MODEL", "llama3.3:latest")
    
    # Gmail IMAP settings (optional / user configured)
    gmail_imap_server: str = "imap.gmail.com"
    gmail_imap_port: int = 993
    gmail_user: str = os.getenv("GMAIL_USER", "")
    gmail_app_password: str = os.getenv("GMAIL_APP_PASSWORD", "")
    gmail_poll_interval_seconds: int = 60
    gmail_inbox_folder: str = "INBOX"
    
    # Automation safety settings
    action_delay_seconds: float = 0.4
    element_timeout_seconds: float = 10.0
    capture_screenshot_on_error: bool = True
    auto_execute_confidence_threshold: float = 0.95
    
    # Post-entry watchdog guardian settings
    watchdog_enabled: bool = True
    watchdog_duration_seconds: float = 30.0       # How long to guard after entry completes
    watchdog_poll_interval_seconds: float = 1.5   # How often to re-read the screen
    watchdog_max_corrections: int = 5             # Max auto-corrections before giving up


settings = Settings()
