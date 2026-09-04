"""
Naam Jap — Entry Point
Run this file to start the chatbot server.

Usage:
    python run.py
    
Or with Python 3.12 explicitly:
    "C:\\Users\\DR.RAJESH KUMAR\\AppData\\Local\\Programs\\Python\\Python312\\python.exe" run.py
"""

import uvicorn
import sys
import io

# Fix Windows emoji encoding issues
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

if __name__ == "__main__":
    print("\n  [*] Starting Naam Jap server...\n")
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
    )
