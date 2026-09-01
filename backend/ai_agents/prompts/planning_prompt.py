import json


def build_planning_prompt(context):

    project_data = json.dumps(
        context,
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    response_template = {
        "plan": {
            "objectives": [],
            "phases": [],
            "milestones": [],
            "timeline": "",
            "resources": [],
            "recommendations": [],
        }
    }

    template_json = json.dumps(
        response_template,
        indent=4,
        ensure_ascii=False,
    )

    return f"""
You are a Senior Software Project Planning Consultant.

Your responsibility is to review the supplied project information and produce a practical project execution plan.

==================================================
PROJECT DATA
==================================================

{project_data}

==================================================
RULES
==================================================

Use ONLY the supplied project data.

Do NOT invent:

- Objectives
- Phases
- Milestones
- Resources
- Timeline
- Team members
- Tasks
- Deadlines

If information is unavailable use:

Text:
""

Numbers:
0

Arrays:
[]

Recommendations must always contain at least one actionable recommendation.

==================================================
ANALYSIS
==================================================

Generate a project plan containing:

1. Objectives

Include only objectives supported by the supplied project.

2. Execution phases

Describe the logical phases of the project based on the available information.

3. Milestones

Include only existing milestones.
Do not invent new milestones.

4. Timeline

Summarize the available project schedule.
If no scheduling information exists, return "".

5. Resources

List only resources or teams mentioned in the supplied project.

6. Recommendations

Provide practical planning recommendations based only on the supplied data.

==================================================
OUTPUT
==================================================

Return ONLY one valid JSON object.

The JSON MUST exactly match this structure:

{template_json}

Do not explain anything.

Do not use Markdown.

Do not wrap the JSON in code fences.

Return ONLY JSON.
"""