import requests
import json
from typing import List, Dict, Optional
from config import Config

class AzureDevOpsClient:
    def __init__(self):
        self.org_url = Config.AZURE_DEVOPS_ORG_URL
        self.project = Config.AZURE_DEVOPS_PROJECT
        self.pat = Config.AZURE_DEVOPS_PAT
        self.headers = {
            'Authorization': f'Basic {self._encode_pat()}',
            'Content-Type': 'application/json'
        }
    
    def _encode_pat(self) -> str:
        """Encode PAT for Basic Authentication"""
        import base64
        credentials = f":{self.pat}"
        return base64.b64encode(credentials.encode()).decode()
    
    def get_current_iteration(self) -> Optional[Dict]:
        """Get the current iteration/iteration path"""
        url = f"{self.org_url}/{self.project}/_apis/work/teamsettings/iterations?api-version=7.0"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            iterations = response.json()['value']
            # Get the current iteration (you might need to adjust this logic based on your setup)
            current_iteration = None
            for iteration in iterations:
                if iteration.get('attributes', {}).get('timeFrame') == 'current':
                    current_iteration = iteration
                    break
            
            return current_iteration
        except requests.exceptions.RequestException as e:
            print(f"Error getting current iteration: {e}")
            return None
    
    def get_pbis_in_iteration(self, iteration_path: str) -> List[Dict]:
        """Get all PBIs in the specified iteration"""
        url = f"{self.org_url}/{self.project}/_apis/wit/wiql?api-version=7.0"
        
        # WIQL query to get PBIs in the current iteration
        query = {
            "query": f"""
                SELECT [System.Id], [System.Title], [System.Description], [Microsoft.VSTS.Common.AcceptanceCriteria]
                FROM WorkItems
                WHERE [System.TeamProject] = '{self.project}'
                AND [System.IterationPath] = '{iteration_path}'
                AND [System.WorkItemType] = 'Product Backlog Item'
                ORDER BY [System.Id]
            """
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=query)
            response.raise_for_status()
            
            work_items = response.json()['workItems']
            pbis = []
            
            for work_item in work_items:
                pbi_details = self.get_work_item_details(work_item['id'])
                if pbi_details:
                    pbis.append(pbi_details)
            
            return pbis
        except requests.exceptions.RequestException as e:
            print(f"Error getting PBIs: {e}")
            return []
    
    def get_work_item_details(self, work_item_id: int) -> Optional[Dict]:
        """Get detailed information about a specific work item"""
        url = f"{self.org_url}/{self.project}/_apis/wit/workItems/{work_item_id}?api-version=7.0"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            work_item = response.json()
            
            # Extract relevant fields
            pbi_data = {
                'id': work_item['id'],
                'title': work_item['fields'].get('System.Title', ''),
                'description': work_item['fields'].get('System.Description', ''),
                'acceptance_criteria': work_item['fields'].get('Microsoft.VSTS.Common.AcceptanceCriteria', ''),
                'state': work_item['fields'].get('System.State', ''),
                'assigned_to': work_item['fields'].get('System.AssignedTo', {}).get('displayName', ''),
                'created_date': work_item['fields'].get('System.CreatedDate', ''),
                'url': work_item['_links']['html']['href']
            }
            
            return pbi_data
        except requests.exceptions.RequestException as e:
            print(f"Error getting work item {work_item_id}: {e}")
            return None
    
    def create_test_case(self, test_case_data: Dict, pbi_id: int) -> Optional[Dict]:
        """Create a test case in Azure DevOps"""
        url = f"{self.org_url}/{self.project}/_apis/wit/workItems/$Test%20Case?api-version=7.0"
        
        # Clean and validate test case data
        title = test_case_data.get('title', '').strip()
        description = test_case_data.get('description', '').strip()
        steps = test_case_data.get('steps', [])
        expected_results = test_case_data.get('expected_results', [])
        priority = test_case_data.get('priority', 'Medium')
        
        # Validate required fields
        if not title:
            print("Error: Test case title is required")
            return None
        
        if not steps or not expected_results:
            print("Error: Test case must have steps and expected results")
            return None
        
        # Prepare test case data with better error handling
        test_case_body = [
            {
                "op": "add",
                "path": "/fields/System.Title",
                "value": title[:255]  # Limit title length
            }
        ]
        
        # Add description if provided
        if description:
            test_case_body.append({
                "op": "add",
                "path": "/fields/System.Description",
                "value": description
            })
        
        # Add test steps using the correct field name and format
        try:
            formatted_steps = self._format_test_steps(steps, expected_results)
            
            # Use the correct field name for test steps according to Azure DevOps API
            test_case_body.append({
                "op": "add",
                "path": "/fields/Microsoft.VSTS.TCM.Steps",
                "value": formatted_steps
            })
            
            print(f"Debug: Adding test steps with length: {len(formatted_steps)}")
            print(f"Debug: Steps preview: {formatted_steps[:200]}...")
            
        except Exception as e:
            print(f"Error formatting test steps: {e}")
            return None
        
        # Add priority
        test_case_body.append({
            "op": "add",
            "path": "/fields/Microsoft.VSTS.Common.Priority",
            "value": self._map_priority(priority)
        })
        
        # Use correct content type for work item creation
        headers = self.headers.copy()
        headers['Content-Type'] = 'application/json-patch+json'
        
        try:
            response = requests.post(url, headers=headers, json=test_case_body)
            
            if response.status_code == 400:
                # Try to get more detailed error information
                error_details = response.json()
                print(f"Bad Request Error Details: {json.dumps(error_details, indent=2)}")
                return None
            
            response.raise_for_status()
            
            test_case = response.json()
            
            # Link the test case to the PBI
            self._link_test_case_to_pbi(test_case['id'], pbi_id)
            
            return test_case
        except requests.exceptions.RequestException as e:
            print(f"Error creating test case: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_details = e.response.json()
                    print(f"Error Details: {json.dumps(error_details, indent=2)}")
                except:
                    print(f"Response Text: {e.response.text}")
            return None
    
    def _format_test_steps(self, steps: List[str], expected_results: List[str]) -> str:
        """Format test steps for Azure DevOps using the correct format"""
        try:
            # According to Azure DevOps API documentation, test steps should be in XML format
            # with specific structure for steps and expected results
            formatted_steps = "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<steps id=\"0\" last=\"0\">\n"
            
            for i, (step, expected) in enumerate(zip(steps, expected_results), 1):
                # Clean and validate step data
                step_text = str(step).strip() if step else ""
                expected_text = str(expected).strip() if expected else ""
                
                if not step_text:
                    print(f"Warning: Empty step {i}, skipping")
                    continue
                
                # Escape XML characters
                step_text = step_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;")
                expected_text = expected_text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;")
                
                # Format according to Azure DevOps test step XML structure
                formatted_steps += f"  <step id=\"{i}\" type=\"ActionStep\">\n"
                formatted_steps += f"    <parameterizedString isformatted=\"true\">{step_text}</parameterizedString>\n"
                formatted_steps += f"    <parameterizedString isformatted=\"true\">{expected_text}</parameterizedString>\n"
                formatted_steps += f"  </step>\n"
            
            formatted_steps += "</steps>"
            
            if not formatted_steps or formatted_steps == "<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<steps id=\"0\" last=\"0\">\n</steps>":
                raise ValueError("No valid steps found")
            
            return formatted_steps
        except Exception as e:
            print(f"Error in _format_test_steps: {e}")
            raise
    
    def _map_priority(self, priority: str) -> int:
        """Map priority string to Azure DevOps priority number"""
        priority_map = {
            'High': 1,
            'Medium': 2,
            'Low': 3
        }
        return priority_map.get(priority, 2)
    
    def _link_test_case_to_pbi(self, test_case_id: int, pbi_id: int):
        """Link a test case to a PBI"""
        url = f"{self.org_url}/{self.project}/_apis/wit/workItems/{test_case_id}?api-version=7.0"
        
        link_body = [
            {
                "op": "add",
                "path": "/relations/-",
                "value": {
                    "rel": "Microsoft.VSTS.Common.TestedBy-Reverse",
                    "url": f"{self.org_url}/{self.project}/_apis/wit/workItems/{pbi_id}",
                    "attributes": {
                        "comment": "Linked test case"
                    }
                }
            }
        ]
        
        # Use correct content type for work item updates
        headers = self.headers.copy()
        headers['Content-Type'] = 'application/json-patch+json'
        
        try:
            response = requests.patch(url, headers=headers, json=link_body)
            response.raise_for_status()
            print(f"Successfully linked test case {test_case_id} to PBI {pbi_id}")
        except requests.exceptions.RequestException as e:
            print(f"Error linking test case to PBI: {e}")
    
    def get_test_cases_for_pbi(self, pbi_id: int) -> List[Dict]:
        """Get all test cases linked to a specific PBI"""
        url = f"{self.org_url}/{self.project}/_apis/wit/workItems/{pbi_id}?$expand=relations&api-version=7.0"
        
        try:
            response = requests.get(url, headers=self.headers)
            response.raise_for_status()
            
            work_item = response.json()
            test_cases = []
            
            if 'relations' in work_item:
                for relation in work_item['relations']:
                    if relation['rel'] == 'Microsoft.VSTS.Common.TestedBy-Reverse':
                        # Extract test case ID from URL
                        test_case_id = relation['url'].split('/')[-1]
                        test_case_details = self.get_work_item_details(int(test_case_id))
                        if test_case_details:
                            test_cases.append(test_case_details)
            
            return test_cases
        except requests.exceptions.RequestException as e:
            print(f"Error getting test cases for PBI {pbi_id}: {e}")
            return [] 