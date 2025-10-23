"""Client for triggering Airflow DAGs."""

import logging
import requests
from typing import Optional, Dict, Any
from datetime import datetime

from .config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class AirflowClient:
    """Client for interacting with Airflow REST API."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Initialize Airflow client.

        Args:
            base_url: Airflow webserver URL
            username: Airflow username
            password: Airflow password
        """
        self.base_url = base_url or settings.airflow_url
        self.username = username or settings.AIRFLOW_USERNAME
        self.password = password or settings.AIRFLOW_PASSWORD
        self.session = requests.Session()
        self.session.auth = (self.username, self.password)
        self.session.headers.update({
            'Content-Type': 'application/json'
        })

    def trigger_dag(
        self,
        dag_id: str,
        conf: Dict[str, Any],
        logical_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Trigger a DAG run.

        Args:
            dag_id: DAG identifier
            conf: Configuration dictionary to pass to DAG
            logical_date: Optional logical date for the DAG run

        Returns:
            DAG run information
        """
        try:
            url = f"{self.base_url}/api/v1/dags/{dag_id}/dagRuns"

            payload = {
                "conf": conf
            }

            if logical_date:
                payload["logical_date"] = logical_date

            logger.info(f"Triggering DAG {dag_id} with conf: {conf}")

            response = self.session.post(url, json=payload, timeout=30)
            response.raise_for_status()

            result = response.json()
            logger.info(f"Successfully triggered DAG run: {result.get('dag_run_id')}")

            return {
                'success': True,
                'dag_run_id': result.get('dag_run_id'),
                'state': result.get('state'),
                'logical_date': result.get('logical_date'),
                'conf': result.get('conf')
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to trigger DAG {dag_id}: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error triggering DAG: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': str(e)
            }

    def get_dag_run_status(
        self,
        dag_id: str,
        dag_run_id: str
    ) -> Dict[str, Any]:
        """
        Get DAG run status.

        Args:
            dag_id: DAG identifier
            dag_run_id: DAG run identifier

        Returns:
            DAG run status information
        """
        try:
            url = f"{self.base_url}/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}"

            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            result = response.json()

            return {
                'success': True,
                'dag_run_id': result.get('dag_run_id'),
                'state': result.get('state'),
                'logical_date': result.get('logical_date'),
                'start_date': result.get('start_date'),
                'end_date': result.get('end_date'),
                'conf': result.get('conf')
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get DAG run status: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_task_instances(
        self,
        dag_id: str,
        dag_run_id: str
    ) -> Dict[str, Any]:
        """
        Get task instances for a DAG run.

        Args:
            dag_id: DAG identifier
            dag_run_id: DAG run identifier

        Returns:
            Task instances information
        """
        try:
            url = f"{self.base_url}/api/v1/dags/{dag_id}/dagRuns/{dag_run_id}/taskInstances"

            response = self.session.get(url, timeout=10)
            response.raise_for_status()

            result = response.json()
            tasks = result.get('task_instances', [])

            return {
                'success': True,
                'task_instances': tasks,
                'total_entries': result.get('total_entries', 0)
            }

        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to get task instances: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }

    def get_detailed_status(
        self,
        dag_id: str,
        dag_run_id: str
    ) -> Dict[str, Any]:
        """
        Get detailed status including task information.

        Args:
            dag_id: DAG identifier
            dag_run_id: DAG run identifier

        Returns:
            Detailed status information
        """
        # Get DAG run status
        dag_status = self.get_dag_run_status(dag_id, dag_run_id)

        if not dag_status.get('success'):
            return dag_status

        # Get task instances
        tasks_result = self.get_task_instances(dag_id, dag_run_id)

        if not tasks_result.get('success'):
            return tasks_result

        # Build detailed status
        tasks = tasks_result.get('task_instances', [])
        current_task = None
        failed_task = None

        for task in tasks:
            if task.get('state') == 'running':
                current_task = task.get('task_id')
            elif task.get('state') == 'failed':
                failed_task = task.get('task_id')

        # Calculate progress
        total_tasks = len(tasks)
        completed_tasks = sum(1 for t in tasks if t.get('state') == 'success')
        progress = int((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0

        return {
            'success': True,
            'state': dag_status.get('state'),
            'current_task': current_task,
            'failed_task': failed_task,
            'progress': progress,
            'completed_tasks': completed_tasks,
            'total_tasks': total_tasks,
            'start_date': dag_status.get('start_date'),
            'end_date': dag_status.get('end_date'),
            'tasks': tasks
        }