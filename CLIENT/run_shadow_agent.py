"""
JunoAgent — Standalone Passive Shadow Learner Desktop Launcher.
Double-click or run on operator machines to start background imitation learning in the Windows system tray.
"""
import logging
import os
import sys

# Ensure root directory is on path
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT_DIR)

def _load_config_env():
    """Load config.env into os.environ before settings are initialized."""
    config_path = os.path.join(ROOT_DIR, "config.env")
    if not os.path.exists(config_path):
        return
    with open(config_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())

_load_config_env()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("juno.shadow_launcher")

if __name__ == "__main__":
    logger.info("Initializing JunoAgent Shadow Learner Desktop App...")
    from juno_core.shadow.tray_app import shadow_tray_app
    shadow_tray_app.start()
