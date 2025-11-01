import schedule
import time
import subprocess
import sys
from datetime import datetime
from typing import Dict, List
from config import Config
from logger import AutomationLogger

class WorkflowScheduler:
    def __init__(self, config: Config, logger: AutomationLogger):
        self.config = config
        self.logger = logger
        self.scheduled_jobs = {}
    
    def schedule_workflow(self, workflow_file: str, schedule_config: Dict[str, str]):
        """Schedule a workflow to run at specified intervals"""
        schedule_type = schedule_config.get('type')
        schedule_value = schedule_config.get('value')
        
        job_id = f"{workflow_file}_{schedule_type}_{schedule_value}"
        
        if schedule_type == 'daily':
            time_str = schedule_config.get('time', '09:00')
            job = schedule.every().day.at(time_str).do(
                self._run_workflow, workflow_file, job_id
            )
        elif schedule_type == 'hourly':
            job = schedule.every().hour.do(
                self._run_workflow, workflow_file, job_id
            )
        elif schedule_type == 'weekly':
            day = schedule_config.get('day', 'monday')
            time_str = schedule_config.get('time', '09:00')
            job = getattr(schedule.every(), day.lower()).at(time_str).do(
                self._run_workflow, workflow_file, job_id
            )
        elif schedule_type == 'interval':
            minutes = int(schedule_value)
            job = schedule.every(minutes).minutes.do(
                self._run_workflow, workflow_file, job_id
            )
        else:
            self.logger.error(f"Unsupported schedule type: {schedule_type}")
            return False
        
        self.scheduled_jobs[job_id] = {
            'job': job,
            'workflow_file': workflow_file,
            'schedule_config': schedule_config,
            'last_run': None,
            'run_count': 0
        }
        
        self.logger.info(f"Scheduled workflow: {workflow_file} ({schedule_type})")
        return True
    
    def _run_workflow(self, workflow_file: str, job_id: str):
        """Execute a scheduled workflow"""
        self.logger.info(f"Running scheduled workflow: {workflow_file}")
        
        try:
            # Run the workflow using subprocess
            result = subprocess.run([
                sys.executable, 'main.py',
                '--workflow', workflow_file,
                '--config', self.config.config_file
            ], capture_output=True, text=True, timeout=3600)  # 1 hour timeout
            
            # Update job statistics
            if job_id in self.scheduled_jobs:
                self.scheduled_jobs[job_id]['last_run'] = datetime.now()
                self.scheduled_jobs[job_id]['run_count'] += 1
            
            if result.returncode == 0:
                self.logger.info(f"Scheduled workflow completed successfully: {workflow_file}")
            else:
                self.logger.error(f"Scheduled workflow failed: {workflow_file}")
                self.logger.error(f"Error output: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            self.logger.error(f"Scheduled workflow timed out: {workflow_file}")
        except Exception as e:
            self.logger.error(f"Failed to run scheduled workflow: {workflow_file}", exception=e)
    
    def start_scheduler(self):
        """Start the scheduler loop"""
        self.logger.info("Starting workflow scheduler")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
        except KeyboardInterrupt:
            self.logger.info("Scheduler stopped by user")
        except Exception as e:
            self.logger.error("Scheduler error", exception=e)
    
    def list_scheduled_jobs(self) -> List[Dict[str, str]]:
        """List all scheduled jobs"""
        jobs_info = []
        
        for job_id, job_info in self.scheduled_jobs.items():
            jobs_info.append({
                'job_id': job_id,
                'workflow_file': job_info['workflow_file'],
                'schedule': str(job_info['job']),
                'last_run': job_info['last_run'].isoformat() if job_info['last_run'] else 'Never',
                'run_count': job_info['run_count']
            })
        
        return jobs_info
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a scheduled job"""
        if job_id in self.scheduled_jobs:
            schedule.cancel_job(self.scheduled_jobs[job_id]['job'])
            del self.scheduled_jobs[job_id]
            self.logger.info(f"Cancelled scheduled job: {job_id}")
            return True
        else:
            self.logger.warning(f"Job not found: {job_id}")
            return False

def main():
    """Scheduler entry point"""
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description='Workflow Scheduler')
    parser.add_argument('--schedule-config', '-s', required=True, 
                       help='Path to schedule configuration JSON file')
    parser.add_argument('--config', '-c', default='config.json', 
                       help='Path to configuration file')
    
    args = parser.parse_args()
    
    # Load configuration
    config = Config(args.config)
    logger = AutomationLogger(config)
    
    # Initialize scheduler
    scheduler = WorkflowScheduler(config, logger)
    
    # Load schedule configuration
    try:
        with open(args.schedule_config, 'r') as f:
            schedule_config = json.load(f)
        
        # Schedule workflows
        for workflow_config in schedule_config.get('workflows', []):
            workflow_file = workflow_config['workflow_file']
            schedule_info = workflow_config['schedule']
            scheduler.schedule_workflow(workflow_file, schedule_info)
        
        # Start scheduler
        scheduler.start_scheduler()
        
    except Exception as e:
        logger.error(f"Failed to start scheduler: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()