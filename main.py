"""Taskmaster MCP server for OpenAI Apps SDK.

This server exposes the Taskmaster API as MCP tools with custom UI widgets for
rendering tasks, projects, and their relationships in ChatGPT.
"""

from __future__ import annotations

import json
import os
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import mcp.types as types
from fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from models import (
    Task,
    TaskCreate,
    TaskUpdate,
    Project,
    ProjectCreate,
    TaskRelationship,
    TaskRelationshipCreate,
    TaskRelationshipUpdate,
    TaskStatus,
    RelationshipType,
)
from taskmaster_client import TaskmasterClient


# Widget definitions
@dataclass(frozen=True)
class Widget:
    identifier: str
    title: str
    template_uri: str
    invoking: str
    invoked: str
    html_path: str


# Define available widgets
widgets = [
    Widget(
        identifier="task-manager",
        title="Task Manager",
        template_uri="ui://widget/task-manager.html",
        invoking="Loading your tasks",
        invoked="Tasks loaded successfully",
        html_path="widgets/task_list.html",  # Reuse existing task list
    ),
    Widget(
        identifier="task-creator",
        title="Create Task",
        template_uri="ui://widget/task-creator.html",
        invoking="Opening task creator",
        invoked="Ready to create task",
        html_path="widgets/task_creator.html",
    ),
]

MIME_TYPE = "text/html+skybridge"
WIDGETS_BY_ID: Dict[str, Widget] = {widget.identifier: widget for widget in widgets}
WIDGETS_BY_URI: Dict[str, Widget] = {widget.template_uri: widget for widget in widgets}


# Load widget HTML content
def load_widget_html(widget: Widget) -> str:
    """Load HTML content for a widget from its file path."""
    try:
        with open(widget.html_path, "r") as f:
            return f.read()
    except FileNotFoundError:
        return f"<div>Widget {widget.identifier} not found</div>"


# Initialize FastMCP server
mcp = FastMCP(name="taskmaster-mcp")


# Helper to get API credentials from context or environment
def get_api_credentials() -> tuple[Optional[str], Optional[str]]:
    """Get API key or OAuth token from environment or context."""
    api_key = os.getenv("TASKMASTER_API_KEY")
    oauth_token = os.getenv("TASKMASTER_OAUTH_TOKEN")
    return api_key, oauth_token


# Helper to create Taskmaster client
def create_client() -> TaskmasterClient:
    """Create a Taskmaster API client with credentials."""
    api_key, oauth_token = get_api_credentials()
    return TaskmasterClient(api_key=api_key, oauth_token=oauth_token)


def _tool_meta(widget: Widget, widget_accessible: bool = True) -> Dict[str, Any]:
    """Generate metadata for a tool with widget information."""
    return {
        "openai/outputTemplate": widget.template_uri,
        "openai/toolInvocation/invoking": widget.invoking,
        "openai/toolInvocation/invoked": widget.invoked,
        "openai/widgetAccessible": widget_accessible,
        "openai/resultCanProduceWidget": True,
        "annotations": {
            "destructiveHint": False,
            "openWorldHint": False,
            "readOnlyHint": True,
        }
    }


def _embedded_widget_resource(widget: Widget) -> types.EmbeddedResource:
    """Create an embedded resource for a widget."""
    return types.EmbeddedResource(
        type="resource",
        resource=types.TextResourceContents(
            uri=widget.template_uri,
            mimeType=MIME_TYPE,
            text=load_widget_html(widget),
            title=widget.title,
        ),
    )


# Define tool input schemas
LIST_TASKS_SCHEMA = {
    "type": "object",
    "properties": {
        "project_id": {
            "type": "string",
            "description": "Optional project ID to filter tasks by project",
        }
    },
    "additionalProperties": False,
}

CREATE_TASK_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {
            "type": "string",
            "description": "Title of the task",
            "minLength": 1,
            "maxLength": 255,
        },
        "description": {
            "type": "string",
            "description": "Detailed description of the task",
            "minLength": 1,
            "maxLength": 500,
        },
        "project_id": {
            "type": "string",
            "description": "ID of the project this task belongs to",
        },
        "status": {
            "type": "string",
            "enum": ["backlog", "triage", "todo", "in_progress", "done", "canceled"],
            "description": "Initial status of the task",
        },
    },
    "required": ["title", "description", "project_id"],
    "additionalProperties": False,
}

UPDATE_TASK_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "ID of the task to update",
        },
        "title": {
            "type": "string",
            "description": "Updated title of the task",
            "maxLength": 255,
        },
        "description": {
            "type": "string",
            "description": "Updated description of the task",
            "maxLength": 500,
        },
        "status": {
            "type": "string",
            "enum": ["backlog", "triage", "todo", "in_progress", "done", "canceled"],
            "description": "Updated status of the task",
        },
        "project_id": {
            "type": "string",
            "description": "Updated project ID for the task",
        },
    },
    "required": ["task_id"],
    "additionalProperties": False,
}

DELETE_TASK_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "ID of the task to delete",
        }
    },
    "required": ["task_id"],
    "additionalProperties": False,
}

GET_TASK_RELATIONSHIPS_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "ID of the task to get relationships for",
        },
        "relationship_type": {
            "type": "string",
            "enum": ["blocks", "relates_to", "duplicates"],
            "description": "Optional filter by relationship type",
        },
    },
    "required": ["task_id"],
    "additionalProperties": False,
}

CREATE_TASK_RELATIONSHIP_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "ID of the task from which the relationship originates",
        },
        "target_task_id": {
            "type": "string",
            "description": "ID of the task that is affected by this relationship",
        },
        "type": {
            "type": "string",
            "enum": ["blocks", "relates_to", "duplicates"],
            "description": "Type of relationship",
        },
    },
    "required": ["task_id", "target_task_id", "type"],
    "additionalProperties": False,
}

UPDATE_TASK_RELATIONSHIP_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "ID of the task that has the relationship",
        },
        "relationship_id": {
            "type": "string",
            "description": "ID of the relationship to update",
        },
        "relationship_type": {
            "type": "string",
            "enum": ["blocks", "relates_to", "duplicates"],
            "description": "Updated relationship type",
        },
    },
    "required": ["task_id", "relationship_id", "relationship_type"],
    "additionalProperties": False,
}

DELETE_TASK_RELATIONSHIP_SCHEMA = {
    "type": "object",
    "properties": {
        "task_id": {
            "type": "string",
            "description": "ID of the task that has the relationship",
        },
        "relationship_id": {
            "type": "string",
            "description": "ID of the relationship to delete",
        },
    },
    "required": ["task_id", "relationship_id"],
    "additionalProperties": False,
}

LIST_PROJECTS_SCHEMA = {
    "type": "object",
    "properties": {},
    "additionalProperties": False,
}

CREATE_PROJECT_SCHEMA = {
    "type": "object",
    "properties": {
        "name": {
            "type": "string",
            "description": "Name of the project",
            "minLength": 1,
            "maxLength": 255,
        },
        "description": {
            "type": "string",
            "description": "Detailed description of the project",
            "minLength": 1,
            "maxLength": 500,
        },
    },
    "required": ["name", "description"],
    "additionalProperties": False,
}

DELETE_PROJECT_SCHEMA = {
    "type": "object",
    "properties": {
        "project_id": {
            "type": "string",
            "description": "ID of the project to delete",
        }
    },
    "required": ["project_id"],
    "additionalProperties": False,
}


# MCP Tool handlers
@mcp._mcp_server.list_tools()
async def _list_tools() -> List[types.Tool]:
    """List all available MCP tools."""
    task_manager_widget = WIDGETS_BY_ID["task-manager"]
    task_creator_widget = WIDGETS_BY_ID["task-creator"]

    return [
        # Show tasks tool - returns task manager widget
        types.Tool(
            name="list-tasks",
            title="Show Tasks",
            description="Show all tasks with ability to update, delete, and manage them",
            inputSchema=deepcopy(LIST_TASKS_SCHEMA),
            _meta=_tool_meta(task_manager_widget),
        ),
        # Create task tool - returns task creator widget
        types.Tool(
            name="create-task",
            title="Create Task",
            description="Create a new task in Taskmaster",
            inputSchema=deepcopy(CREATE_TASK_SCHEMA),
            _meta=_tool_meta(task_creator_widget),
        ),
        # Backend tools for widget actions (widget accessible)
        types.Tool(
            name="update-task",
            title="Update Task",
            description="Update an existing task",
            inputSchema=deepcopy(UPDATE_TASK_SCHEMA),
        ),
        types.Tool(
            name="delete-task",
            title="Delete Task",
            description="Delete a task by ID",
            inputSchema=deepcopy(DELETE_TASK_SCHEMA),
        ),
        types.Tool(
            name="list-projects",
            title="List Projects",
            description="Get all projects for the authenticated user",
            inputSchema=deepcopy(LIST_PROJECTS_SCHEMA),
        ),
        types.Tool(
            name="create-project",
            title="Create Project",
            description="Create a new project in Taskmaster",
            inputSchema=deepcopy(CREATE_PROJECT_SCHEMA),
        ),
        types.Tool(
            name="delete-project",
            title="Delete Project",
            description="Delete a project by ID",
            inputSchema=deepcopy(DELETE_PROJECT_SCHEMA),
        ),
    ]


@mcp._mcp_server.list_resources()
async def _list_resources() -> List[types.Resource]:
    """List all available widget resources."""
    return [
        types.Resource(
            name=widget.title,
            title=widget.title,
            uri=widget.template_uri,
            description=f"{widget.title} widget markup",
            mimeType=MIME_TYPE,
            _meta=_tool_meta(widget),
        )
        for widget in widgets
    ]


@mcp._mcp_server.list_resource_templates()
async def _list_resource_templates() -> List[types.ResourceTemplate]:
    """List all available widget resource templates."""
    return [
        types.ResourceTemplate(
            name=widget.title,
            title=widget.title,
            uriTemplate=widget.template_uri,
            description=f"{widget.title} widget markup",
            mimeType=MIME_TYPE,
            _meta=_tool_meta(widget),
        )
        for widget in widgets
    ]


async def _handle_read_resource(req: types.ReadResourceRequest) -> types.ServerResult:
    """Handle resource read requests for widgets."""
    widget = WIDGETS_BY_URI.get(str(req.params.uri))
    if widget is None:
        return types.ServerResult(
            types.ReadResourceResult(
                contents=[],
                _meta={"error": f"Unknown resource: {req.params.uri}"},
            )
        )

    contents = [
        types.TextResourceContents(
            uri=widget.template_uri,
            mimeType=MIME_TYPE,
            text=load_widget_html(widget),
            _meta=_tool_meta(widget),
        )
    ]

    return types.ServerResult(types.ReadResourceResult(contents=contents))


async def _call_tool_request(req: types.CallToolRequest) -> types.ServerResult:
    """Handle tool call requests."""
    tool_name = req.params.name
    arguments = req.params.arguments or {}

    try:
        client = create_client()

        # Task operations
        if tool_name == "list-tasks":
            project_id = arguments.get("project_id")
            tasks = await client.list_tasks(project_id=project_id)

            # Get projects for display
            projects = await client.list_projects()
            projects_dict = {p.id: p.name for p in projects}

            # Prepare structured content
            structured_content = {
                "tasks": [t.model_dump(mode="json") for t in tasks],
                "projects": projects_dict,
            }

            # Use task-manager widget
            widget = WIDGETS_BY_ID["task-manager"]
            widget_resource = _embedded_widget_resource(widget)

            meta = {
                "openai.com/widget": widget_resource.model_dump(mode="json"),
                "openai/outputTemplate": widget.template_uri,
                "openai/toolInvocation/invoking": widget.invoking,
                "openai/toolInvocation/invoked": widget.invoked,
                "openai/widgetAccessible": True,
                "openai/resultCanProduceWidget": True,
            }

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Retrieved {len(tasks)} task(s).",
                        )
                    ],
                    structuredContent=structured_content,
                    _meta=meta,
                )
            )

        elif tool_name == "create-task":
            # Get projects for the creator form
            projects = await client.list_projects()

            widget = WIDGETS_BY_ID["task-creator"]
            widget_resource = _embedded_widget_resource(widget)

            structured_content = {
                "projects": [p.model_dump(mode="json") for p in projects],
            }

            meta = {
                "openai.com/widget": widget_resource.model_dump(mode="json"),
                "openai/outputTemplate": widget.template_uri,
                "openai/toolInvocation/invoking": widget.invoking,
                "openai/toolInvocation/invoked": widget.invoked,
                "openai/widgetAccessible": True,
                "openai/resultCanProduceWidget": True,
            }

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text="Opening task creator...",
                        )
                    ],
                    structuredContent=structured_content,
                    _meta=meta,
                )
            )

        elif tool_name == "update-task":
            task_id = arguments.pop("task_id")
            task_data = TaskUpdate(**arguments)
            task = await client.update_task(task_id, task_data)

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Updated task '{task.title}' successfully.",
                        )
                    ],
                    structuredContent={"task": task.model_dump(mode="json")},
                )
            )

        elif tool_name == "delete-task":
            task_id = arguments["task_id"]
            await client.delete_task(task_id)

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Deleted task {task_id} successfully.",
                        )
                    ],
                )
            )

        # Project operations
        elif tool_name == "list-projects":
            projects = await client.list_projects()

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Retrieved {len(projects)} project(s).",
                        )
                    ],
                    structuredContent={"projects": [p.model_dump(mode="json") for p in projects]},
                )
            )

        elif tool_name == "create-project":
            project_data = ProjectCreate(**arguments)
            project = await client.create_project(project_data)

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Created project '{project.name}' successfully.",
                        )
                    ],
                    structuredContent={"project": project.model_dump(mode="json")},
                )
            )

        elif tool_name == "delete-project":
            project_id = arguments["project_id"]
            await client.delete_project(project_id)

            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Deleted project {project_id} successfully.",
                        )
                    ],
                )
            )

        else:
            return types.ServerResult(
                types.CallToolResult(
                    content=[
                        types.TextContent(
                            type="text",
                            text=f"Unknown tool: {tool_name}",
                        )
                    ],
                    isError=True,
                )
            )

    except Exception as exc:
        return types.ServerResult(
            types.CallToolResult(
                content=[
                    types.TextContent(
                        type="text",
                        text=f"Error: {str(exc)}",
                    )
                ],
                isError=True,
            )
        )
    finally:
        await client.close()


# Register handlers
mcp._mcp_server.request_handlers[types.CallToolRequest] = _call_tool_request
mcp._mcp_server.request_handlers[types.ReadResourceRequest] = _handle_read_resource


# Create FastAPI app
app = mcp.http_app()


# Add CORS middleware
try:
    from starlette.middleware.cors import CORSMiddleware

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=False,
    )
except Exception:
    pass


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
