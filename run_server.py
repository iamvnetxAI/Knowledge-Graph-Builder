#!/usr/bin/env python3
"""
Development server runner for Knowledge Graph Builder
"""
import os
import sys
import uvicorn
from app.config import settings

def check_environment():
    """Check if environment is properly configured"""
    issues = []
    
    # Check if Ollama is running (skip for demo mode)
    print("ℹ️  Note: Ollama AI service not required for demo - API will work without it")
    
    if not os.path.exists(settings.upload_dir):
        issues.append(f"Upload directory {settings.upload_dir} does not exist")
    
    return issues

def main():
    print("🚀 Starting Knowledge Graph Builder API Server")
    print("=" * 50)
    
    # Check environment
    issues = check_environment()
    if issues:
        print("⚠️  Environment Issues:")
        for issue in issues:
            print(f"   • {issue}")
        print("\nPlease fix these issues before starting the server.")
        print("Run setup.py if you haven't already.")
        return
    
    print(f"🌐 Server will start at: http://{settings.host}:{settings.port}")
    print(f"📚 API Documentation: http://{settings.host}:{settings.port}/docs")
    print(f"🔧 Debug mode: {'ON' if settings.debug else 'OFF'}")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 50)
    
    try:
        uvicorn.run(
            "app.main:app",
            host=settings.host,
            port=settings.port,
            reload=settings.debug,
            log_level="info" if settings.debug else "warning"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped")

if __name__ == "__main__":
    main()