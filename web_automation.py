from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import time
from typing import Dict, List, Any, Optional
from config import Config
from logger import AutomationLogger

class WebAutomation:
    def __init__(self, config: Config, logger: AutomationLogger):
        self.config = config
        self.logger = logger
        self.driver = None
        self.wait = None
    
    def setup_driver(self):
        """Initialize Chrome WebDriver with configuration"""
        try:
            chrome_options = Options()
            
            if self.config.web.headless:
                chrome_options.add_argument("--headless")
            
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--window-size=1920,1080")
            chrome_options.add_argument("--disable-web-security")
            chrome_options.add_argument("--allow-running-insecure-content")
            
            # Try to get the Chrome driver
            try:
                service = Service(ChromeDriverManager().install())
                self.driver = webdriver.Chrome(service=service, options=chrome_options)
            except Exception as chrome_error:
                self.logger.warning(f"Chrome setup failed: {chrome_error}")
                # Fallback: try without service
                self.driver = webdriver.Chrome(options=chrome_options)
            
            self.wait = WebDriverWait(self.driver, self.config.web.timeout)
            
            self.logger.info("WebDriver initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error("Failed to initialize WebDriver", exception=e)
            return False
    
    def navigate_to_url(self, url: str, task_id: str = None) -> bool:
        """Navigate to specified URL"""
        try:
            self.driver.get(url)
            self.logger.info(f"Navigated to {url}", task_id)
            return True
        except Exception as e:
            self.logger.error(f"Failed to navigate to {url}", task_id, e)
            return False
    
    def login(self, username: str, password: str, username_selector: str, 
              password_selector: str, submit_selector: str, task_id: str = None) -> bool:
        """Perform login with retry logic"""
        for attempt in range(self.config.web.retry_attempts):
            try:
                # Enter username
                username_field = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, username_selector)))
                username_field.clear()
                username_field.send_keys(username)
                
                # Enter password
                password_field = self.driver.find_element(By.CSS_SELECTOR, password_selector)
                password_field.clear()
                password_field.send_keys(password)
                
                # Click submit
                submit_button = self.driver.find_element(By.CSS_SELECTOR, submit_selector)
                submit_button.click()
                
                # Wait for page to load
                time.sleep(2)
                
                self.logger.info("Login successful", task_id)
                return True
                
            except Exception as e:
                self.logger.warning(f"Login attempt {attempt + 1} failed", task_id)
                if attempt < self.config.web.retry_attempts - 1:
                    time.sleep(self.config.web.retry_delay)
                else:
                    self.logger.error("All login attempts failed", task_id, e)
        
        return False
    
    def extract_data(self, selectors: Dict[str, str], task_id: str = None) -> Dict[str, Any]:
        """Extract data from web page using CSS selectors"""
        extracted_data = {}
        
        for field_name, selector in selectors.items():
            try:
                element = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                extracted_data[field_name] = element.text.strip()
                self.logger.debug(f"Extracted {field_name}: {extracted_data[field_name]}", task_id)
                
            except Exception as e:
                self.logger.warning(f"Failed to extract {field_name} using selector {selector}", task_id)
                extracted_data[field_name] = None
        
        self.logger.info(f"Data extraction completed. Fields extracted: {len([v for v in extracted_data.values() if v is not None])}/{len(selectors)}", task_id)
        return extracted_data
    
    def extract_table_data(self, table_selector: str, task_id: str = None) -> List[Dict[str, str]]:
        """Extract data from HTML table"""
        try:
            table = self.wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, table_selector)))
            
            # Get headers
            headers = []
            header_elements = table.find_elements(By.CSS_SELECTOR, "thead th, tr:first-child th, tr:first-child td")
            for header in header_elements:
                headers.append(header.text.strip())
            
            # Get rows
            rows_data = []
            row_elements = table.find_elements(By.CSS_SELECTOR, "tbody tr, tr:not(:first-child)")
            
            for row in row_elements:
                cells = row.find_elements(By.CSS_SELECTOR, "td, th")
                if len(cells) == len(headers):
                    row_data = {}
                    for i, cell in enumerate(cells):
                        row_data[headers[i]] = cell.text.strip()
                    rows_data.append(row_data)
            
            self.logger.info(f"Extracted {len(rows_data)} rows from table", task_id)
            return rows_data
            
        except Exception as e:
            self.logger.error(f"Failed to extract table data", task_id, e)
            return []
    
    def fill_form(self, form_data: Dict[str, str], task_id: str = None) -> bool:
        """Fill form fields with provided data"""
        try:
            for field_selector, value in form_data.items():
                element = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, field_selector)))
                element.clear()
                element.send_keys(value)
                self.logger.debug(f"Filled field {field_selector} with value", task_id)
            
            self.logger.info("Form filling completed successfully", task_id)
            return True
            
        except Exception as e:
            self.logger.error("Failed to fill form", task_id, e)
            return False
    
    def click_element(self, selector: str, task_id: str = None) -> bool:
        """Click on element with retry logic"""
        for attempt in range(self.config.web.retry_attempts):
            try:
                element = self.wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, selector)))
                element.click()
                self.logger.info(f"Clicked element: {selector}", task_id)
                return True
                
            except Exception as e:
                self.logger.warning(f"Click attempt {attempt + 1} failed for {selector}", task_id)
                if attempt < self.config.web.retry_attempts - 1:
                    time.sleep(self.config.web.retry_delay)
                else:
                    self.logger.error(f"All click attempts failed for {selector}", task_id, e)
        
        return False
    
    def wait_for_element(self, selector: str, timeout: int = None, task_id: str = None) -> bool:
        """Wait for element to be present"""
        try:
            wait_time = timeout or self.config.web.timeout
            wait = WebDriverWait(self.driver, wait_time)
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
            self.logger.info(f"Element found: {selector}", task_id)
            return True
            
        except Exception as e:
            self.logger.error(f"Element not found within timeout: {selector}", task_id, e)
            return False
    
    def close_driver(self):
        """Close WebDriver and cleanup"""
        if self.driver:
            self.driver.quit()
            self.logger.info("WebDriver closed successfully")