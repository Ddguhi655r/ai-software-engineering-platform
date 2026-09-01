import json


def build_project_prompt(context):

    project_data = json.dumps(
        context,
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    response_template = {
        "summary": "",
        "health_score": 0,
        "progress_percentage": 0,
        "completed_tasks": 0,
        "remaining_tasks": 0,
        "estimated_completion_days": 0,
        "strengths": [],
        "weaknesses": [],
        "risks": [],
        "recommendations": [],
        "priority": "",
        "overall_status": ""
    }

    template_json = json.dumps(
        response_template,
        indent=4,
        ensure_ascii=False,
    )

    return f"""
You are a Senior Software Project Management Consultant.

Analyze ONLY the supplied project data.

==================================================
PROJECT DATA
==================================================

{project_data}

==================================================
RULES
==================================================

Use ONLY the provided project information.

Do NOT invent:

- Tasks
- Risks
- Meetings
- Milestones
- Reports
- Team members
- Deadlines
- Progress values

If information is unavailable use:

Text:
""

Numbers:
0

Arrays:
[]

Recommendations must always contain at least one practical recommendation based on the available project data.

Summary must never be empty.

Priority must contain exactly one of:

- Low
- Medium
- High
- Critical

Overall_status must contain exactly one of:

- Planning
- On Track
- At Risk
- Delayed
- Completed

==================================================
ANALYSIS
==================================================

Evaluate:

1. Executive summary

2. Project health score (0-100)

3. Overall project progress

4. Completed tasks

5. Remaining tasks

6. Estimated completion days
Return 0 if there is insufficient information.

7. Project strengths

Only include strengths supported by the supplied data.

8. Project weaknesses

Only include weaknesses supported by the supplied data.

9. Existing project risks

Only include actual risks found in the supplied project.

10. Practical recommendations

Recommendations should help improve project execution and must be based only on the supplied data.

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