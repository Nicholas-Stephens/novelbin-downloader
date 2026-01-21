#!/usr/bin/env python3
"""
Development runner for NovelBin Downloader
Run this file to start the app locally for testing/troubleshooting
"""

import sys
import os
import subprocess
import asyncio
from pathlib import Path

# Fix encoding issues on Windows
if sys.platform == "win32":
    os.environ["PYTHONIOENCODING"] = "utf-8"
    import io
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add backend to path
backend_path = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_path))

print("=" * 50)
print("NovelBin Downloader - Development Mode")
print("=" * 50)
print()

# Step 1: Check Python version
print("✓ Checking Python version...")
py_version = f"{sys.version_info.major}.{sys.version_info.minor}"
if sys.version_info < (3, 9):
    print(f"✗ Python 3.9+ required, you have {py_version}")
    sys.exit(1)
print(f"  Python {py_version} OK")
print()

# Step 2: Check/Install requirements
print("✓ Checking dependencies...")
requirements_file = Path(__file__).parent / "backend" / "requirements.txt"

try:
    import fastapi
    import uvicorn
    import sqlalchemy
    import bs4
    import ebooklib
    print("  All dependencies already installed")
except ImportError as e:
    print(f"  Missing dependencies, installing...")
    try:
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "-q", "-r", str(requirements_file)]
        )
        print("  Dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        print(f"  Try running manually: pip install -r {requirements_file}")
        sys.exit(1)
print()

# Step 3: Create necessary directories
print("✓ Creating directories...")
dirs = ["downloads", "epubs", "data"]
for dir_name in dirs:
    dir_path = Path(__file__).parent / dir_name
    dir_path.mkdir(exist_ok=True)
    print(f"  {dir_name}/ ✓")
print()

# Step 4: Initialize database
print("✓ Initializing database...")
os.environ["DOWNLOAD_DIR"] = str(Path(__file__).parent / "downloads")
os.environ["EPUB_DIR"] = str(Path(__file__).parent / "epubs")
db_path = str(Path(__file__).parent / "data" / "novelbin.db")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_path}"

try:
    # Database will be created on first run, no need to init here
    print("  Database configured ✓")
except Exception as e:
    print(f"  Database config: {e}")
    print("  (Will be created on first run)")
print()

# Step 5: Start the server
print("=" * 50)
print("🚀 Starting server...")
print("=" * 50)
print()
print("📍 Web UI: http://localhost:8000")
print("📚 API Docs: http://localhost:8000/docs")
print()
print("Press Ctrl+C to stop")
print()
print("=" * 50)
print()

try:
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
    )
except KeyboardInterrupt:
    print("\n\n✓ Server stopped")
    sys.exit(0)
except Exception as e:
    print(f"\n✗ Error starting server: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
