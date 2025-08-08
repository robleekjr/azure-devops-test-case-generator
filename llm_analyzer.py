import json
from openai import OpenAI
from typing import List, Dict, Optional
from config import Config

class LLMAnalyzer:
    def __init__(self):
        self.client = OpenAI(api_key=Config.OPENAI_API_KEY)
        self.model = Config.OPENAI_MODEL
    
    def analyze_pbi_and_generate_test_cases(self, pbi_data: Dict) -> List[Dict]:
        """
        Analyze a PBI and generate test cases using LLM
        """
        try:
            # Prepare the prompt with PBI information
            prompt = Config.ANALYSIS_PROMPT_TEMPLATE.format(
                title=pbi_data['title'],
                description=pbi_data['description'],
                acceptance_criteria=pbi_data['acceptance_criteria']
            )
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert Test Analyst with deep knowledge of software testing methodologies, test case design, and quality assurance processes."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            # Extract and parse the response
            content = response.choices[0].message.content
            
            # Try to parse JSON response
            try:
                # Clean up the response to extract JSON
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                
                if json_start != -1 and json_end != 0:
                    json_content = content[json_start:json_end]
                    parsed_response = json.loads(json_content)
                    
                    if 'test_cases' in parsed_response:
                        return self._validate_and_clean_test_cases(parsed_response['test_cases'])
                    else:
                        print("Warning: No 'test_cases' key found in LLM response")
                        return []
                else:
                    print("Warning: Could not find JSON in LLM response")
                    return []
                    
            except json.JSONDecodeError as e:
                print(f"Error parsing LLM response as JSON: {e}")
                print(f"Raw response: {content}")
                return []
                
        except Exception as e:
            print(f"Error in LLM analysis: {e}")
            return []
    
    def _validate_and_clean_test_cases(self, test_cases: List[Dict]) -> List[Dict]:
        """
        Validate and clean test cases to ensure they meet Azure DevOps requirements
        """
        cleaned_test_cases = []
        
        for test_case in test_cases:
            # Ensure required fields exist
            if not test_case.get('title'):
                continue
                
            # Clean and validate the test case
            cleaned_test_case = {
                'title': test_case.get('title', '').strip(),
                'description': test_case.get('description', '').strip(),
                'steps': self._clean_steps(test_case.get('steps', [])),
                'expected_results': self._clean_expected_results(test_case.get('expected_results', [])),
                'priority': self._validate_priority(test_case.get('priority', 'Medium')),
                'test_type': test_case.get('test_type', 'Functional')
            }
            
            # Only add if we have valid steps and expected results
            if cleaned_test_case['steps'] and cleaned_test_case['expected_results']:
                cleaned_test_cases.append(cleaned_test_case)
        
        return cleaned_test_cases
    
    def _clean_steps(self, steps: List[str]) -> List[str]:
        """Clean and validate test steps"""
        if not isinstance(steps, list):
            return []
        
        cleaned_steps = []
        for step in steps:
            if isinstance(step, str) and step.strip():
                cleaned_steps.append(step.strip())
        
        return cleaned_steps
    
    def _clean_expected_results(self, expected_results: List[str]) -> List[str]:
        """Clean and validate expected results"""
        if not isinstance(expected_results, list):
            return []
        
        cleaned_results = []
        for result in expected_results:
            if isinstance(result, str) and result.strip():
                cleaned_results.append(result.strip())
        
        return cleaned_results
    
    def _validate_priority(self, priority: str) -> str:
        """Validate and normalize priority values"""
        valid_priorities = ['High', 'Medium', 'Low']
        priority = priority.strip() if isinstance(priority, str) else 'Medium'
        
        if priority in valid_priorities:
            return priority
        else:
            return 'Medium'
    
    def analyze_multiple_pbis(self, pbis: List[Dict]) -> Dict[int, List[Dict]]:
        """
        Analyze multiple PBIs and generate test cases for each
        Returns a dictionary mapping PBI ID to list of test cases
        """
        results = {}
        
        for pbi in pbis:
            print(f"Analyzing PBI {pbi['id']}: {pbi['title']}")
            
            test_cases = self.analyze_pbi_and_generate_test_cases(pbi)
            results[pbi['id']] = test_cases
            
            print(f"Generated {len(test_cases)} test cases for PBI {pbi['id']}")
        
        return results
    
    def get_analysis_summary(self, pbis: List[Dict], test_cases_by_pbi: Dict[int, List[Dict]]) -> Dict:
        """
        Generate a summary of the analysis
        """
        total_pbis = len(pbis)
        total_test_cases = sum(len(test_cases) for test_cases in test_cases_by_pbi.values())
        
        priority_breakdown = {'High': 0, 'Medium': 0, 'Low': 0}
        type_breakdown = {'Functional': 0, 'Integration': 0, 'Performance': 0, 'Security': 0}
        
        for test_cases in test_cases_by_pbi.values():
            for test_case in test_cases:
                priority = test_case.get('priority', 'Medium')
                test_type = test_case.get('test_type', 'Functional')
                
                if priority in priority_breakdown:
                    priority_breakdown[priority] += 1
                
                if test_type in type_breakdown:
                    type_breakdown[test_type] += 1
        
        return {
            'total_pbis': total_pbis,
            'total_test_cases': total_test_cases,
            'average_test_cases_per_pbi': total_test_cases / total_pbis if total_pbis > 0 else 0,
            'priority_breakdown': priority_breakdown,
            'type_breakdown': type_breakdown
        } 