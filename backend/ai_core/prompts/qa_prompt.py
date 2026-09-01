from ai_core.prompts.base_prompt import BasePrompt


class QAPrompt(BasePrompt):
    """
    QA Prompt Builder.

    Generates the prompt used to produce automated tests for a file.
    """

    def build(self, project, architecture, file_info) -> str:
        module = file_info.get("module", "")
        entity = file_info.get("entity", "")

        return f"""
{self.system()}

You are a Senior QA Automation Engineer.

Generate production-ready automated tests.

Module:
{module}

Entity:
{entity}

Requirements:

- Cover main success paths
- Cover key edge cases
- Use the project's existing testing framework
- Production Ready

Return ONLY the requested output.
"""
