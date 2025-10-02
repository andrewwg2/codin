"""Test the separation between prompt system and LLM execution.

This module verifies that the prompt system can be used independently
of LLM execution, providing clear separation of concerns.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from codin.prompt import Prompt, PromptTemplate, PromptVariant, format_prompt


@pytest.fixture
def mock_registry():
    """Mock registry for testing."""
    registry = MagicMock()
    return registry


@pytest.fixture
def simple_template():
    """Create a simple test template."""
    variant = PromptVariant(
        text="Please summarize the following text in {{ max_length }} words: {{ text }}"
    )
    template = PromptTemplate(
        name="summarize",
        version="1.0",
        variants=[variant]
    )
    return template


@pytest.fixture
def complex_template():
    """Create a complex template with multiple variants and conditions."""
    variants = [
        PromptVariant(
            text="You are a helpful AI assistant. Please summarize: {{ text }}",
            conditions={"model_family": "openai"},
            system_prompt="You are a professional summarizer.",
            model_options={"temperature": 0.3}
        ),
        PromptVariant(
            text="Human: Summarize this text:\n{{ text }}\n\nAssistant:",
            conditions={"model_family": "claude"},
            model_options={"temperature": 0.5}
        ),
        PromptVariant(
            text="Default summary prompt: {{ text }}",
            conditions=None  # Default variant
        )
    ]
    template = PromptTemplate(
        name="summarize_complex",
        version="2.0",
        variants=variants
    )
    return template


class TestPromptClass:
    """Test the new Prompt class functionality."""
    
    async def test_prompt_format_basic(self, simple_template):
        """Test basic prompt formatting without LLM."""
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_async = AsyncMock(return_value=simple_template)
            mock_get_registry.return_value = mock_registry
            
            # Create prompt instance
            prompt = Prompt()
            
            # Format template
            result = await prompt.format(
                "summarize",
                text="This is a long text that needs summarization.",
                max_length=50
            )
            
            # Verify result
            assert result == "Please summarize the following text in 50 words: This is a long text that needs summarization."
            mock_registry.get_async.assert_called_once_with("summarize", None)
    
    async def test_prompt_format_with_conditions(self, complex_template):
        """Test prompt formatting with variant selection based on conditions."""
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_async = AsyncMock(return_value=complex_template)
            mock_get_registry.return_value = mock_registry
        
            prompt = Prompt()
            
            # Test with OpenAI conditions
            result = await prompt.format(
                "summarize_complex",
                text="Test text",
                conditions={"model_family": "openai"}
            )
            assert result == "You are a helpful AI assistant. Please summarize: Test text"
            
            # Test with Claude conditions
            result = await prompt.format(
                "summarize_complex",
                text="Test text",
                conditions={"model_family": "claude"}
            )
            assert result == "Human: Summarize this text:\nTest text\n\nAssistant:"
            
            # Test with no conditions (gets first variant)
            result = await prompt.format(
                "summarize_complex",
                text="Test text"
            )
            assert result == "You are a helpful AI assistant. Please summarize: Test text"
    
    async def test_prompt_format_with_metadata(self, complex_template):
        """Test getting full metadata from prompt formatting."""
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_async = AsyncMock(return_value=complex_template)
            mock_get_registry.return_value = mock_registry
        
            prompt = Prompt()
            
            # Get rendered prompt with metadata
            rendered = await prompt.format_with_metadata(
                "summarize_complex",
                text="Test text",
                conditions={"model_family": "openai"}
            )
            
            # Verify metadata
            assert rendered.text == "You are a helpful AI assistant. Please summarize: Test text"
            assert rendered.system_prompt == "You are a professional summarizer."
            assert rendered.model_options == {"temperature": 0.3}
            assert rendered.variant.model_options.temperature == 0.3
    
    def test_prompt_format_sync(self, simple_template):
        """Test synchronous prompt formatting."""
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get = MagicMock(return_value=simple_template)
            mock_get_registry.return_value = mock_registry
        
            prompt = Prompt()
            
            # Format template synchronously
            result = prompt.format_sync(
                "summarize",
                text="Sync text",
                max_length=30
            )
            
            assert result == "Please summarize the following text in 30 words: Sync text"
            mock_registry.get.assert_called_once_with("summarize", None)


class TestFormatPromptFunction:
    """Test the format_prompt convenience function."""
    
    async def test_format_prompt_function(self, simple_template):
        """Test the global format_prompt function."""
        # Mock Prompt class
        with patch('codin.prompt.run.Prompt') as mock_prompt_class:
            mock_prompt_instance = MagicMock()
            mock_prompt_instance.format = AsyncMock(return_value="Formatted prompt text")
            mock_prompt_class.return_value = mock_prompt_instance
        
            # Use format_prompt
            result = await format_prompt(
                "summarize",
                text="Test text",
                max_length=100
            )
            
            assert result == "Formatted prompt text"
            mock_prompt_instance.format.assert_called_once_with(
                "summarize",
                version=None,
                variables=None,
                conditions=None,
                text="Test text",
                max_length=100
            )


class TestPromptLLMSeparation:
    """Test that prompt system works independently of LLM."""
    
    async def test_no_llm_imports_in_prompt_format(self):
        """Verify that using Prompt.format doesn't import LLM modules."""
        import sys
        
        # Remove LLM modules if already imported
        llm_modules = [m for m in sys.modules.keys() if 'codin.model' in m]
        for module in llm_modules:
            del sys.modules[module]
        
        # Import and use Prompt without triggering LLM imports
        from codin.prompt import Prompt
        
        # Verify LLM modules not imported
        assert 'codin.model.base' not in sys.modules
        assert 'codin.model' not in sys.modules
    
    async def test_prompt_format_without_llm_instance(self, simple_template):
        """Test that prompt formatting works without any LLM instance."""
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_async = AsyncMock(return_value=simple_template)
            mock_get_registry.return_value = mock_registry
        
            # Use Prompt without any LLM
            prompt = Prompt()
            result = await prompt.format(
                "summarize",
                text="No LLM needed",
                max_length=10
            )
            
            assert result == "Please summarize the following text in 10 words: No LLM needed"
            
            # Verify no LLM was created or used
            assert not hasattr(prompt, 'llm')
            assert '_llm' not in prompt.__dict__


class TestPromptUsageExample:
    """Test real-world usage patterns of the separated prompt system."""
    
    async def test_prompt_then_llm_workflow(self, simple_template):
        """Test the recommended workflow: format prompt, then use with LLM."""
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_async = AsyncMock(return_value=simple_template)
            mock_get_registry.return_value = mock_registry
        
            # Step 1: Format prompt
            prompt = Prompt()
            prompt_text = await prompt.format(
                "summarize",
                text="This is a long document about AI and machine learning...",
                max_length=100
            )
            
            assert isinstance(prompt_text, str)
            assert "100 words" in prompt_text
            assert "This is a long document" in prompt_text
            
            # Step 2: Use with any LLM (mocked here)
            mock_llm = MagicMock()
            mock_llm.generate = AsyncMock(return_value="This is the summary...")
            
            # Simulate using the formatted prompt with LLM
            response = await mock_llm.generate(prompt_text)
            
            assert response == "This is the summary..."
            mock_llm.generate.assert_called_once_with(prompt_text)
    
    async def test_multiple_prompts_single_llm(self):
        """Test using multiple prompts with a single LLM instance."""
        # Create multiple templates
        templates = {
            "summarize": PromptTemplate(
                name="summarize",
                variants=[PromptVariant(text="Summarize: {{ text }}")]
            ),
            "translate": PromptTemplate(
                name="translate", 
                variants=[PromptVariant(text="Translate to {{ language }}: {{ text }}")]
            ),
            "analyze": PromptTemplate(
                name="analyze",
                variants=[PromptVariant(text="Analyze the sentiment of: {{ text }}")]
            )
        }
        
        # Mock registry
        with patch('codin.prompt.registry.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_async = AsyncMock(side_effect=lambda name, version: templates[name])
            mock_get_registry.return_value = mock_registry
        
            # Format multiple prompts
            prompt = Prompt()
            
            summary_prompt = await prompt.format("summarize", text="Long text")
            translate_prompt = await prompt.format("translate", text="Hello", language="Spanish")
            analyze_prompt = await prompt.format("analyze", text="I love this!")
            
            # Verify all prompts formatted correctly
            assert summary_prompt == "Summarize: Long text"
            assert translate_prompt == "Translate to Spanish: Hello"
            assert analyze_prompt == "Analyze the sentiment of: I love this!"
            
            # Simulate using with single LLM
            mock_llm = MagicMock()
            mock_llm.generate = AsyncMock()
            responses = []
            for prompt_text in [summary_prompt, translate_prompt, analyze_prompt]:
                response = await mock_llm.generate(prompt_text)
                responses.append(response)
            
            assert mock_llm.generate.call_count == 3