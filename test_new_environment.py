#!/usr/bin/env python3
"""
Quick test script to verify the environment setup
"""

import os
import sys
from dotenv import load_dotenv

def test_environment():
    """Test the environment setup"""
    print("Testing environment setup...")
    
    # Test 1: Check if .env file exists
    if not os.path.exists(".env"):
        print("ERROR: .env file not found. Please run setup_new_environment.py first.")
        return False
    print("SUCCESS: .env file found")
    
    # Test 2: Load environment variables
    try:
        load_dotenv()
        print("SUCCESS: Environment variables loaded")
    except Exception as e:
        print(f"ERROR: Failed to load environment variables: {e}")
        return False
    
    # Test 3: Check required environment variables
    required_vars = [
        'AZURE_DEVOPS_ORG_URL',
        'AZURE_DEVOPS_PROJECT', 
        'AZURE_DEVOPS_PAT',
        'OPENAI_API_KEY'
    ]
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"ERROR: Missing environment variables: {', '.join(missing_vars)}")
        print("Please edit .env file with your actual values.")
        return False
    print("SUCCESS: All required environment variables are set")
    
    # Test 4: Test imports
    try:
        import requests
        import openai
        import pandas
        import jsonschema
        from azure_devops_client import AzureDevOpsClient
        from llm_analyzer import LLMAnalyzer
        from test_case_manager import TestCaseManager
        print("SUCCESS: All required modules imported successfully")
    except ImportError as e:
        print(f"ERROR: Import error: {e}")
        return False
    
    # Test 5: Test Azure DevOps connection (dry run)
    try:
        client = AzureDevOpsClient()
        print("SUCCESS: Azure DevOps client created successfully")
    except Exception as e:
        print(f"ERROR: Failed to create Azure DevOps client: {e}")
        return False
    
    # Test 6: Test OpenAI connection (dry run)
    try:
        analyzer = LLMAnalyzer()
        print("SUCCESS: OpenAI client created successfully")
    except Exception as e:
        print(f"ERROR: Failed to create OpenAI client: {e}")
        return False
    
    print("\nEnvironment test completed successfully!")
    print("You're ready to run the main script.")
    return True

if __name__ == "__main__":
    success = test_environment()
    sys.exit(0 if success else 1) 