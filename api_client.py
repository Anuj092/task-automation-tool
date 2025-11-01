import requests
import time
import json
from typing import Dict, Any, Optional, List
from config import Config
from logger import AutomationLogger

class APIClient:
    def __init__(self, config: Config, logger: AutomationLogger):
        self.config = config
        self.logger = logger
        self.session = requests.Session()
        self.base_headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'Task-Automation-Tool/1.0'
        }
    
    def set_auth_token(self, token: str, auth_type: str = "Bearer"):
        """Set authentication token for API requests"""
        self.base_headers['Authorization'] = f"{auth_type} {token}"
        self.logger.info("Authentication token set")
    
    def set_api_key(self, api_key: str, header_name: str = "X-API-Key"):
        """Set API key for requests"""
        self.base_headers[header_name] = api_key
        self.logger.info(f"API key set in header: {header_name}")
    
    def get(self, url: str, params: Dict[str, Any] = None, headers: Dict[str, str] = None, 
            task_id: str = None) -> Optional[Dict[str, Any]]:
        """Make GET request with retry logic"""
        return self._make_request('GET', url, params=params, headers=headers, task_id=task_id)
    
    def post(self, url: str, data: Dict[str, Any] = None, headers: Dict[str, str] = None, 
             task_id: str = None) -> Optional[Dict[str, Any]]:
        """Make POST request with retry logic"""
        return self._make_request('POST', url, json=data, headers=headers, task_id=task_id)
    
    def put(self, url: str, data: Dict[str, Any] = None, headers: Dict[str, str] = None, 
            task_id: str = None) -> Optional[Dict[str, Any]]:
        """Make PUT request with retry logic"""
        return self._make_request('PUT', url, json=data, headers=headers, task_id=task_id)
    
    def delete(self, url: str, headers: Dict[str, str] = None, 
               task_id: str = None) -> Optional[Dict[str, Any]]:
        """Make DELETE request with retry logic"""
        return self._make_request('DELETE', url, headers=headers, task_id=task_id)
    
    def _make_request(self, method: str, url: str, **kwargs) -> Optional[Dict[str, Any]]:
        """Make HTTP request with retry logic and error handling"""
        task_id = kwargs.pop('task_id', None)
        headers = kwargs.pop('headers', {})
        
        # Merge with base headers
        request_headers = {**self.base_headers, **headers}
        kwargs['headers'] = request_headers
        
        for attempt in range(self.config.api.retry_attempts):
            try:
                self.logger.debug(f"Making {method} request to {url} (attempt {attempt + 1})", task_id)
                
                response = self.session.request(
                    method=method,
                    url=url,
                    timeout=self.config.api.timeout,
                    **kwargs
                )
                
                # Log response status
                self.logger.debug(f"Response status: {response.status_code}", task_id)
                
                if response.status_code >= 200 and response.status_code < 300:
                    try:
                        result = response.json()
                        self.logger.info(f"Successful {method} request to {url}", task_id)
                        return result
                    except json.JSONDecodeError:
                        # Return text content if not JSON
                        return {"content": response.text, "status_code": response.status_code}
                
                elif response.status_code >= 400:
                    self.logger.warning(f"HTTP {response.status_code} error for {url}", task_id)
                    if attempt < self.config.api.retry_attempts - 1:
                        time.sleep(self.config.api.retry_delay)
                        continue
                    else:
                        return {"error": f"HTTP {response.status_code}", "message": response.text}
                
            except requests.exceptions.Timeout:
                self.logger.warning(f"Request timeout for {url} (attempt {attempt + 1})", task_id)
                if attempt < self.config.api.retry_attempts - 1:
                    time.sleep(self.config.api.retry_delay)
                else:
                    self.logger.error(f"All attempts failed due to timeout: {url}", task_id)
                    return {"error": "timeout", "message": "Request timed out"}
            
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request exception for {url} (attempt {attempt + 1}): {str(e)}", task_id)
                if attempt < self.config.api.retry_attempts - 1:
                    time.sleep(self.config.api.retry_delay)
                else:
                    self.logger.error(f"All attempts failed: {url}", task_id, e)
                    return {"error": "request_failed", "message": str(e)}
        
        return None
    
    def fetch_paginated_data(self, base_url: str, page_param: str = "page", 
                           size_param: str = "size", page_size: int = 100, 
                           max_pages: int = None, task_id: str = None) -> List[Dict[str, Any]]:
        """Fetch all data from paginated API endpoint"""
        all_data = []
        page = 1
        
        while True:
            if max_pages and page > max_pages:
                break
                
            params = {page_param: page, size_param: page_size}
            response = self.get(base_url, params=params, task_id=task_id)
            
            if not response or 'error' in response:
                self.logger.error(f"Failed to fetch page {page}", task_id)
                break
            
            # Extract data (adjust based on API response structure)
            page_data = response.get('data', response.get('results', []))
            if not page_data:
                break
            
            all_data.extend(page_data)
            self.logger.info(f"Fetched page {page} with {len(page_data)} items", task_id)
            
            # Check if there are more pages
            if len(page_data) < page_size:
                break
                
            page += 1
        
        self.logger.info(f"Total items fetched: {len(all_data)}", task_id)
        return all_data
    
    def batch_requests(self, requests_data: List[Dict[str, Any]], 
                       task_id: str = None) -> List[Dict[str, Any]]:
        """Execute multiple API requests in batch"""
        results = []
        
        for i, request_data in enumerate(requests_data):
            method = request_data.get('method', 'GET').upper()
            url = request_data['url']
            data = request_data.get('data')
            headers = request_data.get('headers', {})
            
            self.logger.info(f"Executing batch request {i+1}/{len(requests_data)}", task_id)
            
            if method == 'GET':
                result = self.get(url, params=data, headers=headers, task_id=task_id)
            elif method == 'POST':
                result = self.post(url, data=data, headers=headers, task_id=task_id)
            elif method == 'PUT':
                result = self.put(url, data=data, headers=headers, task_id=task_id)
            elif method == 'DELETE':
                result = self.delete(url, headers=headers, task_id=task_id)
            else:
                result = {"error": "unsupported_method", "message": f"Method {method} not supported"}
            
            results.append({
                "request_index": i,
                "url": url,
                "method": method,
                "result": result
            })
        
        self.logger.info(f"Batch requests completed: {len(results)} requests processed", task_id)
        return results