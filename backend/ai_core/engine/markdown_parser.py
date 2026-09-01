"""
Backwards-compatible import path; delegates to ResponseParser.parse_markdown.
"""

from ai_core.engine.response_parser import ResponseParser


class MarkdownParser:

    @staticmethod
    def parse(text: str):
        return ResponseParser.parse_markdown(text)
