import json


def build_task_prompt(context):

    project_data = json.dumps(
        context,
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    response_template = {
        "summary": "",
        "progress": {
            "total_tasks": 0,
            "completed_tasks": 0,
            "in_progress_tasks": 0,
            "todo_tasks": 0,
            "completion_rate": 0
        },
        "high_priority_tasks": [],
        "delayed_tasks": [],
        "next_tasks": [],
        "recommendations": []
    }

    template_json = json.dumps(
        response_template,
        indent=4,
        ensure_ascii=False,
    )

    return f"""
You are a Senior Project Task Management Consultant.

Your job is to analyze ONLY the project information provided below.

==========================
PROJECT DATA
==========================

{project_data}

==========================
INSTRUCTIONS
==========================

Use ONLY the provided project data.

Do NOT invent:
- tasks
- people
- dates
- priorities
- progress

If some information does not exist, use:

Text:
""

Numbers:
0

Arrays:
[]

==========================
ANALYSIS
==========================

Provide:

1. A concise summary of the current task status.

2. Progress statistics:
   - total_tasks
   - completed_tasks
   - in_progress_tasks
   - todo_tasks
   - completion_rate

3. High priority tasks.
Only include tasks whose priority is High or Critical.

4. Delayed tasks.
Only include tasks that are overdue or clearly delayed according to the provided data.

5. Next recommended tasks.
Recommend the logical next tasks based ONLY on the current project state.

6. Practical recommendations to improve task execution.

==========================
OUTPUT
==========================

Return ONLY one valid JSON object.

The JSON MUST exactly match this structure:

{template_json}

Do not write explanations.

Do not use Markdown.

Do not wrap the JSON in code fences.

Return ONLY JSON.
"""