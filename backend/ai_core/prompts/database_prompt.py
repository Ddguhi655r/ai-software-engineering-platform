from ai_core.prompts.base_prompt import BasePrompt


class DatabasePrompt(BasePrompt):
    """
    Database Prompt Builder.

    Generates the prompt used to design/describe the database schema
    for a given module and entity.
    """

    def build(self, project, architecture, file_info) -> str:
        module = file_info.get("module", "")
        entity = file_info.get("entity", "")

        return f"""
{self.system()}

You are a Senior Database Engineer.

Design the database schema for the given entity.

Module:
{module}

Entity:
{entity}

Requirements:

- Normalized schema
- Correct data types
- Primary and foreign keys
- Indexes where appropriate
- Production Ready

Return ONLY the requested output.
"""
