import os

from django.conf import settings

from .claude_provider import ClaudeProvider
from .deepseek_provider import DeepSeekProvider
from .gemini_provider import GeminiProvider
from .groq_provider import GroqProvider
from .cerebras_provider import CerebrasProvider
from .custom_provider import CustomProvider
from .ollama_provider import OllamaProvider
from .openai_provider import OpenAIProvider
from .openrouter_provider import OpenRouterProvider
from .nvidia_provider import NvidiaProvider


class ProviderFactory:

    _providers = {
        "ollama": OllamaProvider,
        # Any OpenAI-compatible endpoint, configured from .env alone.
        "custom": CustomProvider,
        "openai": OpenAIProvider,
        "claude": ClaudeProvider,
        "gemini": GeminiProvider,
        "deepseek": DeepSeekProvider,
        "groq": GroqProvider,
        "cerebras": CerebrasProvider,
        "openrouter": OpenRouterProvider,
        "nvidia": NvidiaProvider,
    }

    @classmethod
    def create_named(cls, provider_name: str):
        """
        Builds one specific provider by name.
        """

        provider_class = cls._providers.get((provider_name or "").lower())

        if provider_class is None:
            raise ValueError(
                f"Unsupported AI provider: '{provider_name}'. "
                f"Supported: {', '.join(sorted(cls._providers))}, auto."
            )

        return provider_class()

    @classmethod
    def create(cls):
        """
        Builds the configured provider.

        AI_PROVIDER=auto (the default) returns a FallbackProvider that
        tries each provider in AI_PROVIDER_CHAIN until one works. Free
        AI tiers change often - a model gets retired, or a previously
        free model moves behind billing - and "auto" means that stops
        being something the user has to diagnose and reconfigure
        mid-generation.
        """

        provider_name = os.environ.get("AI_PROVIDER") or getattr(
            settings, "AI_PROVIDER", "auto"
        )
        provider_name = provider_name.lower()

        if provider_name in ("auto", "fallback", "chain"):
            from .fallback_provider import FallbackProvider
            return FallbackProvider()

        return cls.create_named(provider_name)
