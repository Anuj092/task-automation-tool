# Task Automation Tool

A Python-based solution for automating repetitive business workflows including data extraction, report generation, and form submissions.

## Features

- **Web Automation**: Selenium-based web scraping and interaction
- **API Integration**: REST API client with retry logic and error handling
- **Data Processing**: JSON/CSV data manipulation and merging
- **Workflow Engine**: Configurable workflow execution
- **Robust Logging**: Detailed logging and error tracking
- **Retry Logic**: Automatic retry mechanisms for reliability

## Tech Stack

- Python 3.8+
- Selenium WebDriver
- Requests (REST API client)
- Pandas (data processing)
- Pydantic (configuration validation)

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd task-automation-tool
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Chrome WebDriver (handled automatically by webdriver-manager)

## Configuration

Edit `config.json` to customize settings:

```json
{
  "web": {
    "headless": true,
    "timeout": 30,
    "retry_attempts": 3,
    "retry_delay": 2
  },
  "api": {
    "timeout": 30,
    "retry_attempts": 3,
    "retry_delay": 1
  },
  "logging": {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file_path": "logs/automation.log"
  }
}
```

## Usage

### Basic Usage

Run a workflow:
```bash
python main.py --workflow examples/sample_workflow.json
```

Enable verbose logging:
```bash
python main.py --workflow examples/sample_workflow.json --verbose
```

Use custom config:
```bash
python main.py --workflow examples/sample_workflow.json --config my_config.json
```

### Workflow Configuration

Workflows are defined in JSON format with the following structure:

```json
{
  "id": "unique_workflow_id",
  "name": "Workflow Name",
  "description": "Workflow description",
  "version": "1.0",
  "steps": [
    {
      "name": "Step Name",
      "type": "step_type",
      // step-specific parameters
    }
  ]
}
```

### Supported Step Types

#### Web Navigation
```json
{
  "name": "Navigate to Page",
  "type": "web_navigation",
  "url": "https://example.com"
}
```

#### Web Login
```json
{
  "name": "Login",
  "type": "web_login",
  "username": "your_username",
  "password": "your_password",
  "username_selector": "#username",
  "password_selector": "#password",
  "submit_selector": "#login-button"
}
```

#### Data Extraction
```json
{
  "name": "Extract Data",
  "type": "web_data_extraction",
  "extraction_type": "fields",
  "selectors": {
    "field1": ".selector1",
    "field2": ".selector2"
  }
}
```

#### API Request
```json
{
  "name": "API Call",
  "type": "api_request",
  "method": "GET",
  "url": "https://api.example.com/data",
  "auth_token": "your_token",
  "headers": {
    "Accept": "application/json"
  }
}
```

#### Form Submission
```json
{
  "name": "Submit Form",
  "type": "form_submission",
  "form_data": {
    "#field1": "{{api_data.value1}}",
    "#field2": "{{web_data.value2}}"
  },
  "submit_selector": "#submit-button"
}
```

#### Data Processing
```json
{
  "name": "Process Data",
  "type": "data_processing",
  "operation": "save_json",
  "filename": "output/results.json"
}
```

## Examples

The `examples/` directory contains sample workflows:

- `sample_workflow.json`: Basic data extraction and merging
- `form_submission_workflow.json`: Automated form filling
- `table_extraction_workflow.json`: Table data extraction and processing

## Output

- Results are saved in JSON format with detailed execution information
- Logs are written to `logs/automation.log`
- Data files are saved to the `output/` directory

## Error Handling

The tool includes comprehensive error handling:

- Automatic retries for failed operations
- Detailed error logging
- Graceful failure handling
- Error result preservation

## Development

### Project Structure

```
task-automation-tool/
├── main.py                 # Entry point
├── config.py              # Configuration management
├── logger.py              # Logging utilities
├── web_automation.py      # Selenium web automation
├── api_client.py          # REST API client
├── data_processor.py      # Data processing utilities
├── workflow_engine.py     # Workflow execution engine
├── requirements.txt       # Dependencies
├── config.json           # Default configuration
├── examples/             # Sample workflows
└── README.md            # This file
```

### Adding New Step Types

1. Add step execution logic to `workflow_engine.py`
2. Update the `_execute_step` method
3. Add corresponding methods for the new step type
4. Update documentation

## License

This project is licensed under the MIT License.