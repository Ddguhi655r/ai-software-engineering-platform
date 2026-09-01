"""
Backwards-compatible import path.

Fence-stripping logic is shared with ResponseParser.parse_code to avoid
maintaining two copies of the same regex-based cleanup.
"""

from ai_core.engine.response_parser import ResponseParser


class CodeParser:

    @staticmethod
    def parse(text: str):
        return ResponseParser.parse_code(text)
