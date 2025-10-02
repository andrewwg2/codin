"""Simplified prompt execution engine without LLM dependencies.

This module provides a clean prompt engine that focuses on template
rendering and formatting without any direct LLM interaction.
"""

from __future__ import annotations

import logging
import typing as _t
from datetime import datetime

from .base import PromptTemplate, RenderedPrompt, ToolDefinition
from .registry import get_registry

__all__ = ["SimplePromptEngine"]

logger = logging.getLogger("codin.prompt.engine_v2")


class SimplePromptEngine:
    """Simplified prompt engine focused on template rendering.
    
    This engine handles template loading, variant selection, and rendering
    without any LLM dependencies. The rendered prompts can then be used
    with any LLM implementation.
    """

    def __init__(self, endpoint: str | None = None):
        """Initialize prompt engine.

        Args:
            endpoint: Storage endpoint (None for default)
        """
        self.endpoint = endpoint

    async def render(
        self,
        name: str,
        /,
        *,
        version: str | None = None,
        variables: dict[str, _t.Any] | None = None,
        tools: list[ToolDefinition] | None = None,
        conditions: dict[str, _t.Any] | None = None,
        **kwargs,
    ) -> RenderedPrompt:
        """Render a prompt template.

        Args:
            name: Template name
            version: Template version (optional)
            variables: Template variables
            tools: Available tools for context
            conditions: Template selection conditions
            **kwargs: Additional variables

        Returns:
            RenderedPrompt instance with formatted content

        Raises:
            KeyError: If template not found
            ValueError: If no suitable variant found
        """
        # Load template
        registry = get_registry(self.endpoint)
        template = await registry.get_async(name, version)

        # Prepare all variables
        all_variables = await self._prepare_variables(variables, tools, **kwargs)

        # Use conditions for variant selection
        final_conditions = conditions or {}

        # Get best variant
        variant = template.get_best_variant(final_conditions)
        if not variant:
            raise ValueError(f"No suitable variant found for template {name}")

        # Render template
        rendered_prompt = template.render(conditions=final_conditions, **all_variables)

        logger.debug(
            "Rendered template %s@%s with %d variables",
            template.name,
            template.version,
            len(all_variables)
        )

        return rendered_prompt

    async def render_text(
        self,
        name: str,
        /,
        *,
        version: str | None = None,
        variables: dict[str, _t.Any] | None = None,
        tools: list[ToolDefinition] | None = None,
        conditions: dict[str, _t.Any] | None = None,
        **kwargs,
    ) -> str:
        """Render a template and return just the text.

        Args:
            name: Template name
            version: Template version (optional)
            variables: Template variables
            tools: Available tools for context
            conditions: Template selection conditions
            **kwargs: Additional variables

        Returns:
            Rendered prompt text
        """
        rendered = await self.render(
            name,
            version=version,
            variables=variables,
            tools=tools,
            conditions=conditions,
            **kwargs
        )
        return rendered.text

    async def _prepare_variables(
        self,
        variables: dict[str, _t.Any] | None,
        tools: list[ToolDefinition] | None,
        **kwargs
    ) -> dict[str, _t.Any]:
        """Prepare template variables with tools context.

        Args:
            variables: Base variables
            tools: Optional tools list
            **kwargs: Additional keyword variables

        Returns:
            Complete variables dictionary
        """
        all_vars = (variables or {}) | kwargs

        # Add tool context
        if tools:
            tool_dicts = [
                {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters
                }
                for t in tools
            ]
            all_vars.update({
                "tools": tool_dicts,
                "has_tools": True,
                "tool_descriptions": [f"- {t.name}: {t.description}" for t in tools],
                "tool_names": [t.name for t in tools],
            })
        else:
            all_vars.update({
                "has_tools": False,
                "tool_descriptions": [],
                "tool_names": []
            })

        return all_vars

    def detect_model_conditions(self, model_name: str) -> dict[str, _t.Any]:
        """Detect model family and provider from model name.
        
        This is a utility method that can be used to generate conditions
        for template variant selection based on a model name.

        Args:
            model_name: Name of the model (e.g., "claude-3-sonnet", "gpt-4")

        Returns:
            Dictionary with model_family and model_provider
        """
        model_lower = model_name.lower()

        # Simple model family detection
        if "claude" in model_lower:
            family, provider = "claude", "anthropic"
        elif "gpt" in model_lower or "openai" in model_lower:
            family, provider = "openai", "openai"
        elif "gemini" in model_lower or "google" in model_lower:
            family, provider = "google", "google"
        elif "llama" in model_lower:
            family, provider = "llama", "meta"
        elif "mixtral" in model_lower or "mistral" in model_lower:
            family, provider = "mistral", "mistral"
        else:
            family, provider = "unknown", "unknown"

        return {
            "model": model_name,
            "model_family": family,
            "model_provider": provider,
        }