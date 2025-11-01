#!/usr/bin/env python3
"""
Task Automation Tool - Main Entry Point
"""

import argparse
import sys
import os
from config import Config
from logger import AutomationLogger
from workflow_engine import WorkflowEngine

def main():
    parser = argparse.ArgumentParser(description='Task Automation Tool')
    parser.add_argument('--workflow', '-w', required=True, help='Path to workflow JSON file')
    parser.add_argument('--config', '-c', default='config.json', help='Path to configuration file')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    args = parser.parse_args()
    
    # Load configuration
    config = Config(args.config)
    
    # Set logging level if verbose
    if args.verbose:
        config.logging.level = "DEBUG"
    
    # Initialize logger
    logger = AutomationLogger(config)
    
    # Initialize workflow engine
    workflow_engine = WorkflowEngine(config, logger)
    
    # Check if workflow file exists
    if not os.path.exists(args.workflow):
        logger.error(f"Workflow file not found: {args.workflow}")
        sys.exit(1)
    
    # Load and execute workflow
    logger.info(f"Loading workflow from: {args.workflow}")
    
    if not workflow_engine.load_workflow(args.workflow):
        logger.error("Failed to load workflow")
        sys.exit(1)
    
    # Get workflow ID from file (assuming it's the first workflow loaded)
    workflow_id = list(workflow_engine.workflows.keys())[0]
    
    # Execute workflow
    logger.info("Starting workflow execution")
    results = workflow_engine.execute_workflow(workflow_id)
    
    # Print results
    if results["success"]:
        logger.info("Workflow completed successfully")
        print(f"\n✅ Workflow completed successfully!")
        print(f"Task ID: {results['task_id']}")
        print(f"Steps executed: {len(results['steps'])}")
        
        # Save results
        output_file = f"results_{results['task_id']}.json"
        workflow_engine.data_processor.save_to_json(results, output_file)
        print(f"Results saved to: {output_file}")
        
    else:
        logger.error("Workflow execution failed")
        print(f"\n❌ Workflow execution failed!")
        if "error" in results:
            print(f"Error: {results['error']}")
        
        # Save error results
        error_file = f"error_{results['task_id']}.json"
        workflow_engine.data_processor.save_to_json(results, error_file)
        print(f"Error details saved to: {error_file}")
        
        sys.exit(1)

if __name__ == "__main__":
    main()