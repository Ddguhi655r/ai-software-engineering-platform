from ai_core.prompts.base_prompt import BasePrompt


class PlannerPrompt(BasePrompt):
    """
    Planner Agent Prompt

    Generates a complete implementation plan.
    """

    def build(self, project):

        return f"""
{self.system()}

You are an experienced Software Project Manager.

Your responsibility is to convert the software project
definition into a detailed implementation plan.

Return ONLY valid JSON.

Schema:

{{
    "modules": [
        {{
            "name": "",
            "description": ""
        }}
    ],
    "milestones": [
        {{
            "title": "",
            "description": "",
            "tasks": [
                {{
                    "title": "",
                    "priority": "High"
                }}
            ]
        }}
    ],
    "tasks": [
        {{
            "title": "",
            "priority": "High"
        }}
    ]
}}

Rules:

- Return JSON only.
- No markdown.
- No explanations.
- "modules" lists the main functional modules of the project.
- "milestones" groups related work into delivery stages, each with its own tasks.
- Top-level "tasks" lists the main cross-cutting tasks (setup, deployment, etc.) that are not tied to a single milestone.
- Priority must be:
    High
    Medium
    Low
- Cover backend.
- Cover frontend.
- Cover testing.
- Cover deployment.

Project

{project}
"""