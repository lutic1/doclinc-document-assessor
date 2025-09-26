#!/usr/bin/env python3
"""
Startup script for the Docling API server
"""

import subprocess
import sys
import os
from pathlib import Path

def install_requirements():
    """Install required packages"""
    requirements_file = Path(__file__).parent / "requirements.txt"
    if requirements_file.exists():
        print("Installing requirements...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(requirements_file)], check=True)
    else:
        print("requirements.txt not found, installing basic packages...")
        subprocess.run([sys.executable, "-m", "pip", "install", "fastapi", "uvicorn[standard]", "python-multipart"], check=True)

def check_docling_installation():
    """Check if Docling is properly installed"""
    try:
        import docling
        print(f"Docling version: {docling.__version__}")
        return True
    except ImportError:
        print("Docling not found. Installing...")
        subprocess.run([sys.executable, "-m", "pip", "install", "docling"], check=True)
        return True
    except Exception as e:
        print(f"Error checking Docling: {e}")
        return False

def start_server():
    """Start the FastAPI server"""
    script_dir = Path(__file__).parent
    api_script = script_dir / "api_server.py"
    
    if not api_script.exists():
        print("API server script not found!")
        return False
    
    print("Starting Docling API server...")
    print("Server will be available at: http://localhost:8000")
    print("Frontend will be available at: http://localhost:8000")
    print("API documentation at: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop the server")
    
    try:
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "api_server:app", 
            "--host", "0.0.0.0", 
            "--port", "8000",
            "--reload"
        ], cwd=script_dir, check=True)
    except KeyboardInterrupt:
        print("\nServer stopped.")
    except Exception as e:
        print(f"Error starting server: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("=== Docling API Server Startup ===")
    
    try:
        # Install requirements
        install_requirements()
        
        # Check Docling installation
        if not check_docling_installation():
            print("Failed to setup Docling. Exiting.")
            sys.exit(1)
        
        # Start server
        start_server()
        
    except Exception as e:
        print(f"Startup failed: {e}")
        sys.exit(1)