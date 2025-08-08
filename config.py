import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # Azure DevOps Configuration
    AZURE_DEVOPS_ORG_URL = os.getenv('AZURE_DEVOPS_ORG_URL')
    AZURE_DEVOPS_PROJECT = os.getenv('AZURE_DEVOPS_PROJECT')
    AZURE_DEVOPS_PAT = os.getenv('AZURE_DEVOPS_PAT')
    
    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-4')
    
    # Test Case Configuration
    TEST_CASE_TEMPLATE = {
        "title": "",
        "description": "",
        "steps": [],
        "expected_results": [],
        "priority": "Medium",
        "automated": False
    }
    
    # LLM Analysis Configuration
    ANALYSIS_PROMPT_TEMPLATE = """
    You are an expert Test Analyst. Analyze the following Product Backlog Item (PBI) and create 1-3 comprehensive test cases that provide maximum coverage.
    
    PBI Title: {title}
    PBI Description: {description}
    Acceptance Criteria: {acceptance_criteria}
    
    IMPORTANT: Create only 1-3 test cases per PBI. Focus on comprehensive coverage rather than many small test cases.
    
    Create test cases that cover:
    1. **Primary functionality** - The main happy path and core business logic
    2. **Critical edge cases** - Important boundary conditions and error scenarios
    3. **Integration points** - If applicable, how this feature interacts with other systems
    
    For each test case, provide:
    - Test case title (clear and descriptive)
    - Description (comprehensive explanation of what is being tested)
    - Test steps (detailed, actionable steps that cover multiple scenarios)
    - Expected results (specific, measurable outcomes for each step)
    - Priority (High/Medium/Low based on business impact)
    - Test type (Functional/Integration/Performance/Security)
    
    Guidelines:
    - Each test case should cover multiple related scenarios
    - Focus on business-critical functionality first
    - Include data validation, error handling, and edge cases within each test case
    - Make test cases comprehensive enough to catch major issues
    - Prioritize test cases that would catch the most important defects
    - DO NOT prefix steps with "Step 1:", "Step 2:", etc. - just provide the step content directly
    - DO NOT prefix expected results with "Expected result 1:", "Expected result 2:", etc. - just provide the expected result content directly
    
    Return the response in JSON format with the following structure:
    {{
        "test_cases": [
            {{
                "title": "Comprehensive test case title",
                "description": "Detailed description covering multiple scenarios",
                "steps": ["Navigate to the login page", "Enter valid credentials", "Click the login button", ...],
                "expected_results": ["Login page loads successfully", "Credentials are accepted", "User is redirected to dashboard", ...],
                "priority": "High|Medium|Low",
                "test_type": "Functional|Integration|Performance|Security"
            }}
        ]
    }}
    
    Remember: Quality over quantity. Create 1-3 comprehensive test cases that provide excellent coverage.
    """