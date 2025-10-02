# Prompt System Architecture - Separation from LLM

## Overview

The Codin prompt system has been refactored to provide clean separation between prompt template management and LLM execution. This architectural change improves modularity, testability, and flexibility.

## Key Changes

### 1. New `Prompt` Class

The new `Prompt` class provides a simple, LLM-agnostic interface for formatting templates:

```python
from codin.prompt import Prompt

# Initialize prompt system
prompt = Prompt(endpoint="fs://./prompt_templates")

# Format a template
formatted_text = await prompt.format(
    "summarize",
    text="Long document...",
    max_length=100
)

# Use with any LLM
result = await llm.generate(formatted_text)
```

### 2. Clean Separation of Concerns

The prompt system is now organized into distinct layers:

- **Storage Layer** (`storage.py`): Handles template persistence (filesystem, HTTP)
- **Registry Layer** (`registry.py`): Manages template discovery and caching
- **Template Layer** (`base.py`): Defines template structure and rendering logic
- **Interface Layer** (`prompt.py`): Provides clean API for template formatting

### 3. No LLM Dependencies

The `Prompt` class and related components have no dependencies on `BaseLLM` or any model implementations. This allows:

- Using the prompt system with any LLM implementation
- Testing prompts without requiring LLM setup
- Switching between different LLM providers easily

## API Reference

### Basic Usage

```python
from codin.prompt import Prompt, format_prompt

# Method 1: Using Prompt instance
prompt = Prompt()
formatted = await prompt.format("template_name", var1="value1", var2="value2")

# Method 2: Using convenience function
formatted = await format_prompt("template_name", var1="value1", var2="value2")
```

### Advanced Features

#### Variant Selection

Templates can have multiple variants selected based on conditions:

```python
# Format with model-specific variant
formatted = await prompt.format(
    "code_review",
    conditions={"model_family": "claude"},
    code="def hello(): pass"
)
```

#### Tool Context

Include tool definitions in the prompt context:

```python
tools = [
    ToolDefinition(
        name="calculator",
        description="Perform calculations",
        parameters={...}
    )
]

formatted = await prompt.format(
    "assistant",
    tools=tools,
    query="Calculate 2+2"
)
```

#### Full Rendered Details

Get complete rendering information including system prompts and model options:

```python
rendered = await prompt.format_with_options(
    "chat",
    user_message="Hello"
)

print(rendered.text)           # Main prompt text
print(rendered.system_prompt)  # System prompt if defined
print(rendered.model_options)  # Model-specific options
```

## Template Structure

Templates support rich features while remaining simple:

```yaml
name: code_review
version: 1.0
variants:
  - text: |
      Review this {{language}} code:
      ```{{language}}
      {{code}}
      ```
    conditions:
      simple: true
      
  - text: |
      You are an expert {{language}} developer.
      
      Please review the following code for:
      - Code quality and best practices
      - Potential bugs or issues
      - Performance considerations
      
      Code:
      ```{{language}}
      {{code}}
      ```
    conditions:
      detailed: true
    system_prompt: "You are a senior software engineer with expertise in code review."
    model_options:
      temperature: 0.3
      max_tokens: 1000
```

## Migration Guide

### Old Approach (Integrated with LLM)

```python
# Old: Direct LLM integration
from codin.prompt import prompt_run

response = await prompt_run(
    "summarize",
    text="Document content...",
    stream=True
)
```

### New Approach (Separated)

```python
# New: Separate formatting and generation
from codin.prompt import Prompt
from codin.model import ModelRegistry

# Format prompt
prompt = Prompt()
formatted = await prompt.format(
    "summarize",
    text="Document content..."
)

# Generate with any LLM
llm = ModelRegistry.create_llm("gpt-3.5-turbo")
response = await llm.generate(formatted, stream=True)
```

## Benefits

1. **Modularity**: Prompt system can be used independently of LLM choice
2. **Testability**: Templates can be tested without LLM dependencies
3. **Flexibility**: Easy to switch between different LLM providers
4. **Simplicity**: Clean, focused API for each component
5. **Extensibility**: Easy to add new storage backends or template features

## Backward Compatibility

The original `prompt_run` function is still available for backward compatibility, but new code should use the separated approach for better architecture.

## Storage Endpoints

The prompt system supports multiple storage backends:

- **Local Filesystem**: `fs://./prompt_templates`
- **Remote HTTP**: `http://server:port/templates`
- **Environment Variable**: Set `CODIN_PROMPT_ENDPOINT`

## Best Practices

1. **Initialize Once**: Create a single `Prompt` instance and reuse it
2. **Use Conditions**: Leverage variant selection for model-specific prompts
3. **Template Variables**: Use meaningful variable names in templates
4. **Error Handling**: Handle `KeyError` for missing templates
5. **Async Usage**: The API is async-first for better performance

## Example Integration

```python
from codin.prompt import Prompt
from codin.model import ModelRegistry

class MyAgent:
    def __init__(self):
        self.prompt = Prompt()
        self.llm = ModelRegistry.create_llm("claude-3-sonnet")
    
    async def summarize(self, text: str) -> str:
        # Format prompt
        formatted = await self.prompt.format(
            "summarize",
            text=text,
            max_length=100
        )
        
        # Generate summary
        return await self.llm.generate(formatted)
    
    async def code_review(self, code: str, language: str) -> str:
        # Format with conditions
        formatted = await self.prompt.format(
            "code_review",
            conditions={"model_family": "claude"},
            code=code,
            language=language
        )
        
        # Generate review
        return await self.llm.generate(
            formatted,
            temperature=0.3
        )
```

This architecture provides a clean, maintainable approach to prompt management that scales with your application's needs.