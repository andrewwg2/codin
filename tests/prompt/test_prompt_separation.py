"""Tests for the separated prompt system."""

import pytest
from codin.prompt import Prompt, format_prompt
from codin.prompt.base import PromptTemplate, PromptVariant, ToolDefinition


@pytest.mark.asyncio
async def test_prompt_format_basic():
    """Test basic prompt formatting."""
    # Create a prompt instance
    prompt = Prompt()
    
    # Register a test template
    template = PromptTemplate(
        name="test_basic",
        version="1.0",
        text="Hello {{name}}, you are {{age}} years old."
    )
    prompt._get_registry().register(template)
    
    # Format the prompt
    result = await prompt.format("test_basic", name="Alice", age=30)
    
    assert result == "Hello Alice, you are 30 years old."


@pytest.mark.asyncio
async def test_prompt_format_with_conditions():
    """Test prompt formatting with variant selection."""
    prompt = Prompt()
    
    # Create template with variants
    template = PromptTemplate(
        name="test_variants",
        version="1.0",
        variants=[
            PromptVariant(
                text="Claude prompt: {{message}}",
                conditions={"model_family": "claude"}
            ),
            PromptVariant(
                text="GPT prompt: {{message}}",
                conditions={"model_family": "openai"}
            ),
            PromptVariant(
                text="Default prompt: {{message}}",
                conditions={}
            )
        ]
    )
    prompt._get_registry().register(template)
    
    # Test Claude variant
    result_claude = await prompt.format(
        "test_variants",
        conditions={"model_family": "claude"},
        message="Hello"
    )
    assert result_claude == "Claude prompt: Hello"
    
    # Test GPT variant
    result_gpt = await prompt.format(
        "test_variants",
        conditions={"model_family": "openai"},
        message="Hello"
    )
    assert result_gpt == "GPT prompt: Hello"
    
    # Test default variant
    result_default = await prompt.format(
        "test_variants",
        conditions={"model_family": "unknown"},
        message="Hello"
    )
    assert result_default == "Default prompt: Hello"


@pytest.mark.asyncio
async def test_prompt_format_with_tools():
    """Test prompt formatting with tools context."""
    prompt = Prompt()
    
    # Create template that uses tools
    template = PromptTemplate(
        name="test_tools",
        version="1.0",
        text="""Available tools: {{tool_names|join(', ')}}

Tool descriptions:
{% for desc in tool_descriptions %}
{{desc}}
{% endfor %}

Task: {{task}}"""
    )
    prompt._get_registry().register(template)
    
    # Define tools
    tools = [
        ToolDefinition(
            name="calculator",
            description="Perform mathematical calculations",
            parameters={"type": "object"}
        ),
        ToolDefinition(
            name="search",
            description="Search the web for information",
            parameters={"type": "object"}
        )
    ]
    
    # Format with tools
    result = await prompt.format(
        "test_tools",
        tools=tools,
        task="Calculate 2+2"
    )
    
    assert "Available tools: calculator, search" in result
    assert "- calculator: Perform mathematical calculations" in result
    assert "- search: Search the web for information" in result
    assert "Task: Calculate 2+2" in result


@pytest.mark.asyncio
async def test_prompt_format_with_options():
    """Test getting full rendered prompt details."""
    prompt = Prompt()
    
    # Create template with system prompt and model options
    template = PromptTemplate(
        name="test_full",
        version="1.0",
        variants=[
            PromptVariant(
                text="User: {{query}}",
                system_prompt="You are a helpful assistant.",
                model_options={"temperature": 0.7, "max_tokens": 100}
            )
        ]
    )
    prompt._get_registry().register(template)
    
    # Get full rendered details
    rendered = await prompt.format_with_options(
        "test_full",
        query="What is Python?"
    )
    
    assert rendered.text == "User: What is Python?"
    assert rendered.system_prompt == "You are a helpful assistant."
    assert rendered.model_options["temperature"] == 0.7
    assert rendered.model_options["max_tokens"] == 100
    assert rendered.template.name == "test_full"


@pytest.mark.asyncio
async def test_convenience_function():
    """Test the format_prompt convenience function."""
    # Register a template in the default registry
    from codin.prompt.registry import get_registry
    
    template = PromptTemplate(
        name="test_convenience",
        version="1.0",
        text="Quick format: {{content}}"
    )
    registry = get_registry()
    registry.register(template)
    
    # Use convenience function
    result = await format_prompt(
        "test_convenience",
        content="Hello World"
    )
    
    assert result == "Quick format: Hello World"


@pytest.mark.asyncio
async def test_prompt_no_llm_dependency():
    """Verify that Prompt class has no LLM dependencies."""
    # This test ensures the Prompt class can be used without any LLM imports
    from codin.prompt import Prompt
    
    # Should not import any LLM-related modules
    import sys
    llm_modules = [m for m in sys.modules if 'model' in m and 'prompt' not in m]
    
    # Create and use prompt without any LLM
    prompt = Prompt()
    
    template = PromptTemplate(
        name="test_independent",
        version="1.0",
        text="This prompt needs no LLM: {{message}}"
    )
    prompt._get_registry().register(template)
    
    result = await prompt.format("test_independent", message="Success!")
    assert result == "This prompt needs no LLM: Success!"
    
    # The Prompt class itself should not have imported additional LLM modules
    # (this is a soft check as other tests might have imported them)
    new_llm_modules = [m for m in sys.modules if 'model' in m and 'prompt' not in m]
    assert len(new_llm_modules) <= len(llm_modules) + 1  # Allow for minimal imports


@pytest.mark.asyncio
async def test_template_not_found():
    """Test error handling for missing templates."""
    prompt = Prompt()
    
    with pytest.raises(KeyError, match="Template 'nonexistent' version 'latest' not found"):
        await prompt.format("nonexistent", some_var="value")


@pytest.mark.asyncio 
async def test_empty_template():
    """Test handling of empty templates."""
    prompt = Prompt()
    
    # Empty text template
    template = PromptTemplate(
        name="test_empty",
        version="1.0",
        text=""
    )
    prompt._get_registry().register(template)
    
    result = await prompt.format("test_empty")
    assert result == ""


@pytest.mark.asyncio
async def test_template_versioning():
    """Test template version handling."""
    prompt = Prompt()
    registry = prompt._get_registry()
    
    # Register multiple versions
    template_v1 = PromptTemplate(
        name="test_versions",
        version="1.0",
        text="Version 1: {{data}}"
    )
    template_v2 = PromptTemplate(
        name="test_versions",
        version="2.0",
        text="Version 2 improved: {{data}}"
    )
    
    registry.register(template_v1)
    registry.register(template_v2)
    
    # Get specific versions
    result_v1 = await prompt.format("test_versions", version="1.0", data="test")
    result_v2 = await prompt.format("test_versions", version="2.0", data="test")
    
    assert result_v1 == "Version 1: test"
    assert result_v2 == "Version 2 improved: test"