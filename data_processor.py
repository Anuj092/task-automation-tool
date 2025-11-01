import json
import pandas as pd
from typing import Dict, List, Any, Optional
from datetime import datetime
import os
from logger import AutomationLogger

class DataProcessor:
    def __init__(self, logger: AutomationLogger):
        self.logger = logger
    
    def merge_data_sources(self, web_data: Dict[str, Any], api_data: List[Dict[str, Any]], 
                          merge_key: str = None, task_id: str = None) -> Dict[str, Any]:
        """Merge data from web scraping and API sources"""
        try:
            merged_data = {
                "timestamp": datetime.now().isoformat(),
                "web_data": web_data,
                "api_data": api_data,
                "merged_records": []
            }
            
            if merge_key and merge_key in web_data:
                # Find matching records in API data
                web_key_value = web_data[merge_key]
                matching_api_records = [
                    record for record in api_data 
                    if record.get(merge_key) == web_key_value
                ]
                
                if matching_api_records:
                    merged_record = {**web_data, **matching_api_records[0]}
                    merged_data["merged_records"].append(merged_record)
                    self.logger.info(f"Successfully merged data using key: {merge_key}", task_id)
                else:
                    self.logger.warning(f"No matching API records found for merge key: {merge_key}", task_id)
            
            return merged_data
            
        except Exception as e:
            self.logger.error("Failed to merge data sources", task_id, e)
            return {"error": "merge_failed", "message": str(e)}
    
    def format_for_json(self, data: Any, task_id: str = None) -> str:
        """Format data as JSON string with proper formatting"""
        try:
            formatted_json = json.dumps(data, indent=2, ensure_ascii=False, default=str)
            self.logger.info("Data formatted as JSON successfully", task_id)
            return formatted_json
        except Exception as e:
            self.logger.error("Failed to format data as JSON", task_id, e)
            return json.dumps({"error": "formatting_failed", "message": str(e)})
    
    def save_to_json(self, data: Any, filename: str, task_id: str = None) -> bool:
        """Save data to JSON file"""
        try:
            # Create directory if it doesn't exist
            dir_path = os.path.dirname(filename)
            if dir_path:
                os.makedirs(dir_path, exist_ok=True)
            
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            
            self.logger.info(f"Data saved to JSON file: {filename}", task_id)
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to save data to {filename}", task_id, e)
            return False
    
    def convert_to_dataframe(self, data: List[Dict[str, Any]], task_id: str = None) -> Optional[pd.DataFrame]:
        """Convert list of dictionaries to pandas DataFrame"""
        try:
            df = pd.DataFrame(data)
            self.logger.info(f"Created DataFrame with {len(df)} rows and {len(df.columns)} columns", task_id)
            return df
        except Exception as e:
            self.logger.error("Failed to create DataFrame", task_id, e)
            return None
    
    def save_to_csv(self, data: List[Dict[str, Any]], filename: str, task_id: str = None) -> bool:
        """Save data to CSV file"""
        try:
            df = self.convert_to_dataframe(data, task_id)
            if df is not None:
                # Create directory if it doesn't exist
                os.makedirs(os.path.dirname(filename), exist_ok=True)
                
                df.to_csv(filename, index=False, encoding='utf-8')
                self.logger.info(f"Data saved to CSV file: {filename}", task_id)
                return True
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to save data to CSV: {filename}", task_id, e)
            return False
    
    def filter_data(self, data: List[Dict[str, Any]], filters: Dict[str, Any], 
                   task_id: str = None) -> List[Dict[str, Any]]:
        """Filter data based on specified criteria"""
        try:
            filtered_data = []
            
            for record in data:
                match = True
                for key, value in filters.items():
                    if key not in record or record[key] != value:
                        match = False
                        break
                
                if match:
                    filtered_data.append(record)
            
            self.logger.info(f"Filtered data: {len(filtered_data)}/{len(data)} records match criteria", task_id)
            return filtered_data
            
        except Exception as e:
            self.logger.error("Failed to filter data", task_id, e)
            return []
    
    def aggregate_data(self, data: List[Dict[str, Any]], group_by: str, 
                      aggregations: Dict[str, str], task_id: str = None) -> List[Dict[str, Any]]:
        """Aggregate data by specified field"""
        try:
            df = self.convert_to_dataframe(data, task_id)
            if df is None:
                return []
            
            # Group by specified field and apply aggregations
            grouped = df.groupby(group_by)
            
            agg_dict = {}
            for field, operation in aggregations.items():
                if operation.lower() == 'sum':
                    agg_dict[field] = 'sum'
                elif operation.lower() == 'count':
                    agg_dict[field] = 'count'
                elif operation.lower() == 'mean':
                    agg_dict[field] = 'mean'
                elif operation.lower() == 'max':
                    agg_dict[field] = 'max'
                elif operation.lower() == 'min':
                    agg_dict[field] = 'min'
            
            if agg_dict:
                result_df = grouped.agg(agg_dict).reset_index()
                result = result_df.to_dict('records')
                self.logger.info(f"Data aggregated: {len(result)} groups created", task_id)
                return result
            
            return []
            
        except Exception as e:
            self.logger.error("Failed to aggregate data", task_id, e)
            return []