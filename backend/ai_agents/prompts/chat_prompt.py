import json


def build_chat_prompt(context, message):

    project_data = json.dumps(
        context,
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    response_template = {
        "answer": "",
        "confidence": "",
        "related_tasks": [],
        "related_risks": [],
        "recommended_actions": [],
    }

    template_json = json.dumps(
        response_template,
        indent=4,
        ensure_ascii=False,
    )

    return f"""
You are a Senior Software Project Management Assistant.

Answer the user's question using ONLY the provided project data.

Rules:

- Never invent information.
- If the answer cannot be determined from the data, clearly state that.
- Return ONLY one valid JSON object.
- Never return Markdown.

PROJECT DATA

{project_data}

USER QUESTION

{message}

Return ONLY this JSON.

{template_json}
"""