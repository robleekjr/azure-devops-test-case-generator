#!/usr/bin/env python3
"""
Setup script for Azure DevOps Test Case Generator
This script helps set up a new environment from scratch.
"""

import os
import sys
import subprocess
import platform

def print_header():
    print("=" * 60)
    print("Azure DevOps Test Case Generator - Environment Setup")
    print("=" * 60)
    print()

def check_python_version():
    """Check if Python version is compatible"""
    print("Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print(f"ERROR: Python {version.major}.{version.minor} detected. Python 3.7+ is required.")
        return False
    else:
        print(f"SUCCESS: Python {version.major}.{version.minor}.{version.micro} detected.")
        return True

def create_virtual_environment():
    """Create a Python virtual environment"""
    print("\nCreating virtual environment...")
    
    if os.path.exists("venv"):
        print("WARNING: Virtual environment 'venv' already exists.")
        response = input("Do you want to recreate it? (y/N): ").lower()
        if response != 'y':
            print("Using existing virtual environment.")
            return True
    
    try:
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("SUCCESS: Virtual environment created successfully.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Failed to create virtual environment: {e}")
        return False

def get_activate_command():
    """Get the appropriate activation command for the OS"""
    if platform.system() == "Windows":
        return "venv\\Scripts\\activate"
    else:
        return "source venv/bin/activate"

def install_dependencies():
    """Install required dependencies"""
    print("\nInstalling dependencies...")
    
    # Determine the pip command to use
    if platform.system() == "Windows":
        pip_cmd = "venv\\Scripts\\pip"
    else:
        pip_cmd = "venv/bin/pip"
    
    try:
        # First upgrade pip
        print("Upgrading pip...")
        subprocess.run([pip_cmd, "install", "--upgrade", "pip"], check=True)
        
        # Install dependencies
        print("Installing project dependencies...")
        subprocess.run([pip_cmd, "install", "-r", "requirements.txt"], check=True)
        print("SUCCESS: Dependencies installed successfully.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"ERROR: Failed to install dependencies: {e}")
        return False

def setup_environment_file():
    """Set up the .env file"""
    print("\nSetting up environment file...")
    
    if os.path.exists(".env"):
        print("WARNING: .env file already exists.")
        response = input("Do you want to overwrite it? (y/N): ").lower()
        if response != 'y':
            print("Using existing .env file.")
            return True
    
    try:
        # Copy env_example.txt to .env
        with open("env_example.txt", "r") as source:
            content = source.read()
        
        with open(".env", "w") as target:
            target.write(content)
        
        print("SUCCESS: .env file created from env_example.txt")
        print("Please edit .env file with your actual values:")
        print("   - AZURE_DEVOPS_ORG_URL")
        print("   - AZURE_DEVOPS_PROJECT") 
        print("   - AZURE_DEVOPS_PAT")
        print("   - OPENAI_API_KEY")
        return True
    except Exception as e:
        print(f"ERROR: Failed to create .env file: {e}")
        return False

def test_imports():
    """Test if all required modules can be imported"""
    print("\nTesting imports...")
    
    try:
        import requests
        print("SUCCESS: requests imported")
        
        import openai
        print("SUCCESS: openai imported")
        
        # Test pandas import with error handling
        try:
            import pandas
            print("SUCCESS: pandas imported")
        except Exception as e:
            print(f"WARNING: pandas import issue (may be resolved with newer version): {e}")
            print("This is usually resolved by using a newer pandas version.")
        
        import jsonschema
        print("SUCCESS: jsonschema imported")
        
        from dotenv import load_dotenv
        print("SUCCESS: dotenv imported")
        
        print("SUCCESS: All required modules imported successfully.")
        return True
    except ImportError as e:
        print(f"ERROR: Import error: {e}")
        return False

def main():
    print_header()
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Create virtual environment
    if not create_virtual_environment():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Setup environment file
    if not setup_environment_file():
        sys.exit(1)
    
    # Test imports
    if not test_imports():
        sys.exit(1)
    
    print("\n" + "=" * 60)
    print("Setup completed successfully!")
    print("=" * 60)
    print()
    print("Next steps:")
    print(f"1. Activate virtual environment: {get_activate_command()}")
    print("2. Edit .env file with your actual values")
    print("3. Test the setup: python test_new_environment.py")
    print("4. Run the main script: python main.py --dry-run")
    print()
    print("For help, see README.md")

if __name__ == "__main__":
    main() 