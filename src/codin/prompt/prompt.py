"""Clean prompt interface for template formatting.

This module provides a simple Prompt class that loads and formats templates
without any direct LLM dependencies.
"""

from __future__ import annotations

import typing as _t
from datetime import datetime

from .base import PromptTemplate, PromptVariant, RenderedPrompt, ToolDefinition
from .registry import PromptRegistry, get_registry


class Prompt:
    """Simple prompt interface for loading and formatting templates.
    
    This class provides a clean separation between prompt template management
    and LLM execution. Use the format() method to get rendered prompt strings
    that can be passed to any LLM's generate() method.
    
    Example:
        # Initialize prompt system
        prompt = Prompt(endpoint="fs://./prompt_templates")
        
        # Format a template
        formatted = await prompt.format(
            "summarize",
            text="Long text to summarize...",
            max_length=100
        )
        
        # Use with any LLM
        result = await llm.generate(formatted)
    """
    
    def __init__(self, endpoint: str | None = None):
        """Initialize the Prompt system.
        
        Args:
            endpoint: Storage endpoint (None for default)
                     - fs://./path/to/templates (local filesystem)  
                     - http://host:port/path (remote HTTP)
        """
        self.endpoint = endpoint
        self._registry: PromptRegistry | None = None
    
    def _get_registry(self) -> PromptRegistry:
        """Get or create the registry instance."""
        if self._registry is None:
            self._registry = get_registry(self.endpoint)
        return self._registry
    
    async def format(
        self,
        name: str,
        /,
        *,
        version: str | None = None,
        conditions: dict[str, _t.Any] | None = None,
        tools: list[ToolDefinition | dict] | None = None,
        **variables: _t.Any,
    ) -> str:
        """Format a prompt template with variables.
        
        Args:
            name: Template name
            version: Template version (optional, defaults to 'latest')
            conditions: Conditions for variant selection (e.g. model_family)
            tools: Optional list of tools to include in context
            **variables: Template variables
            
        Returns:
            Formatted prompt string ready for LLM generation
            
        Raises:
            KeyError: If template not found
            ValueError: If no suitable variant found
        """
        # Get the template
        registry = self._get_registry()
        template = await registry.get_async(name, version)
        
        # Prepare variables with tool context
        all_variables = await self._prepare_variables(variables, tools)
        
        # Add conditions if provided
        final_conditions = conditions or {}
        
        # Render the template
        rendered = template.render(conditions=final_conditions, **all_variables)
        
        return rendered.text
    
    async def format_with_options(
        self,
        name: str,
        /,
        *,
        version: str | None = None,
        conditions: dict[str, _t.Any] | None = None,
        tools: list[ToolDefinition | dict] | None = None,
        **variables: _t.Any,
    ) -> RenderedPrompt:
        """Format a prompt template and return the full rendered object.
        
        This method returns a RenderedPrompt object that includes not just
        the formatted text, but also system prompts, messages, model options,
        and other metadata that might be useful for advanced use cases.
        
        Args:
            name: Template name
            version: Template version (optional, defaults to 'latest')
            conditions: Conditions for variant selection
            tools: Optional list of tools to include in context
            **variables: Template variables
            
        Returns:
            RenderedPrompt object with all formatting details
        """
        # Get the template
        registry = self._get_registry()
        template = await registry.get_async(name, version)
        
        # Prepare variables with tool context
        all_variables = await self._prepare_variables(variables, tools)
        
        # Add conditions if provided
        final_conditions = conditions or {}
        
        # Render the template
        rendered = template.render(conditions=final_conditions, **all_variables)
        
        return rendered
    
    async def get_template(self, name: str, version: str | None = None) -> PromptTemplate:
        """Get a raw template object for inspection.
        
        Args:
            name: Template name
            version: Template version (optional)
            
        Returns:
            PromptTemplate object
        """
        registry = self._get_registry()
        return await registry.get_async(name, version)
    
    async def list_templates(self) -> list[tuple[str, str]]:
        """List all available templates.
        
        Returns:
            List of (name, version) tuples
        """
        registry = self._get_registry()
        return await registry.list_async()
    
    async def save_template(self, template: PromptTemplate) -> None:
        """Save a template to storage.
        
        Args:
            template: Template to save
        """
        registry = self._get_registry()
        await registry.save(template)
    
    def set_endpoint(self, endpoint: str) -> None:
        """Change the storage endpoint.
        
        Args:
            endpoint: New storage endpoint URL
        """
        self.endpoint = endpoint
        self._registry = None  # Force recreation
    
    async def _prepare_variables(
        self, 
        variables: dict[str, _t.Any],
        tools: list[ToolDefinition | dict] | None,
    ) -> dict[str, _t.Any]:
        """Prepare template variables with tools context.
        
        Args:
            variables: Base variables
            tools: Optional tools list
            
        Returns:
            Enhanced variables dictionary
        """
        all_vars = variables.copy()
        
        # Convert tools to ToolDefinition objects if needed
        if tools:
            tool_definitions = []
            for tool in tools:
                if isinstance(tool, dict):
                    tool_definitions.append(ToolDefinition(
                        name=tool.get("name", ""),
                        description=tool.get("description", ""),
                        parameters=tool.get("parameters", {}),
                        metadata=tool.get("metadata"),
                    ))
                else:
                    tool_definitions.append(tool)
            
            # Add tool context variables
            tool_dicts = [
                {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.parameters
                }
                for t in tool_definitions
            ]
            
            all_vars.update({
                "tools": tool_dicts,
                "has_tools": True,
                "tool_descriptions": [f"- {t.name}: {t.description}" for t in tool_definitions],
                "tool_names": [t.name for t in tool_definitions],
            })
        else:
            all_vars.update({
                "has_tools": False,
                "tool_descriptions": [],
                "tool_names": []
            })
        
        return all_vars


# Convenience function for simple use cases
async def format_prompt(
    name: str,
    /,
    *,
    endpoint: str | None = None,
    version: str | None = None,
    conditions: dict[str, _t.Any] | None = None,
    tools: list[ToolDefinition | dict] | None = None,
    **variables: _t.Any,
) -> str:
    """Convenience function to format a prompt without creating a Prompt instance.
    
    Args:
        name: Template name
        endpoint: Storage endpoint (optional)
        version: Template version (optional)
        conditions: Conditions for variant selection
        tools: Optional list of tools
        **variables: Template variables
        
    Returns:
        Formatted prompt string
        
    Example:
        prompt_text = await format_prompt(
            "code_review",
            code=my_code,
            language="python"
        )
        result = await llm.generate(prompt_text)
    """
    prompt = Prompt(endpoint=endpoint)
    return await prompt.format(name, version=version, conditions=conditions, tools=tools, **variables)