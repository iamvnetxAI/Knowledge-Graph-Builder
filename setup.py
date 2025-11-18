#!/usr/bin/env python3
"""
Setup script for Knowledge Graph Builder
"""
import os
import subprocess
import sys

def run_command(command, description):
    """Run a command and handle errors"""
    print(f"📦 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Error: {e.stderr}")
        return False

def main():
    print("🚀 Knowledge Graph Builder Setup")
    print("=" * 40)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("❌ Python 3.8+ is required")
        return False
    
    print(f"✅ Python {sys.version.split()[0]} detected")
    
    # Install dependencies
    if not run_command("pip install -r requirements.txt", "Installing dependencies"):
        return False
    
    # Create .env file if it doesn't exist
    if not os.path.exists(".env"):
        print("📝 Creating .env file...")
        with open(".env", "w") as f:
            f.write("# Copy from .env.example and configure\n")
            f.write("OLLAMA_HOST=http://localhost:11434\n")
            f.write("AI_MODEL=llama3.1:8b\n")
            f.write("SECRET_KEY=your_secret_key_change_in_production\n")
        print("✅ .env file created")
    
    # Create uploads directory
    os.makedirs("uploads", exist_ok=True)
    print("✅ Uploads directory created")
    
    # Initialize database
    if not run_command("python -m app.database.init_db", "Initializing database"):
        return False
    
    print("\n🎉 Setup completed successfully!")
    print("\nNext steps:")
    print("1. Install and start Ollama:")
    print("   - Download from: https://ollama.ai/")
    print("   - Run: ollama serve")
    print("   - Pull model: ollama pull llama3.1:8b")
    print("2. Start the API server:")
    print("   - Run: python run_server.py")
    print("3. Open: http://localhost:8000/docs")
    print("4. Try the demo: python demo/demo_script.py")
    
    return True

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)