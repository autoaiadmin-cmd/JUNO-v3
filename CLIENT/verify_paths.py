"""
Quick verification script to check that screenshot path resolution is working correctly.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from juno_core.config import settings, SCREENSHOTS_DIR, DATA_DIR, BASE_DIR

print("=" * 70)
print("  Path Resolution Verification")
print("=" * 70)
print()
print(f"BASE_DIR:        {BASE_DIR}")
print(f"DATA_DIR:        {DATA_DIR}")
print(f"SCREENSHOTS_DIR: {SCREENSHOTS_DIR}")
print()

# Simulate the path resolution
shot_path_str = "/screenshots/sessions/session_1787051218/step_1.jpg"
print(f"Screenshot path: {shot_path_str}")
print()

# Old buggy way
rel = shot_path_str.lstrip("/")
old_way = SCREENSHOTS_DIR.parent.parent / rel
print(f"OLD (BUGGY):  {old_way}")
print(f"  Exists: {old_way.exists()}")
print()

# New correct way
new_way = SCREENSHOTS_DIR.parent / rel
print(f"NEW (FIXED):  {new_way}")
print(f"  Exists: {new_way.exists()}")
print()

# Fallback way
session_id = "session_1787051218"
step_name = Path(shot_path_str).name
fallback = SCREENSHOTS_DIR / "sessions" / session_id / step_name
print(f"FALLBACK:     {fallback}")
print(f"  Exists: {fallback.exists()}")
print()

# Check actual session folders
sessions_dir = SCREENSHOTS_DIR / "sessions"
if sessions_dir.exists():
    session_folders = [d for d in sessions_dir.iterdir() if d.is_dir() and d.name.startswith("session_")]
    print(f"Found {len(session_folders)} session folder(s):")
    for folder in sorted(session_folders):
        screenshots = list(folder.glob("step_*.jpg"))
        print(f"  - {folder.name}: {len(screenshots)} screenshots")
else:
    print("⚠️  No sessions directory found")

print()
print("=" * 70)
