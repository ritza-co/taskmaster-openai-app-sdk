"""HTTP client wrapper for the Taskmaster API."""

from __future__ import annotations

import httpx
from typing import Dict, List, Optional, Any

from models import (
    Task,
    TaskCreate,
    TaskUpdate,
    Project,
    ProjectCreate,
    TaskRelationship,
    TaskRelationshipCreate,
    TaskRelationshipUpdate,
)


class TaskmasterClient:
    """Client for interacting with the Taskmaster API."""

    def __init__(self, base_url: str = "https://taskmaster-speakeasyapi.vercel.app/api", api_key: Optional[str] = None, oauth_token: Optional[str] = None):
        """Initialize the Taskmaster API client.

        Args:
            base_url: Base URL for the Taskmaster API
            api_key: API key for authentication (x-api-key header)
            oauth_token: OAuth bearer token for authentication
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.oauth_token = oauth_token
        self.client = httpx.AsyncClient(timeout=30.0)

    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for API requests."""
        headers = {"Content-Type": "application/json"}

        if self.oauth_token:
            headers["Authorization"] = f"Bearer {self.oauth_token}"
        elif self.api_key:
            headers["x-api-key"] = self.api_key

        return headers

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    # Task operations

    async def list_tasks(self, project_id: Optional[str] = None) -> List[Task]:
        """Get all tasks for the authenticated user.

        Args:
            project_id: Optional project ID to filter tasks

        Returns:
            List of Task objects
        """
        url = f"{self.base_url}/tasks"
        params = {}
        if project_id:
            params["project_id"] = project_id

        response = await self.client.get(url, headers=self._get_headers(), params=params)
        response.raise_for_status()
        return [Task(**task) for task in response.json()]

    async def create_task(self, task_data: TaskCreate) -> Task:
        """Create a new task.

        Args:
            task_data: Task creation data

        Returns:
            Created Task object
        """
        url = f"{self.base_url}/tasks"
        response = await self.client.post(
            url, headers=self._get_headers(), json=task_data.model_dump(exclude_none=True)
        )
        response.raise_for_status()
        return Task(**response.json())

    async def update_task(self, task_id: str, task_data: TaskUpdate) -> Task:
        """Update an existing task.

        Args:
            task_id: ID of the task to update
            task_data: Task update data

        Returns:
            Updated Task object
        """
        url = f"{self.base_url}/tasks/{task_id}"
        response = await self.client.put(
            url, headers=self._get_headers(), json=task_data.model_dump(exclude_none=True)
        )
        response.raise_for_status()
        return Task(**response.json())

    async def delete_task(self, task_id: str) -> None:
        """Delete a task.

        Args:
            task_id: ID of the task to delete
        """
        url = f"{self.base_url}/tasks/{task_id}"
        response = await self.client.delete(url, headers=self._get_headers())
        response.raise_for_status()

    # Task relationship operations

    async def list_task_relationships(
        self, task_id: str, relationship_type: Optional[str] = None
    ) -> List[TaskRelationship]:
        """Get all relationships for a specific task.

        Args:
            task_id: ID of the task
            relationship_type: Optional filter by relationship type

        Returns:
            List of TaskRelationship objects
        """
        url = f"{self.base_url}/tasks/{task_id}/relationships"
        params = {}
        if relationship_type:
            params["relationship_type"] = relationship_type

        response = await self.client.get(url, headers=self._get_headers(), params=params)
        response.raise_for_status()
        return [TaskRelationship(**rel) for rel in response.json()]

    async def create_task_relationship(
        self, task_id: str, relationship_data: TaskRelationshipCreate
    ) -> TaskRelationship:
        """Create a new task relationship.

        Args:
            task_id: ID of the task from which the relationship originates
            relationship_data: Relationship creation data

        Returns:
            Created TaskRelationship object
        """
        url = f"{self.base_url}/tasks/{task_id}/relationships"
        response = await self.client.post(
            url, headers=self._get_headers(), json=relationship_data.model_dump(by_alias=True, exclude_none=True)
        )
        response.raise_for_status()
        return TaskRelationship(**response.json())

    async def update_task_relationship(
        self, task_id: str, relationship_id: str, relationship_data: TaskRelationshipUpdate
    ) -> TaskRelationship:
        """Update a task relationship.

        Args:
            task_id: ID of the task that has the relationship
            relationship_id: ID of the relationship to update
            relationship_data: Relationship update data

        Returns:
            Updated TaskRelationship object
        """
        url = f"{self.base_url}/tasks/{task_id}/relationships/{relationship_id}"
        response = await self.client.put(
            url, headers=self._get_headers(), json=relationship_data.model_dump(exclude_none=True)
        )
        response.raise_for_status()
        return TaskRelationship(**response.json())

    async def delete_task_relationship(self, task_id: str, relationship_id: str) -> None:
        """Delete a task relationship.

        Args:
            task_id: ID of the task that has the relationship
            relationship_id: ID of the relationship to delete
        """
        url = f"{self.base_url}/tasks/{task_id}/relationships/{relationship_id}"
        response = await self.client.delete(url, headers=self._get_headers())
        response.raise_for_status()

    # Project operations

    async def list_projects(self) -> List[Project]:
        """Get all projects for the authenticated user.

        Returns:
            List of Project objects
        """
        url = f"{self.base_url}/projects"
        response = await self.client.get(url, headers=self._get_headers())
        response.raise_for_status()
        return [Project(**project) for project in response.json()]

    async def create_project(self, project_data: ProjectCreate) -> Project:
        """Create a new project.

        Args:
            project_data: Project creation data

        Returns:
            Created Project object
        """
        url = f"{self.base_url}/projects"
        response = await self.client.post(
            url, headers=self._get_headers(), json=project_data.model_dump(exclude_none=True)
        )
        response.raise_for_status()
        return Project(**response.json())

    async def delete_project(self, project_id: str) -> None:
        """Delete a project.

        Args:
            project_id: ID of the project to delete
        """
        url = f"{self.base_url}/projects/{project_id}"
        response = await self.client.delete(url, headers=self._get_headers())
        response.raise_for_status()
