"""Prompt execution utilities for codin agents.

This module provides high-level utilities for executing prompts
with automatic template discovery and LLM integration.

Elegant prompt execution API - simple and concise.

The module provides two main approaches:
1. prompt_run() - All-in-one execution with LLM (backward compatible)
2. format_prompt() - Template rendering only (new, recommended approach)
"""

from __future__ import annotations

import typing as _t
import uuid

# Use agent protocol types directly
from codin.agent.types import Message, Role, TextPart

from .base import Prompt, PromptResponse, ToolDefinition
from .engine import PromptEngine
from .registry import set_endpoint

__all__ = ["format_prompt", "prompt_run", "render_only", "set_endpoint"]

# Global engine instance for convenience
_engine: PromptEngine | None = None
# Global prompt instance for the new API
_prompt: Prompt | None = None


def _get_prompt() -> Prompt:
    """Get or create the global prompt instance."""
    global _prompt
    if _prompt is None:
        _prompt = Prompt()
    return _prompt


async def format_prompt(
    template_name: str,
    /,
    *,
    version: str | None = None,
    variables: dict[str, _t.Any] | None = None,
    conditions: dict[str, _t.Any] | None = None,
    **kwargs: _t.Any,
) -> str:
    """Format a prompt template without LLM execution.
    
    This is the recommended approach for new code, providing clear separation
    between template formatting and LLM execution.
    
    Args:
        template_name: Name of the template to format
        version: Optional template version (defaults to 'latest')
        variables: Dictionary of template variables
        conditions: Conditions for variant selection (e.g., model_family)
        **kwargs: Additional variables passed to template
        
    Returns:
        Formatted prompt string ready for LLM generation
        
    Example:
        # Format a template
        prompt_text = await format_prompt(
            "summarize",
            text="Long article text here...",
            max_length=100
        )
        
        # Use with any LLM
        from codin.model import ModelRegistry
        llm = ModelRegistry.create_llm("gpt-4")
        response = await llm.generate(prompt_text)
    """
    prompt = _get_prompt()
    return await prompt.format(
        template_name,
        version=version,
        variables=variables,
        conditions=conditions,
        **kwargs
    )


def _get_engine() -> PromptEngine:
    """Get or create the global prompt engine."""
    global _engine
    if _engine is None:
        _engine = PromptEngine()
    return _engine


def _convert_tools(tools: list[ToolDefinition | dict] | None) -> list[ToolDefinition] | None:
    """Convert tools to ToolDefinition objects."""
    if not tools:
        return None

    converted = []
    for tool in tools:
        if isinstance(tool, dict):
            converted.append(
                ToolDefinition(
                    name=tool.get("name", ""),
                    description=tool.get("description", ""),
                    parameters=tool.get("parameters", {}),
                    metadata=tool.get("metadata"),
                )
            )
        else:
            converted.append(tool)
    return converted


def _convert_history(history: list[Message | dict] | None) -> list[Message] | None:
    """Convert history to Message objects."""
    if not history:
        return None

    converted = []
    for msg in history:
        if isinstance(msg, dict):
            role = Role.user if msg.get("role") == "user" else Role.agent
            content = msg.get("content", "")

            a2a_msg = Message(
                message_id=msg.get("message_id", str(uuid.uuid4())),
                role=role,
                parts=[TextPart(text=content)],
                context_id=msg.get("context_id"),
                task_id=msg.get("task_id"),
                metadata=msg.get("metadata"),
            )
            converted.append(a2a_msg)
        else:
            converted.append(msg)
    return converted


async def prompt_run(
    name: str,
    /,
    version: str | None = None,
    variables: dict[str, _t.Any] | None = None,
    tools: list[ToolDefinition | dict] | None = None,
    conditions: dict[str, _t.Any] | None = None,
    stream: bool = False,
    **kwargs,
) -> PromptResponse:
    """Execute a prompt template with elegant simplicity.

    Args:
        name: Template name
        version: Template version (optional)
        variables: Template variables
        tools: Available tools
        conditions: Template selection conditions
        stream: Stream response
        **kwargs: Additional variables (including history if needed)

    Returns:
        A2AResponse with result

    Examples:
        # Simple usage
        response = await prompt_run("summarize", text="Long text...")

        # With tools and conditions
        response = await prompt_run(
            "code_assistant",
            tools=[execute_tool, read_file_tool],
            conditions={"model_family": "claude"},
            user_input="Help me debug this code",
            history=conversation_history
        )
    """
    engine = _get_engine()

    # Extract history from kwargs if provided
    history = kwargs.pop("history", None)

    return await engine.run(
        name,
        version=version,
        variables=variables,
        tools=_convert_tools(tools),
        history=_convert_history(history),
        conditions=conditions,
        stream=stream,
        **kwargs,
    )


async def render_only(
    name: str,
    /,
    version: str | None = None,
    variables: dict[str, _t.Any] | None = None,
    conditions: dict[str, _t.Any] | None = None,
    **kwargs,
) -> str:
    """Render a template without executing LLM.

    Args:
        name: Template name
        version: Template version (optional)
        variables: Template variables
        conditions: Template selection conditions
        **kwargs: Additional variables

    Returns:
        Rendered prompt text
    """
    engine = _get_engine()

    rendered = await engine.render_only(name, version=version, variables=variables, conditions=conditions, **kwargs)
    return rendered.text
