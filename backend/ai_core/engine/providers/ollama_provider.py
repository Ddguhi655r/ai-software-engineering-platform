import os

import ollama
from django.conf import settings

from .base_provider import BaseProvider


class OllamaProvider(BaseProvider):
    """
    The local fallback: no key, no quota, no daily limit.

    It had no timeout, while every network provider here uses 120
    seconds. A real run sat on a single planning call for forty-five
    minutes before the user gave up - the request had not failed, it
    was simply never going to return, and nothing was watching for
    that. A stalled call now fails like any other and the chain moves
    on.
    """

    # Generous, because a local model is genuinely slower and the first
    # call also loads several gigabytes into memory. Still finite.
    # 300s per call meant planning - four agents, each retrying JSON up
    # to three times - could block for the better part of an hour with
    # no output, which is exactly what a real run on CPU did. It also
    # sets how long a cancel waits, since a blocking call cannot be
    # interrupted. A local model that has not answered in 90s is not
    # about to; failing lets the chain move to a cloud provider.
    DEFAULT_TIMEOUT = 90

    def __init__(self, model: str | None = None):
        self.model = model or getattr(settings, "OLLAMA_MODEL", "qwen2.5-coder:7b")
        self.host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

        try:
            self.timeout = int(os.environ.get("OLLAMA_TIMEOUT", self.DEFAULT_TIMEOUT))
        except ValueError:
            self.timeout = self.DEFAULT_TIMEOUT

        self._client = ollama.Client(host=self.host, timeout=self.timeout)

    @property
    def name(self):
        return "Ollama"

    def chat(
        self,
        system_prompt,
        user_prompt,
        max_tokens=None,
    ):
        combined = f"{system_prompt}\n{user_prompt}"

        options = {}
        if max_tokens:
            options["num_predict"] = max_tokens

        # Ollama supports constrained JSON output. Without it a small
        # local model (8B) tends to wrap JSON in prose or stop early,
        # which is what made it produce unusable architectures while
        # every cloud provider - all of which DO use JSON mode - worked.
        use_json = "valid JSON" in combined or "Return ONLY valid JSON" in combined

        try:
            response = self._client.chat(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt,
                    },
                    {
                        "role": "user",
                        "content": user_prompt,
                    },
                ],
                format="json" if use_json else None,
                options=options or None,
            )

            return {
                "success": True,
                "data": response["message"]["content"],
            }

        except Exception as ex:
            # Ollama is the last-resort local fallback. If it isn't
            # installed/running there is nothing to wait for, so report it
            # as unavailable rather than stalling the chain.
            return {
                "success": False,
                "_unavailable": True,
                "error": (
                    f"Local Ollama did not answer within {self.timeout}s or is "
                    f"not reachable ({ex}). Check it is installed and running "
                    f"(https://ollama.com), then run: ollama pull {self.model}. "
                    f"On a machine without a graphics card a 7B model is slow - "
                    f"try a smaller one such as qwen2.5-coder:1.5b."
                ),
            }