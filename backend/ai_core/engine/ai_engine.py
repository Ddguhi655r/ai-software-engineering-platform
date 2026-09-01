from __future__ import annotations

from ai_core.engine.providers.provider_factory import ProviderFactory
from ai_core.engine.response_parser import ResponseParser


class AIEngine:

    def __init__(self):

        self.provider = ProviderFactory.create()

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ):

        if max_tokens is not None:
            try:
                return self.provider.chat(
                    system_prompt, user_prompt, max_tokens=max_tokens,
                )
            except TypeError:
                # Providers that don't accept a per-call budget still work.
                pass

        return self.provider.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
        )

    JSON_MAX_ATTEMPTS = 3

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ):
        """
        Requests JSON, and retries automatically when the model returns
        malformed JSON.

        Fast/free-tier models (e.g. Gemini Flash) occasionally emit
        slightly invalid JSON - a missing delimiter, a trailing comma,
        an unescaped quote. Failing the entire generation for that is
        wasteful when simply showing the model its own error almost
        always fixes it on the next attempt, so each retry appends the
        exact parser error and the offending text.
        """

        attempt_prompt = user_prompt
        last_error = ""

        for attempt in range(1, self.JSON_MAX_ATTEMPTS + 1):

            result = self.chat(system_prompt, attempt_prompt, max_tokens=max_tokens)

            if not result["success"]:
                return result

            parsed = ResponseParser.parse_json(result["data"])

            if parsed["success"]:
                return parsed

            last_error = parsed["error"]

            if attempt == self.JSON_MAX_ATTEMPTS:
                break

            # The provider may hand back a null/oversized body; normalise
            # it before it is sliced into the correction prompt.
            raw = result.get("data") or ""
            if not isinstance(raw, str):
                raw = str(raw)
            attempt_prompt = (
                f"{user_prompt}\n\n"
                f"--- CORRECTION (attempt {attempt + 1} of {self.JSON_MAX_ATTEMPTS}) ---\n"
                f"Your previous response could not be parsed as JSON.\n"
                f"Parser error: {last_error}\n\n"
                f"Your previous response was:\n{raw[:4000]}\n\n"
                f"Return the SAME content again, corrected so it is strictly "
                f"valid JSON. Output the JSON object/array ONLY - no markdown "
                f"fences, no commentary, no trailing commas, and make sure every "
                f"key is followed by a colon and every string is properly quoted "
                f"and escaped."
            )

        return {
            "success": False,
            "error": (
                f"The AI returned invalid JSON on {self.JSON_MAX_ATTEMPTS} "
                f"consecutive attempts. Last parser error: {last_error}. "
                f"This usually means the selected model struggles with strict "
                f"JSON output - consider switching AI_PROVIDER to a stronger "
                f"model."
            ),
        }

    def generate_code(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
    ):
        """
        Returns the RAW model response deliberately. Extracting the
        actual source out of markdown fences / surrounding prose is done
        by ai_core.verification.response_normalizer.ResponseNormalizer,
        which validates the result with a real parser for the target
        language. Stripping here as well would corrupt the text before
        the normalizer sees it (fence markers removed, prose left
        behind), so this method must not pre-process.
        """

        return self.chat(
            system_prompt,
            user_prompt,
            max_tokens=max_tokens,
        )

    def generate_markdown(
        self,
        system_prompt: str,
        user_prompt: str,
    ):

        result = self.chat(
            system_prompt,
            user_prompt,
        )

        if not result["success"]:
            return result

        return ResponseParser.parse_markdown(
            result["data"]
        )