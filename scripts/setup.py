#!/usr/bin/env python3
"""
Setup script for Smart Farming Assistant
"""
import os
import sys
import subprocess
import urllib.request
from pathlib import Path

def create_directories():
    """Create necessary directories"""
    directories = [
        "data/documents",
        "data/vector_db", 
        "data/crm",
        "logs",
        "models"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {directory}")

def download_model():
    """Download the Mistral-7B-Instruct GGUF model"""
    model_url = "https://huggingface.co/TheBloke/Mistral-7B-Instruct-v0.1-GGUF/resolve/main/mistral-7b-instruct-v0.1.q4_k_m.gguf"
    model_path = "models/mistral-7b-instruct.gguf"
    
    if os.path.exists(model_path):
        print(f"✓ Model already exists: {model_path}")
        return
    
    print(f"Downloading model to {model_path}...")
    print("This may take several minutes...")
    
    try:
        urllib.request.urlretrieve(model_url, model_path)
        print(f"✓ Model downloaded: {model_path}")
    except Exception as e:
        print(f"✗ Failed to download model: {e}")
        print("You can manually download the model from:")
        print(model_url)

def install_dependencies():
    """Install Python dependencies"""
    print("Installing Python dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✓ Dependencies installed")
    except subprocess.CalledProcessError as e:
        print(f"✗ Failed to install dependencies: {e}")
        return False
    return True

def create_env_file():
    """Create .env file from example if it doesn't exist"""
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            import shutil
            shutil.copy(".env.example", ".env")
            print("✓ Created .env file from .env.example")
            print("Please edit .env file with your API keys and configuration")
        else:
            print("✗ .env.example not found")
    else:
        print("✓ .env file already exists")

def main():
    """Main setup function"""
    print("Setting up Smart Farming Assistant...")
    print("=" * 50)
    
    # Create directories
    create_directories()
    
    # Install dependencies
    if not install_dependencies():
        return 1
    
    # Create environment file
    create_env_file()
    
    # Download model (optional)
    download_choice = input("\nDownload Mistral-7B model? (y/N): ").lower().strip()
    if download_choice in ['y', 'yes']:
        download_model()
    else:
        print("Skipping model download. You can download it later or use a different model.")
    
    print("\n" + "=" * 50)
    print("Setup complete!")
    print("\nNext steps:")
    print("1. Edit .env file with your API keys")
    print("2. Add agricultural documents to data/documents/")
    print("3. Run: python main.py")
    print("\nFor development:")
    print("- Run tests: pytest")
    print("- Run with Docker: docker-compose up")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())