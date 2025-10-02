"""Example demonstrating the separated prompt system.

This example shows how to use the new Prompt class to format templates
independently from LLM execution, providing clean separation of concerns.
"""

import asyncio
from codin.prompt import Prompt, format_prompt
from codin.prompt.base import PromptTemplate, PromptVariant, ToolDefinition


async def basic_usage_example():
    """Basic example of using the Prompt class."""
    # Initialize the prompt system
    prompt = Prompt(endpoint="fs://./prompt_templates")
    
    # Format a template with variables
    formatted_text = await prompt.format(
        "summarize",
        text="This is a long document about artificial intelligence...",
        max_length=100,
        style="concise"
    )
    
    print("Formatted prompt:")
    print(formatted_text)
    print("\n" + "-" * 50 + "\n")
    
    # Now you can use this with any LLM
    # result = await llm.generate(formatted_text)


async def with_model_conditions_example():
    """Example using model conditions for variant selection."""
    prompt = Prompt()
    
    # Format with specific model conditions
    # This will select the best variant based on model family
    claude_prompt = await prompt.format(
        "code_review",
        conditions={"model_family": "claude", "model_provider": "anthropic"},
        code="def hello(): print('world')",
        language="python"
    )
    
    gpt_prompt = await prompt.format(
        "code_review", 
        conditions={"model_family": "openai", "model_provider": "openai"},
        code="def hello(): print('world')",
        language="python"
    )
    
    print("Claude variant:")
    print(claude_prompt[:200] + "...")
    print("\nGPT variant:")
    print(gpt_prompt[:200] + "...")
    print("\n" + "-" * 50 + "\n")


async def with_tools_example():
    """Example including tools in the prompt context."""
    prompt = Prompt()
    
    # Define some tools
    tools = [
        ToolDefinition(
            name="execute_code",
            description="Execute Python code and return the output",
            parameters={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Python code to execute"}
                },
                "required": ["code"]
            }
        ),
        ToolDefinition(
            name="read_file",
            description="Read contents of a file",
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "File path to read"}
                },
                "required": ["path"]
            }
        )
    ]
    
    # Format with tools
    formatted = await prompt.format(
        "assistant",
        tools=tools,
        user_query="Can you help me read and analyze config.yaml?"
    )
    
    print("Prompt with tools:")
    print(formatted)
    print("\n" + "-" * 50 + "\n")


async def advanced_usage_example():
    """Advanced example with full rendered prompt details."""
    prompt = Prompt()
    
    # Get the full rendered prompt object
    rendered = await prompt.format_with_options(
        "chat",
        conditions={"model_family": "claude"},
        tools=[],
        user_message="Explain quantum computing",
        context="educational"
    )
    
    print("Full rendered prompt details:")
    print(f"Template: {rendered.template.name}@{rendered.template.version}")
    print(f"Selected variant: {rendered.variant.conditions}")
    print(f"System prompt: {rendered.system_prompt}")
    print(f"Main text: {rendered.text[:100]}...")
    print(f"Model options: {rendered.model_options}")
    print("\n" + "-" * 50 + "\n")


async def create_custom_template_example():
    """Example of creating and saving a custom template."""
    prompt = Prompt()
    
    # Create a new template with variants
    template = PromptTemplate(
        name="custom_analyzer",
        version="1.0",
        variants=[
            PromptVariant(
                text="Analyze the following {{data_type}}: {{data}}",
                conditions={"simple": True}
            ),
            PromptVariant(
                text="""You are an expert {{data_type}} analyst.

Please analyze the following {{data_type}} with attention to:
- Key patterns and insights
- Potential issues or anomalies  
- Recommendations for improvement

{{data_type|upper}}: {{data}}

Provide a detailed analysis.""",
                conditions={"detailed": True},
                system_prompt="You are a professional data analyst with expertise in various domains."
            )
        ]
    )
    
    # Save the template
    await prompt.save_template(template)
    
    # Use it immediately
    simple_analysis = await prompt.format(
        "custom_analyzer",
        version="1.0",
        conditions={"simple": True},
        data_type="code",
        data="print('hello')"
    )
    
    detailed_analysis = await prompt.format(
        "custom_analyzer",
        version="1.0", 
        conditions={"detailed": True},
        data_type="code",
        data="print('hello')"
    )
    
    print("Simple variant:")
    print(simple_analysis)
    print("\nDetailed variant:")
    print(detailed_analysis[:200] + "...")
    print("\n" + "-" * 50 + "\n")


async def integration_with_llm_example():
    """Example showing integration with BaseLLM."""
    from codin.model import ModelRegistry
    
    # Initialize prompt system
    prompt = Prompt()
    
    # Format a prompt
    formatted_prompt = await prompt.format(
        "summarize",
        text="Machine learning is a subset of artificial intelligence...",
        max_length=50
    )
    
    # Create an LLM instance (example with OpenAI)
    # llm = ModelRegistry.create_llm("gpt-3.5-turbo")
    
    # Generate response - clean separation!
    # response = await llm.generate(formatted_prompt)
    
    print("Example integration code:")
    print("""
    # 1. Format your prompt
    formatted_prompt = await prompt.format("template_name", **variables)
    
    # 2. Use with any LLM
    llm = ModelRegistry.create_llm("gpt-3.5-turbo")
    response = await llm.generate(formatted_prompt)
    
    # 3. Or with streaming
    async for chunk in llm.generate(formatted_prompt, stream=True):
        print(chunk, end='')
    """)
    print("\n" + "-" * 50 + "\n")


async def convenience_function_example():
    """Example using the convenience function."""
    # One-liner prompt formatting
    formatted = await format_prompt(
        "debug",
        error_message="IndexError: list index out of range",
        code_context="items = []\nprint(items[0])",
        language="python"
    )
    
    print("Using convenience function:")
    print(formatted)
    print("\n" + "-" * 50 + "\n")


async def main():
    """Run all examples."""
    print("=== Prompt System Separation Examples ===\n")
    
    try:
        # Create a sample template for examples
        prompt = Prompt(endpoint="fs://./prompt_templates") 
        template = PromptTemplate(
            name="summarize",
            version="latest",
            text="Please summarize the following text in {{max_length}} words:\n\n{{text}}"
        )
        await prompt.save_template(template)
        
        # Run examples
        await basic_usage_example()
        await with_model_conditions_example()
        await with_tools_example()
        await advanced_usage_example()
        await create_custom_template_example()
        await integration_with_llm_example()
        await convenience_function_example()
        
    except Exception as e:
        print(f"Note: Some examples may fail if templates don't exist: {e}")
        print("Creating basic examples that work without pre-existing templates...\n")
        
        # Show the integration pattern even without templates
        await integration_with_llm_example()


if __name__ == "__main__":
    asyncio.run(main())