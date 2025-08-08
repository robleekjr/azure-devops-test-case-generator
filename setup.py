#!/usr/bin/env python3
"""
Setup Script for Azure DevOps Test Case Generator
================================================

This script helps set up the environment and dependencies for the Azure DevOps Test Case Generator.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible"""
    if sys.version_info < (3, 7):
        print(" Python 3.7 or higher is required")
        print(f"   Current version: {sys.version}")
        return False
    
    print(f" Python version: {sys.version.split()[0]}")
    return True

def install_dependencies():
    """Install required dependencies"""
    print("\n📦 Installing dependencies...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print(" Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f" Failed to install dependencies: {e}")
        return False

def create_env_file():
    """Create .env file from template"""
    env_file = Path(".env")
    env_example = Path("env_example.txt")
    
    if env_file.exists():
        print(" .env file already exists")
        return True
    
    if not env_example.exists():
        print(" env_example.txt not found")
        return False
    
    try:
        # Copy env_example.txt to .env
        with open(env_example, 'r') as src, open(env_file, 'w') as dst:
            dst.write(src.read())
        
        print(" Created .env file from template")
        print("   Please edit .env file with your actual values")
        return True
    except Exception as e:
        print(f" Failed to create .env file: {e}")
        return False

def validate_configuration():
    """Validate that required environment variables are set"""
    print("\n🔧 Validating configuration...")
    
    required_vars = [
        'AZURE_DEVOPS_ORG_URL',
        'AZURE_DEVOPS_PROJECT', 
        'AZURE_DEVOPS_PAT',
        'OPENAI_API_KEY'
    ]
    
    missing_vars = []
    
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            missing_vars.append(var)
        else:
            # Mask sensitive values
            if 'PAT' in var or 'KEY' in var:
                masked_value = value[:4] + '*' * (len(value) - 8) + value[-4:] if len(value) > 8 else '****'
                print(f"    {var}: {masked_value}")
            else:
                print(f"    {var}: {value}")
    
    if missing_vars:
        print(f"\n Missing required environment variables:")
        for var in missing_vars:
            print(f"   - {var}")
        print("\n   Please set these variables in your .env file")
        return False
    
    print(" All required configuration variables are set")
    return True

def run_test():
    """Run a quick test to verify setup"""
    print("\n Running quick test...")
    
    try:
        # Import main modules to check for errors
        from config import Config
        from azure_devops_client import AzureDevOpsClient
        from llm_analyzer import LLMAnalyzer
        from test_case_manager import TestCaseManager
        
        print(" All modules imported successfully")
        return True
    except ImportError as e:
        print(f" Import error: {e}")
        return False
    except Exception as e:
        print(f" Test failed: {e}")
        return False

def main():
    """Main setup function"""
    print(" Azure DevOps Test Case Generator Setup")
    print("=" * 50)
    
    steps = [
        ("Python Version Check", check_python_version),
        ("Install Dependencies", install_dependencies),
        ("Create Environment File", create_env_file),
        ("Validate Configuration", validate_configuration),
        ("Run Test", run_test)
    ]
    
    results = []
    
    for step_name, step_func in steps:
        print(f"\n {step_name}...")
        try:
            result = step_func()
            results.append((step_name, result))
        except Exception as e:
            print(f" {step_name} failed with error: {e}")
            results.append((step_name, False))
    
    # Summary
    print("\n Setup Results:")
    print("=" * 50)
    
    passed = 0
    for step_name, result in results:
        status = " PASS" if result else " FAIL"
        print(f"{status} {step_name}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{len(results)} steps completed successfully")
    
    if passed == len(results):
        print("\n Setup completed successfully!")
        print("\nNext steps:")
        print("1. Edit the .env file with your actual values")
        print("2. Run: python test_example.py")
        print("3. Run: python main.py --dry-run")
        print("4. Run: python main.py")
    else:
        print("\n  Some setup steps failed. Please check the errors above and try again.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 