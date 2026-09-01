from ai_core.prompts.base_prompt import BasePrompt


class CEOPrompt(BasePrompt):
    """
    CEO Agent Prompt

    Converts a user's idea into a structured Project object.
    """

    def build(self, idea: str) -> str:

        return f"""
{self.system()}

You are the CEO of a software company.

Your responsibility is to transform the client's idea into a complete software project definition.

Return ONLY valid JSON.

The JSON must follow this schema exactly:

{{
    "project_name": "",
    "description": "",
    "project_type": "",
    "backend": {{"framework": ""}},
    "frontend": {{"framework": ""}},
    "database": {{"system": ""}},
    "modules": [],
    "technologies": [],
    "features": [],
    "requirements": []
}}

Rules:

- Return JSON only.
- No markdown.
- No explanations.
- Do not invent unrelated features.
- Choose the most suitable technologies.
- Keep module names short.
- Requirements should be functional requirements.
- Features should represent major capabilities.

Client Idea:

{idea}
"""