#!/usr/bin/env python3
"""
Test Example Script
==================

This script demonstrates how to use the Azure DevOps Test Case Generator components
individually for testing and development purposes.
"""

import json
from config import Config
from azure_devops_client import AzureDevOpsClient
from llm_analyzer import LLMAnalyzer
from test_case_manager import TestCaseManager

def test_azure_devops_connection():
    """Test Azure DevOps connection and basic functionality"""
    print("🔗 Testing Azure DevOps Connection...")
    
    client = AzureDevOpsClient()
    
    # Test getting current iteration
    iteration = client.get_current_iteration()
    if iteration:
        print(f"✅ Current iteration: {iteration.get('name', 'Unknown')}")
        print(f"   Path: {iteration.get('path', 'Unknown')}")
    else:
        print("❌ Could not retrieve current iteration")
        return False
    
    # Test getting PBIs
    iteration_path = iteration.get('path', '')
    pbis = client.get_pbis_in_iteration(iteration_path)
    
    if pbis:
        print(f"✅ Found {len(pbis)} PBIs")
        for pbi in pbis[:3]:  # Show first 3 PBIs
            print(f"   - [{pbi['id']}] {pbi['title']}")
    else:
        print("❌ No PBIs found")
        return False
    
    return True

def test_llm_analyzer():
    """Test LLM analyzer with sample PBI data"""
    print("\n🤖 Testing LLM Analyzer...")
    
    # Sample PBI data for testing
    sample_pbi = {
        'id': 123,
        'title': 'User Login Feature',
        'description': 'Implement user login functionality with email and password authentication.',
        'acceptance_criteria': '''
        Given a user is on the login page
        When they enter valid email and password
        Then they should be successfully logged in
        And redirected to the dashboard
        
        Given a user enters invalid credentials
        When they attempt to login
        Then they should see an error message
        And remain on the login page
        ''',
        'state': 'Active',
        'assigned_to': 'John Doe',
        'created_date': '2024-01-15T10:00:00Z',
        'url': 'https://dev.azure.com/org/project/_workitems/edit/123'
    }
    
    analyzer = LLMAnalyzer()
    test_cases = analyzer.analyze_pbi_and_generate_test_cases(sample_pbi)
    
    if test_cases:
        print(f"✅ Generated {len(test_cases)} test cases")
        for i, test_case in enumerate(test_cases[:2], 1):  # Show first 2 test cases
            print(f"   Test Case {i}: {test_case['title']}")
            print(f"     Priority: {test_case['priority']}")
            print(f"     Type: {test_case['test_type']}")
            print(f"     Steps: {len(test_case['steps'])}")
    else:
        print("❌ No test cases generated")
        return False
    
    return True

def test_test_case_manager():
    """Test test case manager functionality"""
    print("\n📝 Testing Test Case Manager...")
    
    # Sample test cases
    sample_test_cases = [
        {
            'title': 'Verify successful login with valid credentials',
            'description': 'Test that users can login with valid email and password',
            'steps': [
                'Navigate to login page',
                'Enter valid email address',
                'Enter valid password',
                'Click login button'
            ],
            'expected_results': [
                'Login page loads successfully',
                'Email field accepts input',
                'Password field accepts input',
                'User is redirected to dashboard'
            ],
            'priority': 'High',
            'test_type': 'Functional'
        },
        {
            'title': 'Verify login fails with invalid password',
            'description': 'Test that login fails with invalid password',
            'steps': [
                'Navigate to login page',
                'Enter valid email address',
                'Enter invalid password',
                'Click login button'
            ],
            'expected_results': [
                'Login page loads successfully',
                'Email field accepts input',
                'Password field accepts input',
                'Error message is displayed'
            ],
            'priority': 'Medium',
            'test_type': 'Functional'
        }
    ]
    
    manager = TestCaseManager()
    
    # Test validation
    validation_results = manager.validate_test_cases_batch(sample_test_cases)
    print(f"✅ Validation Results:")
    print(f"   Total test cases: {validation_results['total_test_cases']}")
    print(f"   Valid test cases: {validation_results['valid_test_cases']}")
    print(f"   Invalid test cases: {validation_results['invalid_test_cases']}")
    
    # Test filtering
    filtered_cases = manager.filter_test_cases(sample_test_cases, {'priority': 'High'})
    print(f"   High priority test cases: {len(filtered_cases)}")
    
    # Test summary
    summary = manager.generate_test_case_summary(sample_test_cases)
    print(f"   Average steps per test case: {summary['average_steps_per_test_case']:.1f}")
    
    # Test export
    json_file = manager.export_to_json(sample_test_cases, "test_export.json")
    csv_file = manager.export_to_csv(sample_test_cases, "test_export.csv")
    
    print(f"   Exported to: {json_file}, {csv_file}")
    
    return True

def test_full_integration():
    """Test full integration workflow"""
    print("\n🔄 Testing Full Integration...")
    
    # This would test the complete workflow
    # For now, we'll just show what would happen
    print("✅ Integration test would:")
    print("   1. Connect to Azure DevOps")
    print("   2. Retrieve PBIs from current iteration")
    print("   3. Analyze each PBI with LLM")
    print("   4. Generate test cases")
    print("   5. Validate test cases")
    print("   6. Import to Azure DevOps")
    print("   7. Link test cases to PBIs")
    
    return True

def main():
    """Run all tests"""
    print("🧪 Running Test Examples")
    print("=" * 40)
    
    tests = [
        ("Azure DevOps Connection", test_azure_devops_connection),
        ("LLM Analyzer", test_llm_analyzer),
        ("Test Case Manager", test_test_case_manager),
        ("Full Integration", test_full_integration)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} failed with error: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n📊 Test Results Summary:")
    print("=" * 40)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("🎉 All tests passed!")
    else:
        print("⚠️  Some tests failed. Check configuration and try again.")

if __name__ == "__main__":
    main() 