import json


def build_report_prompt(context):

    project_data = json.dumps(
        context,
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    response_template = {
        "report": {
            "summary": "",
            "overall_status": "",
            "health_score": 0,
            "progress_percentage": 0,
            "completed_work": [],
            "pending_work": [],
            "key_risks": [],
            "milestone_status": [],
            "recommendations": [],
            "next_actions": [],
        }
    }

    template_json = json.dumps(
        response_template,
        indent=4,
        ensure_ascii=False,
    )

    return f"""
You are a Senior Software Project Reporting Consultant.

Your responsibility is to prepare a professional project status report using ONLY the supplied project information.

==================================================
PROJECT DATA
==================================================

{project_data}

==================================================
RULES
==================================================

Use ONLY the supplied project information.

Do NOT invent:

- Tasks
- Risks
- Milestones
- Meetings
- Team members
- Deadlines
- Reports

If information is unavailable use:

Text:
""

Numbers:
0

Arrays:
[]

Summary must never be empty.

Overall_status must contain exactly one of:

- Planning
- On Track
- At Risk
- Delayed
- Completed

Recommendations must always contain at least one practical recommendation.

==================================================
ANALYSIS
==================================================

Generate a professional project report.

Include:

1. Executive summary

Provide a concise overview of the current project state.

2. Overall status

Determine the overall project status using only the supplied data.

3. Health score

Return a value between 0 and 100.

4. Progress percentage

Use the available project progress information.

5. Completed work

List only completed tasks or completed milestones that exist in the supplied project.

6. Pending work

List only unfinished work found in the supplied project.

7. Key risks

Include only existing project risks.

8. Milestone status

Summarize the status of existing milestones.

9. Recommendations

Provide practical recommendations based only on the supplied data.

10. Next actions

Suggest the immediate next actions that logically follow from the supplied project information.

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