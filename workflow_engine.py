import json
import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime
from config import Config
from logger import AutomationLogger
from web_automation import WebAutomation
from api_client import APIClient
from data_processor import DataProcessor

class WorkflowEngine:
    def __init__(self, config: Config, logger: AutomationLogger):
        self.config = config
        self.logger = logger
        self.web_automation = WebAutomation(config, logger)
        self.api_client = APIClient(config, logger)
        self.data_processor = DataProcessor(logger)
        self.workflows = {}
    
    def load_workflow(self, workflow_file: str) -> bool:
        """Load workflow configuration from JSON file"""
        try:
            with open(workflow_file, 'r') as f:
                workflow_config = json.load(f)
            
            workflow_id = workflow_config.get('id', str(uuid.uuid4()))
            self.workflows[workflow_id] = workflow_config
            
            self.logger.info(f"Workflow loaded: {workflow_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to load workflow from {workflow_file}", exception=e)
            return False
    
    def execute_workflow(self, workflow_id: str) -> Dict[str, Any]:
        """Execute a loaded workflow"""
        if workflow_id not in self.workflows:
            error_msg = f"Workflow {workflow_id} not found"
            self.logger.error(error_msg)
            return {"success": False, "error": error_msg}
        
        workflow = self.workflows[workflow_id]
        task_id = f"{workflow_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.logger.info(f"Starting workflow execution: {workflow.get('name', workflow_id)}", task_id)
        
        results = {
            "workflow_id": workflow_id,
            "task_id": task_id,
            "start_time": datetime.now().isoformat(),
            "steps": [],
            "success": True,
            "data": {}
        }
        
        try:
            # Execute workflow steps
            for i, step in enumerate(workflow.get('steps', [])):
                step_result = self._execute_step(step, i, task_id, results["data"])
                results["steps"].append(step_result)
                
                if not step_result["success"]:
                    results["success"] = False
                    self.logger.error(f"Workflow failed at step {i}: {step.get('name', 'unnamed')}", task_id)
                    break
                
                # Store step data for next steps
                if "data" in step_result:
                    results["data"].update(step_result["data"])
            
            results["end_time"] = datetime.now().isoformat()
            
            if results["success"]:
                self.logger.info(f"Workflow completed successfully: {workflow_id}", task_id)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Workflow execution failed: {workflow_id}", task_id, e)
            results["success"] = False
            results["error"] = str(e)
            results["end_time"] = datetime.now().isoformat()
            return results
        
        finally:
            # Cleanup
            if self.web_automation.driver:
                self.web_automation.close_driver()
    
    def _execute_step(self, step: Dict[str, Any], step_index: int, task_id: str, 
                     previous_data: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single workflow step"""
        step_type = step.get('type')
        step_name = step.get('name', f'Step {step_index + 1}')
        
        self.logger.info(f"Executing step: {step_name} ({step_type})", task_id)
        
        step_result = {
            "step_index": step_index,
            "name": step_name,
            "type": step_type,
            "success": False,
            "start_time": datetime.now().isoformat()
        }
        
        try:
            if step_type == 'web_navigation':
                success = self._execute_web_navigation(step, task_id)
                step_result["success"] = success
                
            elif step_type == 'web_login':
                success = self._execute_web_login(step, task_id)
                step_result["success"] = success
                
            elif step_type == 'web_data_extraction':
                data = self._execute_web_data_extraction(step, task_id)
                step_result["success"] = data is not None
                step_result["data"] = {"web_data": data}
                
            elif step_type == 'api_request':
                data = self._execute_api_request(step, task_id, previous_data)
                step_result["success"] = data is not None
                step_result["data"] = {"api_data": data}
                
            elif step_type == 'data_processing':
                processed_data = self._execute_data_processing(step, task_id, previous_data)
                step_result["success"] = processed_data is not None
                step_result["data"] = {"processed_data": processed_data}
                
            elif step_type == 'form_submission':
                success = self._execute_form_submission(step, task_id, previous_data)
                step_result["success"] = success
                
            else:
                self.logger.error(f"Unknown step type: {step_type}", task_id)
                step_result["error"] = f"Unknown step type: {step_type}"
            
            step_result["end_time"] = datetime.now().isoformat()
            return step_result
            
        except Exception as e:
            self.logger.error(f"Step execution failed: {step_name}", task_id, e)
            step_result["success"] = False
            step_result["error"] = str(e)
            step_result["end_time"] = datetime.now().isoformat()
            return step_result
    
    def _execute_web_navigation(self, step: Dict[str, Any], task_id: str) -> bool:
        """Execute web navigation step"""
        if not self.web_automation.driver:
            if not self.web_automation.setup_driver():
                return False
        
        url = step.get('url')
        if not url:
            self.logger.error("No URL specified for web navigation", task_id)
            return False
        
        return self.web_automation.navigate_to_url(url, task_id)
    
    def _execute_web_login(self, step: Dict[str, Any], task_id: str) -> bool:
        """Execute web login step"""
        username = step.get('username')
        password = step.get('password')
        username_selector = step.get('username_selector')
        password_selector = step.get('password_selector')
        submit_selector = step.get('submit_selector')
        
        if not all([username, password, username_selector, password_selector, submit_selector]):
            self.logger.error("Missing required login parameters", task_id)
            return False
        
        return self.web_automation.login(
            username, password, username_selector, 
            password_selector, submit_selector, task_id
        )
    
    def _execute_web_data_extraction(self, step: Dict[str, Any], task_id: str) -> Optional[Dict[str, Any]]:
        """Execute web data extraction step"""
        extraction_type = step.get('extraction_type', 'fields')
        
        if extraction_type == 'fields':
            selectors = step.get('selectors', {})
            if not selectors:
                self.logger.error("No selectors specified for field extraction", task_id)
                return None
            return self.web_automation.extract_data(selectors, task_id)
            
        elif extraction_type == 'table':
            table_selector = step.get('table_selector')
            if not table_selector:
                self.logger.error("No table selector specified", task_id)
                return None
            return self.web_automation.extract_table_data(table_selector, task_id)
        
        else:
            self.logger.error(f"Unknown extraction type: {extraction_type}", task_id)
            return None
    
    def _execute_api_request(self, step: Dict[str, Any], task_id: str, 
                           previous_data: Dict[str, Any]) -> Optional[Any]:
        """Execute API request step"""
        method = step.get('method', 'GET').upper()
        url = step.get('url')
        
        if not url:
            self.logger.error("No URL specified for API request", task_id)
            return None
        
        # Set authentication if provided
        if 'auth_token' in step:
            self.api_client.set_auth_token(step['auth_token'])
        elif 'api_key' in step:
            self.api_client.set_api_key(step['api_key'], step.get('api_key_header', 'X-API-Key'))
        
        # Prepare request data
        data = step.get('data', {})
        headers = step.get('headers', {})
        
        # Replace placeholders with previous step data
        data = self._replace_placeholders(data, previous_data)
        
        if method == 'GET':
            return self.api_client.get(url, params=data, headers=headers, task_id=task_id)
        elif method == 'POST':
            return self.api_client.post(url, data=data, headers=headers, task_id=task_id)
        elif method == 'PUT':
            return self.api_client.put(url, data=data, headers=headers, task_id=task_id)
        elif method == 'DELETE':
            return self.api_client.delete(url, headers=headers, task_id=task_id)
        else:
            self.logger.error(f"Unsupported HTTP method: {method}", task_id)
            return None
    
    def _execute_data_processing(self, step: Dict[str, Any], task_id: str, 
                               previous_data: Dict[str, Any]) -> Optional[Any]:
        """Execute data processing step"""
        operation = step.get('operation')
        
        if operation == 'merge':
            web_data = previous_data.get('web_data', {})
            api_data = previous_data.get('api_data', [])
            merge_key = step.get('merge_key')
            return self.data_processor.merge_data_sources(web_data, api_data, merge_key, task_id)
            
        elif operation == 'filter':
            data = previous_data.get('api_data', [])
            filters = step.get('filters', {})
            return self.data_processor.filter_data(data, filters, task_id)
            
        elif operation == 'aggregate':
            data = previous_data.get('api_data', [])
            group_by = step.get('group_by')
            aggregations = step.get('aggregations', {})
            return self.data_processor.aggregate_data(data, group_by, aggregations, task_id)
            
        elif operation == 'save_json':
            data = previous_data
            filename = step.get('filename', f'output_{task_id}.json')
            success = self.data_processor.save_to_json(data, filename, task_id)
            return {"saved": success, "filename": filename}
            
        elif operation == 'save_csv':
            data = previous_data.get('api_data', [])
            filename = step.get('filename', f'output_{task_id}.csv')
            success = self.data_processor.save_to_csv(data, filename, task_id)
            return {"saved": success, "filename": filename}
        
        else:
            self.logger.error(f"Unknown data processing operation: {operation}", task_id)
            return None
    
    def _execute_form_submission(self, step: Dict[str, Any], task_id: str, 
                               previous_data: Dict[str, Any]) -> bool:
        """Execute form submission step"""
        form_data = step.get('form_data', {})
        submit_selector = step.get('submit_selector')
        
        # Replace placeholders with previous step data
        form_data = self._replace_placeholders(form_data, previous_data)
        
        # Fill form
        if not self.web_automation.fill_form(form_data, task_id):
            return False
        
        # Submit form if selector provided
        if submit_selector:
            return self.web_automation.click_element(submit_selector, task_id)
        
        return True
    
    def _replace_placeholders(self, data: Any, previous_data: Dict[str, Any]) -> Any:
        """Replace placeholders in data with values from previous steps"""
        if isinstance(data, dict):
            return {k: self._replace_placeholders(v, previous_data) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._replace_placeholders(item, previous_data) for item in data]
        elif isinstance(data, str) and data.startswith('{{') and data.endswith('}}'):
            # Extract placeholder key
            key = data[2:-2].strip()
            return self._get_nested_value(previous_data, key)
        else:
            return data
    
    def _get_nested_value(self, data: Dict[str, Any], key: str) -> Any:
        """Get nested value from dictionary using dot notation"""
        keys = key.split('.')
        value = data
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return None
        
        return value