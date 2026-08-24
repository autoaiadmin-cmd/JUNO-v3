"""
Utility script to upload missing screenshots from client to server.
This fixes the issue where past sessions were saved but screenshots weren't uploaded.
"""
import os
import sys
import httpx
from pathlib import Path
import asyncio

# Add the client directory to path
sys.path.insert(0, str(Path(__file__).parent))

from juno_core.config import settings, SCREENSHOTS_DIR


async def upload_session_screenshots(server_url: str, session_id: str):
    """Upload all screenshots for a given session to the server."""
    session_folder = SCREENSHOTS_DIR / "sessions" / session_id
    
    if not session_folder.exists():
        print(f"  ❌ Session folder not found: {session_folder}")
        return False
    
    screenshot_files = sorted(session_folder.glob("step_*.jpg"))
    if not screenshot_files:
        print(f"  ⚠️  No screenshots found in {session_id}")
        return False
    
    print(f"  📤 Uploading {len(screenshot_files)} screenshots for {session_id}...")
    
    uploaded = 0
    failed = 0
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for img_file in screenshot_files:
            try:
                with open(img_file, "rb") as f:
                    response = await client.post(
                        f"{server_url}/api/shadow/upload-screenshot",
                        params={"session_id": session_id, "step_filename": img_file.name},
                        files={"file": (img_file.name, f, "image/jpeg")},
                        timeout=15.0
                    )
                    if response.status_code == 200:
                        uploaded += 1
                    else:
                        print(f"    ⚠️  Failed to upload {img_file.name}: HTTP {response.status_code}")
                        failed += 1
            except Exception as e:
                print(f"    ❌ Error uploading {img_file.name}: {e}")
                failed += 1
    
    print(f"  ✅ Uploaded: {uploaded}, Failed: {failed}")
    return uploaded > 0


async def main():
    server_url = settings.central_server_url.strip()
    
    if not server_url or any(k in server_url for k in ["127.0.0.1", "localhost"]):
        print("❌ ERROR: No valid remote server URL configured.")
        print(f"   Current value: '{server_url}'")
        print("   Please set JUNO_SERVER_URL in config.env")
        return
    
    print(f"🔗 Server URL: {server_url}")
    print(f"📂 Screenshots directory: {SCREENSHOTS_DIR}")
    
    # Check if server is reachable
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{server_url}/health", timeout=5.0)
            if response.status_code != 200:
                print(f"❌ Server not reachable at {server_url}")
                return
    except Exception as e:
        print(f"❌ Cannot reach server: {e}")
        return
    
    print("✅ Server is reachable\n")
    
    # Find all session folders
    sessions_dir = SCREENSHOTS_DIR / "sessions"
    if not sessions_dir.exists():
        print("❌ No sessions directory found")
        return
    
    session_folders = [d for d in sessions_dir.iterdir() if d.is_dir() and d.name.startswith("session_")]
    
    if not session_folders:
        print("❌ No session folders found")
        return
    
    print(f"📊 Found {len(session_folders)} session(s)\n")
    
    total_uploaded = 0
    for session_folder in sorted(session_folders):
        session_id = session_folder.name
        result = await upload_session_screenshots(server_url, session_id)
        if result:
            total_uploaded += 1
        print()
    
    print(f"\n✅ COMPLETE: Processed {total_uploaded}/{len(session_folders)} sessions")
    print(f"   Check the server dashboard to view the uploaded screenshots")


if __name__ == "__main__":
    print("=" * 70)
    print("  JunoAgent - Upload Missing Screenshots to Server")
    print("=" * 70)
    print()
    
    asyncio.run(main())
