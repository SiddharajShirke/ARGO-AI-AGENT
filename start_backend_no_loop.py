#!/usr/bin/env python3
"""
Start Backend Server without File Watching Loop
Prevents the continuous file monitoring that causes performance issues
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """Start the backend server with proper file watching exclusions"""
    
    # Set environment variables to exclude problematic directories
    env = os.environ.copy()
    env['WATCHFILES_IGNORE_PATHS'] = 'logs;__pycache__;.git;data/chroma;data/exports'
    
    # Change to project directory
    project_dir = Path(__file__).parent
    os.chdir(project_dir)
    
    print("🚀 Starting Indian Ocean ARGO AI Agent Backend")
    print("=" * 50)
    print("🏠 Directory:", project_dir)
    print("🌐 URL: http://localhost:8002")
    print("📊 Health: http://localhost:8002/health")
    print("🔍 API Docs: http://localhost:8002/docs")
    print("⚠️  File watching: Optimized (excluding logs, cache, etc.)")
    print("=" * 50)
    
    # Start uvicorn with optimized settings
    cmd = [
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", "0.0.0.0",
        "--port", "8002",
        "--reload",
        "--reload-delay", "1.0",  # Add delay to prevent rapid reloads
        "--log-level", "info"
    ]
    
    try:
        subprocess.run(cmd, env=env, check=True)
    except KeyboardInterrupt:
        print("\n🛑 Backend server stopped by user")
    except subprocess.CalledProcessError as e:
        print(f"❌ Backend server failed with exit code: {e.returncode}")
        sys.exit(e.returncode)

if __name__ == "__main__":
    main()
