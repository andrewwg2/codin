# Prompt System Architecture

The Codin prompt system provides a flexible, extensible framework for managing prompt templates with clear separation between template formatting and LLM execution.

## Overview

The prompt system supports:
- **Template Management**: Store and retrieve templates from local filesystem or remote HTTP endpoints
- **Variant Selection**: Choose different prompt variants based on conditions (e.g., model family)
- **Template Rendering**: Format templates with variables using Jinja2 syntax
- **Clear Separation**: Prompt formatting is completely independent of LLM execution

## Key Components

### 1. Prompt Class
The main interface for formatting templates without LLM dependencies:

```python
from codin.prompt import Prompt

prompt = Prompt()
text = await prompt.format(
    "summarize",
    text="Long article...",
    max_length=100
)
# Use with any LLM
response = await llm.generate(text)
```

### 2. Template Storage
Templates can be stored in:
- **Local filesystem**: `fs://./prompt_templates`
- **Remote HTTP server**: `http://server/prompts`

### 3. Template Structure
Templates support multiple variants with conditions:

```yaml
name: summarize
version: 1.0
variants:
  - text: "You are a helpful AI. Summarize: {{ text }}"
    conditions:
      model_family: openai
    system_prompt: "You are a professional summarizer."
    model_options:
      temperature: 0.3
      
  - text: "Human: Summarize this:\n{{ text }}\n\nAssistant:"
    conditions:
      model_family: claude
    model_options:
      temperature: 0.5
```

## Usage Patterns

### Basic Usage
```python
from codin.prompt import format_prompt

# Format a template
prompt_text = await format_prompt(
    "code_review",
    code=code_snippet,
    language="python"
)

# Use with any LLM
from codin.model import ModelRegistry
llm = ModelRegistry.create_llm("gpt-4")
response = await llm.generate(prompt_text)
```

### Advanced Usage with Metadata
```python
from codin.prompt import Prompt

prompt = Prompt()
rendered = await prompt.format_with_metadata(
    "analyze",
    text=text,
    conditions={"model_family": "claude"}
)

# Access system prompt and model options
print(rendered.system_prompt)
print(rendered.model_options)

# Use with LLM
messages = rendered.to_messages()
response = await llm.generate(messages)
```

### Multiple Prompts with Single LLM
```python
prompt = Prompt()

# Format multiple prompts
summary = await prompt.format("summarize", text=article)
translation = await prompt.format("translate", text=text, language="Spanish")
analysis = await prompt.format("analyze", text=review)

# Use single LLM for all
for prompt_text in [summary, translation, analysis]:
    response = await llm.generate(prompt_text)
    process_response(response)
```

## Migration from Legacy API

The legacy `prompt_run` function is still supported but combines template formatting with LLM execution:

```python
# Legacy approach (still works)
response = await prompt_run("summarize", text="...")

# New approach (recommended)
text = await format_prompt("summarize", text="...")
response = await llm.generate(text)
```

## Benefits of Separation

1. **Flexibility**: Use any LLM implementation without modifying prompt code
2. **Testing**: Test prompt formatting independently of LLM behavior
3. **Performance**: Format prompts once, use with multiple LLMs
4. **Clarity**: Clear boundaries between template management and model execution

## Template Best Practices

1. **Use meaningful variant conditions**: Match on model_family, capabilities, etc.
2. **Provide fallback variants**: Include a variant with no conditions as default
3. **Version your templates**: Use semantic versioning for template changes
4. **Document variables**: Include comments about expected template variables

## Configuration

Set the global template storage endpoint:

```python
from codin.prompt import set_endpoint

# Local filesystem
set_endpoint("fs://./my_prompts")

# Remote server
set_endpoint("http://prompt-server:8080")

# Or via environment variable
export CODIN_PROMPT_ENDPOINT="fs://./prompts"
```

## API Reference

### Prompt.format()
```python
async def format(
    template_name: str,
    *,
    version: str | None = None,
    variables: dict[str, Any] | None = None,
    conditions: dict[str, Any] | None = None,
    **kwargs: Any
) -> str
```

Formats a template and returns the rendered text.

### format_prompt()
```python
async def format_prompt(
    template_name: str,
    *,
    version: str | None = None,
    variables: dict[str, Any] | None = None,
    conditions: dict[str, Any] | None = None,
    **kwargs: Any
) -> str
```

Convenience function that creates a Prompt instance and formats the template.

### PromptTemplate
The core template class supporting:
- Multiple variants with conditions
- Jinja2 template syntax
- System prompts and model options
- Message-based formats for chat models