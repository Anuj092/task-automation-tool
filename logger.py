import logging
import os
from datetime import datetime
from config import Config

class AutomationLogger:
    def __init__(self, config: Config):
        self.config = config
        self.setup_logger()
    
    def setup_logger(self):
        """Setup logging configuration"""
        # Create logs directory if it doesn't exist
        log_dir = os.path.dirname(self.config.logging.file_path)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        # Configure logging
        logging.basicConfig(
            level=getattr(logging, self.config.logging.level),
            format=self.config.logging.format,
            handlers=[
                logging.FileHandler(self.config.logging.file_path),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def info(self, message: str, task_id: str = None):
        """Log info message"""
        formatted_message = self._format_message(message, task_id)
        self.logger.info(formatted_message)
    
    def error(self, message: str, task_id: str = None, exception: Exception = None):
        """Log error message"""
        formatted_message = self._format_message(message, task_id)
        if exception:
            formatted_message += f" - Exception: {str(exception)}"
        self.logger.error(formatted_message)
    
    def warning(self, message: str, task_id: str = None):
        """Log warning message"""
        formatted_message = self._format_message(message, task_id)
        self.logger.warning(formatted_message)
    
    def debug(self, message: str, task_id: str = None):
        """Log debug message"""
        formatted_message = self._format_message(message, task_id)
        self.logger.debug(formatted_message)
    
    def _format_message(self, message: str, task_id: str = None) -> str:
        """Format message with task ID if provided"""
        if task_id:
            return f"[Task: {task_id}] {message}"
        return message