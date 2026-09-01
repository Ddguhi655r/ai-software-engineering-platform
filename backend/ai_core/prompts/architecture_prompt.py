from ai_core.prompts.base_prompt import BasePrompt


class ArchitecturePrompt(BasePrompt):
    """
    Architecture Agent Prompt

    Designs the software architecture
    based on the project definition and plan.
    """

    def build(self, project, plan):

        return f"""
{self.system()}

You are a Senior Software Architect.

Design the complete software architecture.

Return ONLY valid JSON.

Schema:

{{
    "layers": [
        {{
            "name": "",
            "description": "",
            "order": 1,
            "components": []
        }}
    ],
    "components": [
        {{
            "name": "",
            "type": "backend",
            "description": "",
            "layer": "",
            "technologies": [],
            "responsibilities": [],
            "dependencies": []
        }}
    ],
    "apis": [
        {{
            "name": "",
            "path": "",
            "method": "GET",
            "description": "",
            "authentication": false
        }}
    ],
    "database": {{
        "name": "",
        "engine": "",
        "tables": []
    }},
    "entities": [
        {{
            "name": "",
            "module": "",
            "description": "",
            "fields": [
                {{
                    "name": "",
                    "type": "string",
                    "required": true,
                    "unique": false,
                    "max_length": 100,
                    "choices": [],
                    "related_entity": "",
                    "description": ""
                }}
            ],
            "business_rules": []
        }}
    ],
    "services": [
        {{
            "name": "",
            "type": "",
            "description": "",
            "dependencies": [],
            "responsibilities": []
        }}
    ],
    "relationships": [
        {{
            "source": "",
            "target": "",
            "type": "",
            "description": ""
        }}
    ]
}}

Rules:

- Return JSON only.
- No markdown.
- No explanations.
- Use scalable architecture.
- "component.type" must be one of: backend, frontend.
- "api.method" must be one of: GET, POST, PUT, PATCH, DELETE.
- Components should be reusable.
- APIs should follow REST.
- Database tables should match the project's entities.
- "entities" is the MOST IMPORTANT part of this response - it is the actual
  data design that all backend code is generated from. For EVERY module,
  design one entity with its REAL fields.
- Give each entity 4-8 meaningful, domain-specific fields. For a hospital
  patient that means fields like full_name, date_of_birth, national_id,
  phone, blood_type, allergies - NOT generic placeholders like "name" and
  "description".
- "module" on each entity MUST match the module name it belongs to.
- Field "type" must be one of: string, text, integer, decimal, boolean,
  date, datetime, email, url, choice, foreignkey.
- Use "choice" with a populated "choices" list for status/category fields.
- RELATIONSHIPS ARE REQUIRED, not optional. Real applications are built
  from connected data, and a project of isolated tables is not useful.
  Whenever the project has more than one entity, connect them:
    * Use "foreignkey" with "related_entity" set to another entity's name.
    * Think about what genuinely belongs to what - an Appointment belongs
      to a Patient AND a Doctor; an OrderItem belongs to an Order AND a
      Product; a Borrowing belongs to a Member AND a Book.
    * Aim for at least one foreignkey on most entities beyond the first.
    * "related_entity" MUST exactly match another entity's "name" in this
      same response - never invent one.
    * Mark a relationship optional with "required": false when the record
      can legitimately exist without it.
  Also fill the top-level "relationships" list to describe how the
  components communicate.
- Set "max_length" for string fields.
- Do NOT include id, created_at or updated_at - they are added automatically.
- "business_rules" should capture real constraints (e.g. "an appointment
  cannot be booked in the past").
- Relationships should describe communication between components ("source" and "target" must reference component names).

Project

{project}

Implementation Plan

{plan}
"""