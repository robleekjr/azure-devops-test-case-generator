import json
import csv
from typing import List, Dict, Optional
from datetime import datetime

class TestCaseManager:
    def __init__(self):
        self.export_formats = ['json', 'csv', 'azure_devops']
    
    def convert_to_azure_devops_format(self, test_cases: List[Dict]) -> List[Dict]:
        """
        Convert test cases to Azure DevOps format
        """
        azure_devops_test_cases = []
        
        for test_case in test_cases:
            azure_test_case = {
                'title': test_case['title'],
                'description': test_case['description'],
                'steps': test_case['steps'],
                'expected_results': test_case['expected_results'],
                'priority': test_case['priority'],
                'test_type': test_case['test_type'],
                'automated': False,
                'created_date': datetime.now().isoformat()
            }
            
            azure_devops_test_cases.append(azure_test_case)
        
        return azure_devops_test_cases
    
    def export_to_json(self, test_cases: List[Dict], filename: str = None) -> str:
        """
        Export test cases to JSON format
        """
        if filename is None:
            filename = f"test_cases_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        export_data = {
            'export_date': datetime.now().isoformat(),
            'total_test_cases': len(test_cases),
            'test_cases': test_cases
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"Test cases exported to {filename}")
        return filename
    
    def export_to_json_with_pbi(self, test_cases_with_pbi: List[Dict], filename: str = None) -> str:
        """
        Export test cases to JSON format with PBI information
        """
        if filename is None:
            filename = f"test_cases_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        export_data = {
            'export_date': datetime.now().isoformat(),
            'total_test_cases': len(test_cases_with_pbi),
            'test_cases': test_cases_with_pbi
        }
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"Test cases exported to {filename}")
        return filename
    
    def export_to_csv(self, test_cases: List[Dict], filename: str = None) -> str:
        """
        Export test cases to CSV format
        """
        if filename is None:
            filename = f"test_cases_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'Title', 'Description', 'Priority', 'Test Type', 
                'Steps', 'Expected Results', 'Automated'
            ])
            
            # Write test cases
            for test_case in test_cases:
                steps_str = ' | '.join(test_case['steps'])
                expected_results_str = ' | '.join(test_case['expected_results'])
                
                writer.writerow([
                    test_case['title'],
                    test_case['description'],
                    test_case['priority'],
                    test_case['test_type'],
                    steps_str,
                    expected_results_str,
                    test_case.get('automated', False)
                ])
        
        print(f"Test cases exported to {filename}")
        return filename
    
    def export_to_csv_with_pbi(self, test_cases_with_pbi: List[Dict], filename: str = None) -> str:
        """
        Export test cases to CSV format with PBI information
        """
        if filename is None:
            filename = f"test_cases_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow([
                'PBI ID', 'Title', 'Description', 'Priority', 'Test Type', 
                'Steps', 'Expected Results', 'Automated'
            ])
            
            # Write test cases
            for test_case in test_cases_with_pbi:
                steps_str = ' | '.join(test_case['steps'])
                expected_results_str = ' | '.join(test_case['expected_results'])
                
                writer.writerow([
                    test_case.get('pbi_id', 'Unknown'),
                    test_case['title'],
                    test_case['description'],
                    test_case['priority'],
                    test_case['test_type'],
                    steps_str,
                    expected_results_str,
                    test_case.get('automated', False)
                ])
        
        print(f"Test cases exported to {filename}")
        return filename
    
    def filter_test_cases_with_pbi(self, test_cases_with_pbi: List[Dict], filters: Dict) -> List[Dict]:
        """
        Filter test cases with PBI information based on criteria
        """
        filtered_test_cases = test_cases_with_pbi
        
        # Filter by priority
        if 'priority' in filters:
            priority_filter = filters['priority']
            if isinstance(priority_filter, str):
                priority_filter = [priority_filter]
            filtered_test_cases = [
                tc for tc in filtered_test_cases 
                if tc.get('priority') in priority_filter
            ]
        
        # Filter by test type
        if 'test_type' in filters:
            type_filter = filters['test_type']
            if isinstance(type_filter, str):
                type_filter = [type_filter]
            filtered_test_cases = [
                tc for tc in filtered_test_cases 
                if tc.get('test_type') in type_filter
            ]
        
        # Filter by title keyword
        if 'title_keyword' in filters:
            keyword = filters['title_keyword'].lower()
            filtered_test_cases = [
                tc for tc in filtered_test_cases 
                if keyword in tc.get('title', '').lower()
            ]
        
        return filtered_test_cases
    
    def validate_test_case(self, test_case: Dict) -> Dict:
        """
        Validate a test case and return validation results
        """
        validation_result = {
            'is_valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Check required fields
        required_fields = ['title', 'steps', 'expected_results']
        for field in required_fields:
            if not test_case.get(field):
                validation_result['is_valid'] = False
                validation_result['errors'].append(f"Missing required field: {field}")
        
        # Check title length
        if test_case.get('title') and len(test_case['title']) > 255:
            validation_result['warnings'].append("Title is longer than 255 characters")
        
        # Check steps and expected results alignment
        steps = test_case.get('steps', [])
        expected_results = test_case.get('expected_results', [])
        
        if len(steps) != len(expected_results):
            validation_result['warnings'].append(
                f"Number of steps ({len(steps)}) doesn't match number of expected results ({len(expected_results)})"
            )
        
        # Check for empty steps or expected results
        for i, step in enumerate(steps):
            if not step.strip():
                validation_result['errors'].append(f"Step {i+1} is empty")
        
        for i, result in enumerate(expected_results):
            if not result.strip():
                validation_result['errors'].append(f"Expected result {i+1} is empty")
        
        # Update validation status
        if validation_result['errors']:
            validation_result['is_valid'] = False
        
        return validation_result
    
    def validate_test_cases_batch(self, test_cases: List[Dict]) -> Dict:
        """
        Validate a batch of test cases
        """
        validation_results = {
            'total_test_cases': len(test_cases),
            'valid_test_cases': 0,
            'invalid_test_cases': 0,
            'total_errors': 0,
            'total_warnings': 0,
            'validation_details': []
        }
        
        for i, test_case in enumerate(test_cases):
            validation = self.validate_test_case(test_case)
            validation['test_case_index'] = i
            validation['test_case_title'] = test_case.get('title', 'Unknown')
            
            validation_results['validation_details'].append(validation)
            
            if validation['is_valid']:
                validation_results['valid_test_cases'] += 1
            else:
                validation_results['invalid_test_cases'] += 1
            
            validation_results['total_errors'] += len(validation['errors'])
            validation_results['total_warnings'] += len(validation['warnings'])
        
        return validation_results
    
    def filter_test_cases(self, test_cases: List[Dict], filters: Dict) -> List[Dict]:
        """
        Filter test cases based on criteria
        """
        filtered_test_cases = test_cases
        
        # Filter by priority
        if 'priority' in filters:
            priority_filter = filters['priority']
            if isinstance(priority_filter, str):
                priority_filter = [priority_filter]
            filtered_test_cases = [
                tc for tc in filtered_test_cases 
                if tc.get('priority') in priority_filter
            ]
        
        # Filter by test type
        if 'test_type' in filters:
            type_filter = filters['test_type']
            if isinstance(type_filter, str):
                type_filter = [type_filter]
            filtered_test_cases = [
                tc for tc in filtered_test_cases 
                if tc.get('test_type') in type_filter
            ]
        
        # Filter by title keyword
        if 'title_keyword' in filters:
            keyword = filters['title_keyword'].lower()
            filtered_test_cases = [
                tc for tc in filtered_test_cases 
                if keyword in tc.get('title', '').lower()
            ]
        
        return filtered_test_cases
    
    def generate_test_case_summary(self, test_cases: List[Dict]) -> Dict:
        """
        Generate a summary of test cases
        """
        if not test_cases:
            return {
                'total_test_cases': 0,
                'priority_breakdown': {},
                'type_breakdown': {},
                'average_steps_per_test_case': 0
            }
        
        priority_breakdown = {}
        type_breakdown = {}
        total_steps = 0
        
        for test_case in test_cases:
            # Priority breakdown
            priority = test_case.get('priority', 'Medium')
            priority_breakdown[priority] = priority_breakdown.get(priority, 0) + 1
            
            # Type breakdown
            test_type = test_case.get('test_type', 'Functional')
            type_breakdown[test_type] = type_breakdown.get(test_type, 0) + 1
            
            # Count steps
            total_steps += len(test_case.get('steps', []))
        
        return {
            'total_test_cases': len(test_cases),
            'priority_breakdown': priority_breakdown,
            'type_breakdown': type_breakdown,
            'average_steps_per_test_case': total_steps / len(test_cases) if test_cases else 0
        }