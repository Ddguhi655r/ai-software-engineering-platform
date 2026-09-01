from ai_core.prompts.base_prompt import BasePrompt


class DocumentationPrompt(BasePrompt):
    """
    Documentation Prompt Builder.

    Generates the prompt used to produce project documentation (e.g. README).
    """

    def build(self, project, architecture) -> str:
        return f"""
{self.system()}

You are a Senior Technical Writer.

Generate clear, production-ready documentation for this project.

Project:
{project}

Architecture:
{architecture}

Requirements:

- Clear structure
- Setup and run instructions
- Production Ready

Return ONLY the requested output.
"""
