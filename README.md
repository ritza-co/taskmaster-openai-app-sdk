# Taskmaster OpenAI Apps SDK MCP Server

A Python-based MCP (Model Context Protocol) server that integrates the Taskmaster API with ChatGPT, allowing users to view and manage their tasks and projects through custom UX components.

## Quick Start

```bash
# 1. Install dependencies
uv pip install -r requirements.txt

# 2. Set up authentication (REQUIRED!)
export TASKMASTER_API_KEY="your-api-key-here"

# 3. Run the server
python main.py

# Server starts at http://localhost:8000
```

⚠️ **Important**: The Taskmaster API requires authentication. The server will not work without a valid API key or OAuth token.

## Overview

This MCP server exposes the Taskmaster API as interactive tools in ChatGPT with custom UI widgets for a rich, visual experience. Users can:

- **View and filter tasks** with an interactive task list widget
- **Create, update, and delete tasks** with detailed task views
- **Manage projects** with project overview widgets showing statistics and recent tasks
- **Link tasks** through relationships (blocks, relates_to, duplicates)
- **Ask ChatGPT questions** about their tasks and get visual, structured responses

## Architecture

The server is built using:

- **FastMCP**: Python MCP server framework with FastAPI integration
- **Pydantic**: Data validation and serialization
- **httpx**: Async HTTP client for Taskmaster API communication
- **Custom UI Widgets**: HTML/CSS/JS components that render in ChatGPT

### Components

```
taskmaster-openai-app-sdk/
├── main.py                 # MCP server with tool handlers
├── models.py               # Pydantic models for API entities
├── taskmaster_client.py    # Async HTTP client for Taskmaster API
├── widgets/                # Custom UI components
│   ├── task_list.html      # Task list with filtering
│   ├── task_detail.html    # Detailed task view with relationships
│   └── project_overview.html  # Project statistics and tasks
├── requirements.txt        # Python dependencies
├── pyproject.toml         # Project metadata
└── README.md              # This file
```

## Prerequisites

- Python 3.12+
- **A Taskmaster account with API credentials** (REQUIRED - see Authentication section)
- Access to ChatGPT with Apps SDK support
- `uv` or `pip` for package installation

## Installation

1. **Clone or navigate to the repository**:
   ```bash
   cd /Users/abdul/Developer/ritza/speakeasy/taskmaster-openai-app-sdk
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   # Using uv (recommended)
   uv pip install -r requirements.txt

   # OR using pip
   pip install -r requirements.txt
   ```

4. **Set up authentication** (REQUIRED):

   ⚠️ **The Taskmaster API requires authentication**. The server will not work without valid credentials.

   You need either an API key or OAuth token from Taskmaster:

   **Option A: Using .env file (recommended)**
   ```bash
   # Copy the example file
   cp .env.example .env

   # Edit .env and add your credentials
   # TASKMASTER_API_KEY=your-api-key-here
   # OR
   # TASKMASTER_OAUTH_TOKEN=your-oauth-token-here
   ```

   **Option B: Using environment variables**
   ```bash
   # Using API Key
   export TASKMASTER_API_KEY="your-api-key-here"

   # OR using OAuth Token
   export TASKMASTER_OAUTH_TOKEN="your-oauth-token-here"
   ```

   **Getting Credentials:**
   - Visit the Taskmaster dashboard to generate an API key
   - Or use OAuth2 flow to obtain an access token
   - See `taskmaster-openapi.yaml` for authentication details

## Running the Server

Start the MCP server locally:

```bash
# Make sure you're in the virtual environment
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Run the server
python main.py

# OR with auto-reload for development
uvicorn main:app --reload --port 8000
```

The server will start on `http://localhost:8000` with the following endpoints:

- `GET /mcp/sse` - SSE stream for MCP communication
- `POST /mcp/message` - Messages for active sessions
- FastMCP automatically creates these routes based on current API

**Verify the server is running:**
```bash
curl http://localhost:8000/health
# OR visit http://localhost:8000/docs for interactive API docs
```

## Available Tools

The MCP server exposes the following tools to ChatGPT:

### Task Management

1. **list-tasks** - Get all tasks, optionally filtered by project
   - Returns: Task List widget with filtering by status

2. **create-task** - Create a new task
   - Parameters: `title`, `description`, `project_id`, `status` (optional)
   - Returns: Task Detail widget

3. **update-task** - Update an existing task
   - Parameters: `task_id`, `title`, `description`, `status`, `project_id` (all optional except task_id)
   - Returns: Task Detail widget

4. **delete-task** - Delete a task
   - Parameters: `task_id`
   - Returns: Confirmation message

### Task Relationships

5. **get-task-relationships** - Get relationships for a task
   - Parameters: `task_id`, `relationship_type` (optional)
   - Returns: Task Detail widget with relationships

6. **create-task-relationship** - Link two tasks
   - Parameters: `task_id`, `target_task_id`, `type` (blocks/relates_to/duplicates)
   - Returns: Task Detail widget with updated relationships

7. **update-task-relationship** - Update a relationship type
   - Parameters: `task_id`, `relationship_id`, `relationship_type`
   - Returns: Task Detail widget with updated relationships

8. **delete-task-relationship** - Remove a task relationship
   - Parameters: `task_id`, `relationship_id`
   - Returns: Confirmation message

### Project Management

9. **list-projects** - Get all projects
   - Returns: List of projects

10. **create-project** - Create a new project
    - Parameters: `name`, `description`
    - Returns: Project Overview widget

11. **delete-project** - Delete a project (and its tasks)
    - Parameters: `project_id`
    - Returns: Confirmation message

## Custom UI Widgets

### Task List Widget
- Displays all tasks in card format
- Filter by status: All, Backlog, To Do, In Progress, Done
- Shows task title, description, status badge, project, and timestamps
- Color-coded status indicators

### Task Detail Widget
- Full task information with description
- Status badge with color coding
- Project information
- Creation and update timestamps
- Task relationships visualization (blocks, relates_to, duplicates)

### Project Overview Widget
- Project header with title and description
- Statistics cards showing task counts by status
- Recent tasks list with status indicators
- Visual progress indicators

## Example Usage in ChatGPT

```
User: "Show me all my tasks"
→ ChatGPT calls list-tasks → Returns Task List widget

User: "Create a new task for writing documentation in the Website project"
→ ChatGPT calls create-task → Returns Task Detail widget

User: "What tasks are in progress?"
→ ChatGPT calls list-tasks → Filters by in_progress status

User: "Link task A to block task B"
→ ChatGPT calls create-task-relationship → Returns updated Task Detail widget

User: "Show me an overview of my Website project"
→ ChatGPT calls list-projects + list-tasks → Returns Project Overview widget
```

## Development

### Testing Locally

Use the MCP Inspector or curl to test endpoints:

```bash
# Test SSE endpoint
curl http://localhost:8000/mcp

# Test tool call
curl -X POST http://localhost:8000/mcp/messages?sessionId=test \
  -H "Content-Type: application/json" \
  -d '{"method":"tools/call","params":{"name":"list-tasks","arguments":{}}}'
```

### Modifying Widgets

Edit the HTML files in the `widgets/` directory:
- `task_list.html` - Task list component
- `task_detail.html` - Task detail component
- `project_overview.html` - Project overview component

The widgets use vanilla JavaScript and access data via:
```javascript
window.openai?.context?.structuredContent
```

### Adding New Tools

1. Define the input schema in `main.py`
2. Add the tool to `_list_tools()`
3. Implement the handler in `_call_tool_request()`
4. Create or reuse a widget for the response

## Deployment

For production deployment:

1. **Use HTTPS**: The server must be accessible via HTTPS for ChatGPT integration
2. **Set environment variables**: Configure `TASKMASTER_API_KEY` or `TASKMASTER_OAUTH_TOKEN`
3. **Use a production server**: Deploy with gunicorn or similar:
   ```bash
   gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app
   ```
4. **Configure CORS**: The server already allows CORS for all origins in development

## API Reference

### Taskmaster API
- Base URL: `https://taskmaster-speakeasyapi.vercel.app/api`
- Authentication: OAuth2 (Bearer token) or API Key (x-api-key header)
- OpenAPI Spec: See `taskmaster-openapi.yaml`

### MCP Protocol
- Protocol: Model Context Protocol (MCP)
- Transport: HTTP with Server-Sent Events (SSE)
- Content Type: `text/html+skybridge` for widgets

## Troubleshooting

### Server Won't Start

**Import Errors:**
```bash
# Make sure you're in the venv and dependencies are installed
source .venv/bin/activate
uv pip install -r requirements.txt

# Test imports
python -c "from main import app; print('✓ Server imports OK')"
```

**Port Already in Use:**
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Or use a different port
uvicorn main:app --port 8001
```

### Authentication Errors

⚠️ **Most common issue**: Missing API credentials

- **Error: 401 Unauthorized** - No API key/token provided
  - Solution: Set `TASKMASTER_API_KEY` or `TASKMASTER_OAUTH_TOKEN` environment variable

- **Error: 403 Forbidden** - Invalid credentials
  - Solution: Verify your API key/token is correct
  - Test directly: `curl -H "x-api-key: YOUR_KEY" https://taskmaster-speakeasyapi.vercel.app/api/tasks`

- **Check environment variables are set:**
  ```bash
  echo $TASKMASTER_API_KEY  # Should print your key
  ```

### Widget Not Rendering

- Verify the widget HTML file exists in `widgets/`
- Check the browser console for JavaScript errors
- Ensure `structuredContent` is properly formatted in the tool response
- Confirm widget HTML path in main.py matches actual file location

### Connection Issues

- Confirm the server is running on port 8000
- Check firewall settings if accessing remotely
- Verify CORS is properly configured (enabled by default)
- Check server logs for errors: look for traceback in terminal output

### Dependency Issues

**Wrong mcp package installed:**
```bash
# The old modelcontextprotocol package is NOT the same as mcp
pip uninstall modelcontextprotocol  # Remove if present
uv pip install -r requirements.txt  # Reinstall correct packages
```

**Version conflicts:**
```bash
# Start fresh with a new venv
rm -rf .venv
python -m venv .venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

## Contributing

To contribute:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly with the MCP Inspector
5. Submit a pull request

## License

MIT

## Support

For issues or questions:
- Taskmaster API: See the OpenAPI spec in `taskmaster-openapi.yaml`
- OpenAI Apps SDK: https://developers.openai.com/apps-sdk
- MCP Protocol: https://modelcontextprotocol.io

---

Built with the OpenAI Apps SDK and FastMCP for seamless ChatGPT integration.
