#!/usr/bin/env python3
"""
Simple launcher script for the G4F API Checker app.
This ensures proper cleanup of server processes.
"""

import subprocess
import sys
import os
import signal
import atexit

def cleanup():
    """Cleanup function to kill any remaining g4f processes."""
    try:
        if os.name == 'nt':  # Windows
            subprocess.run(['taskkill', '/F', '/IM', 'g4f.exe'], capture_output=True)
        else:  # Unix-like
            subprocess.run(['pkill', '-f', 'g4f'], capture_output=True)
    except:
        pass

def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    print("\nShutting down...")
    cleanup()
    sys.exit(0)

if __name__ == "__main__":
    # Register cleanup functions
    atexit.register(cleanup)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Start the Streamlit app
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", "api-checker.py", "--server.port", "8502"])
    except KeyboardInterrupt:
        print("\nApplication stopped.")
    finally:
        cleanup()