# Azure DevOps Test Case Generator

A comprehensive Python script that automates the process of generating test cases from Azure DevOps Product Backlog Items (PBIs) using LLM analysis.

## Features

- **Retrieve PBIs**: Automatically fetches all PBIs from the current iteration in Azure DevOps
- **LLM Analysis**: Uses OpenAI to analyze PBI descriptions and acceptance criteria
- **Test Case Generation**: Creates comprehensive test cases covering happy path, edge cases, and error conditions
- **Auto-linking**: Automatically links generated test cases to their corresponding PBIs
- **Validation**: Validates test cases before import to ensure quality
- **Export Options**: Export test cases to JSON or CSV format
- **Filtering**: Filter test cases by priority and type
- **Dry Run Mode**: Test the script without creating actual test cases in Azure DevOps

## Prerequisites

- Python 3.7+
- Azure DevOps organization with PBIs
- OpenAI API key
- Azure DevOps Personal Access Token (PAT)

## Quick Start

### Option 1: Automated Setup (Recommended)

1. Clone this repository:
```bash
git clone https://github.com/robleekjr/azure-devops-test-case-generator.git
cd azure-devops-test-case-generator
```

2. Run the automated setup:
```bash
python setup_new_environment.py
```

3. Activate the virtual environment:
```bash
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

4. Edit the `.env` file with your actual values

5. Test the setup:
```bash
python test_new_environment.py
```

6. Run the script:
```bash
python main.py --dry-run
```

### Option 2: Manual Setup

1. Clone this repository
2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp env_example.txt .env
# Edit .env with your actual values
```

## Installation

1. Clone or download this repository
2. Install required dependencies:

```bash
pip install -r requirements.txt
```

3. Set up environment variables by copying `env_example.txt` to `.env` and filling in your values:

```bash
cp env_example.txt .env
```

4. Edit the `.env` file with your actual values:

```env
# Azure DevOps Configuration
AZURE_DEVOPS_ORG_URL=https://dev.azure.com/your-organization
AZURE_DEVOPS_PROJECT=your-project-name
AZURE_DEVOPS_PAT=your-personal-access-token

# OpenAI Configuration
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4
```

## Configuration

### Azure DevOps Setup

1. **Personal Access Token (PAT)**:
   - Go to Azure DevOps → User Settings → Personal Access Tokens
   - Create a new token with the following scopes:
     - Work Items (Read & Write)
     - Test Management (Read & Write)
     - Project and Team (Read)

2. **Organization URL**:
   - Format: `https://dev.azure.com/your-organization`
   - Replace `your-organization` with your actual organization name

3. **Project Name**:
   - Use the exact project name as it appears in Azure DevOps

### OpenAI Setup

1. **API Key**:
   - Sign up at [OpenAI](https://platform.openai.com/)
   - Generate an API key from your account settings
   - Add the key to your `.env` file

2. **Model Selection**:
   - Default: `gpt-4` (recommended for best results)
   - Alternative: `gpt-3.5-turbo` (faster, cheaper)

## Usage

### Basic Usage

Run the script to generate test cases for all PBIs in the current iteration:

```bash
python main.py
```

### Advanced Options

#### Dry Run (Preview Only)
Test the script without creating actual test cases in Azure DevOps:

```bash
python main.py --dry-run
```

#### Filter by PBI State
Generate test cases only for PBIs in specific states:

```bash
python main.py --filter-state "New"
python main.py --filter-state "Approved"
python main.py --filter-state "In Development"
```

Available states: `New`, `Approved`, `Review`, `Committed`, `In Development`, `Ready for Test Deployment`, `Ready for Testing`, `Testing`, `Done`, `Removed`

#### Export Test Cases
Export generated test cases to files:

```bash
python main.py --export-json
python main.py --export-csv
```

#### Combine Options
```bash
python main.py --dry-run --filter-state "New" --export-json
```

## File Structure

```
azure-devops-test-case-generator/
├── main.py                 # Main script
├── config.py              # Configuration settings
├── azure_devops_client.py # Azure DevOps API client
├── llm_analyzer.py        # OpenAI LLM integration
├── test_case_manager.py   # Test case management
├── setup_new_environment.py # Automated setup script
├── test_new_environment.py # Environment test script
├── requirements.txt       # Python dependencies
├── env_example.txt       # Environment variables template
├── .gitignore           # Git ignore file
└── README.md            # This file
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Make sure you're in the virtual environment and dependencies are installed
2. **Authentication Errors**: Check your Azure DevOps PAT and OpenAI API key
3. **Permission Errors**: Ensure your PAT has the required scopes
4. **Test Steps Not Appearing**: The script uses the correct Azure DevOps API format for test steps

### Testing

Test individual components:

```bash
python test_example.py
```

Test the environment setup:

```bash
python test_new_environment.py
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

