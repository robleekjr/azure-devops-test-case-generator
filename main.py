#!/usr/bin/env python3
"""
Azure DevOps Test Case Generator
===============================

This script automates the process of:
1. Retrieving PBIs from the current iteration in Azure DevOps
2. Analyzing PBIs using LLM to generate test cases
3. Importing test cases back to Azure DevOps and linking them to PBIs

Usage:
    python main.py [options]

Options:
    --dry-run          Run without creating test cases in Azure DevOps
    --export-json      Export test cases to JSON file
    --export-csv       Export test cases to CSV file
    --filter-priority  Filter test cases by priority (High/Medium/Low)
    --filter-type      Filter test cases by type (Functional/Integration/Performance/Security)
    --filter-state     Filter PBIs by state (New/Approved/Review/Committed/In Development/Ready for Test Deployment/Ready for Testing/Testing/Done/Removed)
    --validate-only    Only validate existing test cases without creating new ones
"""

import argparse
import sys
import json
from typing import Dict, List
from datetime import datetime

from config import Config
from azure_devops_client import AzureDevOpsClient
from llm_analyzer import LLMAnalyzer
from test_case_manager import TestCaseManager

class TestCaseGenerator:
    def __init__(self):
        self.azure_client = AzureDevOpsClient()
        self.llm_analyzer = LLMAnalyzer()
        self.test_case_manager = TestCaseManager()
        
    def run(self, args):
        """Main execution flow"""
        print(" Starting Azure DevOps Test Case Generator")
        print("=" * 50)
        
        # Step 1: Get current iteration
        print("\n Step 1: Getting current iteration...")
        current_iteration = self.azure_client.get_current_iteration()
        
        if not current_iteration:
            print(" Error: Could not retrieve current iteration")
            return False
        
        print(f" Current iteration: {current_iteration.get('name', 'Unknown')}")
        
        # Step 2: Get PBIs in current iteration
        print("\n Step 2: Retrieving PBIs from current iteration...")
        iteration_path = current_iteration.get('path', '')
        pbis = self.azure_client.get_pbis_in_iteration(iteration_path)
        
        if not pbis:
            print(" No PBIs found in current iteration")
            return False
        
        print(f" Found {len(pbis)} PBIs in current iteration")
        
        # Filter PBIs by state if specified
        if args.filter_state:
            original_count = len(pbis)
            pbis = [pbi for pbi in pbis if pbi.get('state', '').lower() == args.filter_state.lower()]
            print(f" Filtered to {len(pbis)} PBIs with state '{args.filter_state}' (from {original_count} total)")
        
        # Display PBI summary
        self._display_pbi_summary(pbis)
        
        # Step 3: Analyze PBIs with LLM
        print("\n Step 3: Analyzing PBIs with LLM...")
        test_cases_by_pbi = self.llm_analyzer.analyze_multiple_pbis(pbis)
        
        # Step 4: Validate and process test cases
        print("\n Step 4: Validating and processing test cases...")
        all_test_cases = []
        test_cases_with_pbi = []  # New list to preserve PBI information
        
        for pbi_id, test_cases in test_cases_by_pbi.items():
            all_test_cases.extend(test_cases)
            # Add PBI information to each test case
            for test_case in test_cases:
                test_case_with_pbi = test_case.copy()
                test_case_with_pbi['pbi_id'] = pbi_id
                test_cases_with_pbi.append(test_case_with_pbi)
        
        # Validate test cases
        validation_results = self.test_case_manager.validate_test_cases_batch(all_test_cases)
        self._display_validation_results(validation_results)
        
        # Filter test cases if specified
        if args.filter_priority or args.filter_type:
            filters = {}
            if args.filter_priority:
                filters['priority'] = args.filter_priority
            if args.filter_type:
                filters['test_type'] = args.filter_type
            
            test_cases_with_pbi = self.test_case_manager.filter_test_cases_with_pbi(test_cases_with_pbi, filters)
            print(f" Filtered to {len(test_cases_with_pbi)} test cases")
        
        # Step 5: Export test cases if requested
        if args.export_json:
            self.test_case_manager.export_to_json_with_pbi(test_cases_with_pbi)
        
        if args.export_csv:
            self.test_case_manager.export_to_csv_with_pbi(test_cases_with_pbi)
        
        # Step 6: Import test cases to Azure DevOps (unless dry run)
        if not args.dry_run and not args.validate_only:
            print("\n Step 5: Importing test cases to Azure DevOps...")
            success_count = 0
            total_count = 0
            
            for pbi_id, test_cases in test_cases_by_pbi.items():
                print(f"\n Processing test cases for PBI {pbi_id}...")
                
                for test_case in test_cases:
                    total_count += 1
                    
                    # Create test case in Azure DevOps
                    created_test_case = self.azure_client.create_test_case(test_case, pbi_id)
                    
                    if created_test_case:
                        success_count += 1
                        print(f"  Created test case: {test_case['title']}")
                    else:
                        print(f"  Failed to create test case: {test_case['title']}")
            
            print(f"\n�� Import Summary:")
            print(f"  Total test cases processed: {total_count}")
            print(f"  Successfully created: {success_count}")
            print(f"  Failed: {total_count - success_count}")
        
        elif args.dry_run:
            print("\n Dry run mode - Test cases would be created:")
            for pbi_id, test_cases in test_cases_by_pbi.items():
                print(f"\nPBI {pbi_id}:")
                for test_case in test_cases:
                    print(f"  - {test_case['title']} ({test_case['priority']})")
        
        # Step 7: Generate and display summary
        print("\n Step 6: Generating summary...")
        summary = self.llm_analyzer.get_analysis_summary(pbis, test_cases_by_pbi)
        self._display_summary(summary)
        
        print("\n Process completed successfully!")
        return True
    
    def _display_pbi_summary(self, pbis: List[Dict]):
        """Display summary of retrieved PBIs"""
        print(f"\n PBI Summary:")
        print(f"  Total PBIs: {len(pbis)}")
        
        state_breakdown = {}
        for pbi in pbis:
            state = pbi.get('state', 'Unknown')
            state_breakdown[state] = state_breakdown.get(state, 0) + 1
        
        print(f"  State breakdown:")
        for state, count in state_breakdown.items():
            print(f"    {state}: {count}")
        
        print(f"\n PBI Details:")
        for pbi in pbis:
            print(f"  [{pbi['id']}] {pbi['title']} ({pbi['state']})")
    
    def _display_validation_results(self, validation_results: Dict):
        """Display validation results"""
        print(f"\n Validation Results:")
        print(f"  Total test cases: {validation_results['total_test_cases']}")
        print(f"  Valid test cases: {validation_results['valid_test_cases']}")
        print(f"  Invalid test cases: {validation_results['invalid_test_cases']}")
        print(f"  Total errors: {validation_results['total_errors']}")
        print(f"  Total warnings: {validation_results['total_warnings']}")
        
        if validation_results['invalid_test_cases'] > 0:
            print(f"\n Invalid test cases:")
            for detail in validation_results['validation_details']:
                if not detail['is_valid']:
                    print(f"  - {detail['test_case_title']}: {', '.join(detail['errors'])}")
    
    def _display_summary(self, summary: Dict):
        """Display final summary"""
        print(f"\n Final Summary:")
        print(f"  Total PBIs analyzed: {summary['total_pbis']}")
        print(f"  Total test cases generated: {summary['total_test_cases']}")
        print(f"  Average test cases per PBI: {summary['average_test_cases_per_pbi']:.1f}")
        
        print(f"\n Priority Breakdown:")
        for priority, count in summary['priority_breakdown'].items():
            print(f"  {priority}: {count}")
        
        print(f"\n Test Type Breakdown:")
        for test_type, count in summary['type_breakdown'].items():
            print(f"  {test_type}: {count}")

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Generate test cases from Azure DevOps PBIs using LLM analysis"
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run without creating test cases in Azure DevOps'
    )
    
    parser.add_argument(
        '--export-json',
        action='store_true',
        help='Export test cases to JSON file'
    )
    
    parser.add_argument(
        '--export-csv',
        action='store_true',
        help='Export test cases to CSV file'
    )
    
    parser.add_argument(
        '--filter-priority',
        choices=['High', 'Medium', 'Low'],
        help='Filter test cases by priority'
    )
    
    parser.add_argument(
        '--filter-type',
        choices=['Functional', 'Integration', 'Performance', 'Security'],
        help='Filter test cases by type'
    )
    
    parser.add_argument(
        '--filter-state',
        choices=[
            'New',
            'Approved', 
            'Review',
            'Committed',
            'In Development',
            'Ready for Test Deployment',
            'Ready for Testing',
            'Testing',
            'Done',
            'Removed'
        ],
        help='Filter PBIs by state'
    )
    
    parser.add_argument(
        '--validate-only',
        action='store_true',
        help='Only validate existing test cases without creating new ones'
    )
    
    args = parser.parse_args()
    
    # Validate configuration
    if not Config.AZURE_DEVOPS_ORG_URL or not Config.AZURE_DEVOPS_PAT:
        print(" Error: Azure DevOps configuration missing. Please set AZURE_DEVOPS_ORG_URL and AZURE_DEVOPS_PAT environment variables.")
        sys.exit(1)
    
    if not Config.OPENAI_API_KEY:
        print(" Error: OpenAI API key missing. Please set OPENAI_API_KEY environment variable.")
        sys.exit(1)
    
    # Run the generator
    generator = TestCaseGenerator()
    success = generator.run(args)
    
    if not success:
        sys.exit(1)

if __name__ == "__main__":
    main()