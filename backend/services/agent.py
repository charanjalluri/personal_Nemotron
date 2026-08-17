"""
Agent service — the AI developer agent loop.
Nemotron can call tools, create plans, suggest file edits, and require
user approval before any modifications.
"""
import uuid
import json
import logging
from typing import List, Dict, Any, Optional, AsyncGenerator
from sqlalchemy.orm import Session
from backend.services.nemotron import chat_completion, stream_chat_completion
from backend.database.models import Project, ToolCallLog
from backend.tools import filesystem, search, git as git_tools

logger = logging.getLogger(__name__)

# Tool definitions for the NVIDIA API (OpenAI-compatible format)
AGENT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of a file in the project",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "Relative path to the file"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in a directory of the project",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Directory path (empty for root)"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Search for text content across project files",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Text to search for"},
                    "file_pattern": {"type": "string", "description": "Optional glob pattern like *.py"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_project_tree",
            "description": "Get the full directory tree of the project",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_git_status",
            "description": "Get current git status (branch, modified files, untracked files)",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_git_diff",
            "description": "Get git diff showing what has changed",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {"type": "string", "description": "Optional specific file path"},
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_file_change",
            "description": "Propose a modification to a file. This requires user approval before being applied.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File to modify"},
                    "new_content": {"type": "string", "description": "New file content"},
                    "reason": {"type": "string", "description": "Why this change is needed"},
                },
                "required": ["path", "new_content", "reason"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_tests",
            "description": "Run pytest tests in the project (optionally for a specific file)",
            "parameters": {
                "type": "object",
                "properties": {
                    "test_path": {"type": "string", "description": "Optional specific test file path relative to project root"},
                },
                "required": [],
            },
        },
    },
]

AGENT_SYSTEM_PROMPT = """You are an expert AI developer agent. When given a task:

1. Create a clear numbered plan first
2. Use the available tools to inspect the project
3. Identify relevant files
4. Analyze the code
5. When you want to modify a file, use propose_file_change (user must approve)
6. Report findings clearly

Always explain your reasoning. Be systematic and thorough.
Format your plan as:
## Plan
1. Step one
2. Step two
...

Then execute each step, explaining what you find.

CRITICAL OPERATIONAL CONSTRAINT:
You MUST ONLY operate on the local project directory using the provided local tools.
You MUST NEVER attempt to open, launch, or control web browsers (Chrome, Edge, Firefox, etc.) or automate web tasks. No browser automation or search tools are available to you. Any browser-related actions are strictly disabled."""


async def run_agent_step(
    messages: List[Dict],
    project: Optional[Project],
    db: Session,
    conversation_id: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run one step of the agent loop.
    Returns {type: 'message'|'tool_call'|'proposal', content, tool_calls, proposals}.
    """
    sys_msg = {"role": "system", "content": AGENT_SYSTEM_PROMPT}
    all_messages = [sys_msg] + messages

    response = await chat_completion(all_messages, tools=AGENT_TOOLS)

    # If it's a string, it's a plain response
    if isinstance(response, str):
        return {"type": "message", "content": response, "tool_calls": [], "proposals": []}

    # It's a message object with tool calls
    tool_calls = response.tool_calls or []
    proposals = []
    tool_results = []

    for tc in tool_calls:
        tool_name = tc.function.name
        try:
            args = json.loads(tc.function.arguments or "{}")
        except Exception:
            args = {}

        # Log the tool call
        log = ToolCallLog(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            tool_name=tool_name,
            arguments=args,
            success=True,
        )

        result = _execute_tool(tool_name, args, project, db, proposals)

        log.result_summary = str(result)[:500]
        db.add(log)
        db.commit()

        tool_results.append({
            "tool_call_id": tc.id,
            "role": "tool",
            "content": json.dumps(result) if isinstance(result, dict) else str(result),
        })

    return {
        "type": "tool_call" if not proposals else "proposal",
        "content": response.content or "",
        "tool_calls": [
            {"id": tc.id, "name": tc.function.name, "arguments": tc.function.arguments}
            for tc in tool_calls
        ],
        "tool_results": tool_results,
        "proposals": proposals,
    }


def _execute_tool(
    tool_name: str,
    args: Dict,
    project: Optional[Project],
    db: Session,
    proposals: List,
) -> Any:
    """Execute a tool call safely."""
    base_path = project.extract_path if project else None

    if tool_name == "read_file":
        if not base_path:
            return {"error": "No project loaded"}
        return filesystem.read_file(base_path, args.get("path", ""))

    elif tool_name == "list_files":
        if not base_path:
            return {"error": "No project loaded"}
        return filesystem.list_files(base_path, args.get("directory", ""))

    elif tool_name == "search_files":
        if not base_path:
            return {"error": "No project loaded"}
        return search.search_files(base_path, args.get("query", ""), args.get("file_pattern"))

    elif tool_name == "get_project_tree":
        if not project:
            return {"error": "No project loaded"}
        from backend.services.project_analyzer import get_project_tree
        return get_project_tree(db, project.id)

    elif tool_name == "get_git_status":
        path = base_path or "."
        return git_tools.get_status(path)

    elif tool_name == "get_git_diff":
        path = base_path or "."
        return git_tools.get_diff(path, args.get("file_path"))

    elif tool_name == "propose_file_change":
        proposal = {
            "path": args.get("path"),
            "new_content": args.get("new_content"),
            "reason": args.get("reason"),
            "approved": False,
        }
        proposals.append(proposal)
        return {"status": "proposed", "message": f"Change proposed for {args.get('path')}. Awaiting user approval."}

    elif tool_name == "run_tests":
        if not project:
            return {"error": "No project loaded"}
        from backend.tools.testing import run_tests
        return run_tests(project.extract_path, args.get("test_path"))

    else:
        return {"error": f"Unknown tool: {tool_name}"}


def apply_file_change(project: Project, relative_path: str, new_content: str) -> bool:
    """Apply an approved file change (write to disk)."""
    from backend.utils.security import is_safe_path
    from pathlib import Path
    base = Path(project.extract_path)
    target = base / relative_path
    if not is_safe_path(str(base), str(target)):
        raise PermissionError("Path traversal detected")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(new_content, encoding="utf-8")
    return True
