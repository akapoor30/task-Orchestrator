"""Semantic Kernel factory — creates a configured kernel with Azure OpenAI or mock LLM.

In mock mode, we bypass semantic-kernel entirely and call plugins directly.
This avoids version compatibility issues when running locally without Azure.
"""

from __future__ import annotations

import json
import asyncio
import logging
from typing import Any, Dict, List

from app.config import get_settings

logger = logging.getLogger(__name__)


class MockKernel:
    """Lightweight mock kernel that calls plugins directly without SK overhead."""

    def __init__(self):
        self._plugins: Dict[str, Any] = {}

    def add_plugin(self, plugin: Any, plugin_name: str):
        self._plugins[plugin_name] = plugin

    async def invoke(self, plugin_name: str, function_name: str, arguments=None, **kwargs):
        plugin = self._plugins.get(plugin_name)
        if not plugin:
            raise ValueError(f"Plugin '{plugin_name}' not found")

        func = getattr(plugin, function_name, None)
        if not func:
            raise ValueError(f"Function '{function_name}' not found in '{plugin_name}'")

        # Extract 'input' from arguments
        input_val = ""
        if arguments and isinstance(arguments, dict):
            input_val = arguments.get("input", "")
        elif kwargs:
            input_val = kwargs.get("input", "")

        result = func(input=input_val)
        return result


def create_kernel():
    """Build and return a configured kernel instance."""
    settings = get_settings()

    if settings.USE_MOCK_LLM:
        logger.info("Using MockKernel (USE_MOCK_LLM=true)")
        return MockKernel()
    else:
        # Only import SK when using real Azure OpenAI
        import semantic_kernel as sk
        from semantic_kernel.connectors.ai.open_ai import AzureChatCompletion

        kernel = sk.Kernel()
        azure_chat = AzureChatCompletion(
            deployment_name=settings.AZURE_OPENAI_DEPLOYMENT_NAME,
            endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
        )
        kernel.add_service(azure_chat)
        logger.info("Using Semantic Kernel with Azure OpenAI")
        return kernel


def invoke_kernel_function_sync(
    kernel, plugin_name: str, function_name: str, **kwargs
) -> str:
    """Synchronous wrapper for Celery workers."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(
            _invoke_kernel_function(kernel, plugin_name, function_name, **kwargs)
        )
    finally:
        loop.close()


async def _invoke_kernel_function(
    kernel, plugin_name: str, function_name: str, **kwargs
) -> str:
    """Invoke a kernel function and return the string result."""
    settings = get_settings()

    if settings.USE_MOCK_LLM:
        result = await kernel.invoke(
            plugin_name=plugin_name,
            function_name=function_name,
            arguments=kwargs,
        )
        return str(result)
    else:
        from semantic_kernel.functions import KernelArguments
        args = KernelArguments(**kwargs)
        result = await kernel.invoke(
            plugin_name=plugin_name,
            function_name=function_name,
            arguments=args,
        )
        return str(result)
