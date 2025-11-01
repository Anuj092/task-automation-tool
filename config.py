import os
from typing import Dict, Any
from pydantic import BaseModel
import json

class WebConfig(BaseModel):
    headless: bool = True
    timeout: int = 30
    retry_attempts: int = 3
    retry_delay: int = 2

class APIConfig(BaseModel):
    timeout: int = 30
    retry_attempts: int = 3
    retry_delay: int = 1

class LoggingConfig(BaseModel):
    level: str = "INFO"
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    file_path: str = "logs/automation.log"

class Config:
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.web = WebConfig()
        self.api = APIConfig()
        self.logging = LoggingConfig()
        self.load_config()
    
    def load_config(self):
        """Load configuration from JSON file if it exists"""
        if os.path.exists(self.config_file):
            with open(self.config_file, 'r') as f:
                config_data = json.load(f)
                
            if 'web' in config_data:
                self.web = WebConfig(**config_data['web'])
            if 'api' in config_data:
                self.api = APIConfig(**config_data['api'])
            if 'logging' in config_data:
                self.logging = LoggingConfig(**config_data['logging'])
    
    def save_config(self):
        """Save current configuration to JSON file"""
        config_data = {
            'web': self.web.dict(),
            'api': self.api.dict(),
            'logging': self.logging.dict()
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(config_data, f, indent=2)