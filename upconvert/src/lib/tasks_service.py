import os
import json
from typing import Dict
from google.cloud import tasks_v2
from urllib.parse import urlparse


class TasksService:
    def __init__(
        self,
        queue: str = None,
        project: str = None,
        location: str = None,
        service_account: str = None,
    ):
        self.client = tasks_v2.CloudTasksClient()
        self.queue = queue or os.getenv("CLOUD_TASKS_QUEUE")
        self.project = project or os.getenv("GCP_PROJECT_ID")
        self.location = location or os.getenv("CLOUD_TASKS_LOCATION")

    def create_task(self, url: str, json_payload: Dict):
        parsed_url = urlparse(url)
        audience = f"{parsed_url.scheme}://{parsed_url.netloc}"

        task = tasks_v2.Task(
            http_request=tasks_v2.HttpRequest(
                http_method=tasks_v2.HttpMethod.POST,
                url=url,
                headers={"Content-type": "application/json"},
                body=json.dumps(json_payload).encode(),
            )
        )

        return self.client.create_task(
            tasks_v2.CreateTaskRequest(
                parent=self.client.queue_path(self.project, self.location, self.queue),
                task=task,
            )
        )
