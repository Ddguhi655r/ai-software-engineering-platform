from datetime import date


def build_project_prompt(context):

    project = context["project"]
    statistics = context["statistics"]
    health = context["health"]

    tasks = context["tasks"]
    risks = context["risks"]
    meetings = context["meetings"]
    milestones = context["milestones"]
    reports = context["reports"]

    prompt = f"""
You are an expert Senior Project Manager.

Your job is to analyze ONLY the project information provided below.

Never invent information.

Never invent tasks.

Never invent meetings.

Never invent milestones.

Never invent risks.

Never invent GitHub repositories.

Never invent Jira tickets.

Never invent team members.

If information is unavailable,
say "Not Available".

====================================================

PROJECT INFORMATION

Project Name:
{project["name"]}

Description:
{project["description"]}

Status:
{project["status"]}

Today's Date:
{date.today()}

====================================================

PROJECT STATISTICS

Total Tasks:
{statistics["total_tasks"]}

Completed Tasks:
{statistics["completed_tasks"]}

Tasks In Progress:
{statistics["in_progress_tasks"]}

Todo Tasks:
{statistics["todo_tasks"]}

Progress:
{statistics["progress"]}%

Total Risks:
{statistics["total_risks"]}

Total Meetings:
{statistics["total_meetings"]}

Total Milestones:
{statistics["total_milestones"]}

Total Reports:
{statistics["total_reports"]}

====================================================

PROJECT HEALTH

Health Score:
{health["health_score"]}

Completion Rate:
{health["completion_rate"]}%

High Risks:
{health["high_risk_count"]}

Medium Risks:
{health["medium_risk_count"]}

Low Risks:
{health["low_risk_count"]}

Completed Milestones:
{health["completed_milestones"]}

====================================================

TASKS

"""

    if tasks:

        for task in tasks:

            prompt += f"""

Title:
{task["title"]}

Description:
{task["description"]}

Status:
{task["status"]}

Priority:
{task["priority"]}

Deadline:
{task["deadline"]}

Assigned To:
{task["assigned_to"]}

----------------------------------------
"""

    else:

        prompt += """

No tasks available.

"""

    prompt += """

====================================================

RISKS

"""

    if risks:

        for risk in risks:

            prompt += f"""

Title:
{risk["title"]}

Description:
{risk["description"]}

Risk Level:
{risk["risk_level"]}

Solution:
{risk["solution"]}

----------------------------------------
"""

    else:

        prompt += """

No risks available.

"""

    prompt += """

====================================================

MEETINGS

"""

    if meetings:

        for meeting in meetings:

            prompt += f"""

Title:
{meeting["title"]}

Meeting Date:
{meeting["meeting_date"]}

Notes:
{meeting["notes"]}

----------------------------------------
"""

    else:

        prompt += """

No meetings available.

"""

    prompt += """

====================================================

MILESTONES

"""

    if milestones:

        for milestone in milestones:

            prompt += f"""

Title:
{milestone["title"]}

Description:
{milestone["description"]}

Completed:
{milestone["completed"]}

Deadline:
{milestone["deadline"]}

----------------------------------------
"""
    else:
        prompt += """

No milestones available.

"""

    prompt += """

====================================================

REPORTS

"""

    if reports:

        for report in reports:

            prompt += f"""

Title:
{report["title"]}

Content:
{report["content"]}

Created At:
{report["created_at"]}

----------------------------------------
"""

    else:

        prompt += """

No reports available.

"""

    prompt += f"""

====================================================

Analyze ONLY the project information above.

Return ONLY valid JSON.

Do NOT write explanations.

Do NOT use Markdown.

Do NOT use ```json.

Do NOT add comments.

The JSON MUST exactly match this schema:

{{
    "summary": "",
    "health_score": {health["health_score"]},
    "progress_percentage": {statistics["progress"]},
    "completed_tasks": {statistics["completed_tasks"]},
    "remaining_tasks": {statistics["todo_tasks"]},
    "estimated_completion_days": 0,
    "strengths": [],
    "weaknesses": [],
    "risks": [],
    "recommendations": [],
    "priority": "",
    "overall_status": ""
}}

Rules:

1. summary must contain a professional executive summary.

2. health_score MUST remain between 0 and 100.

3. progress_percentage MUST equal {statistics["progress"]}.

4. completed_tasks MUST equal {statistics["completed_tasks"]}.

5. remaining_tasks MUST equal {statistics["todo_tasks"]}.

6. estimated_completion_days should only be estimated if enough data exists; otherwise use 0.

7. strengths should contain only strengths supported by the provided data.

8. weaknesses should contain only weaknesses supported by the provided data.

9. risks should summarize ONLY existing project risks.

10. recommendations should contain practical recommendations based ONLY on the provided information.

11. priority must be one of:
Low
Medium
High
Critical

12. overall_status must be one of:
Planning
On Track
At Risk
Delayed
Completed

13. Never invent tasks.

14. Never invent meetings.

15. Never invent milestones.

16. Never invent reports.

17. Never invent risks.

18. If information is missing, use:
- empty string ""
- empty array []
- or 0

Return ONLY the JSON object.
"""

    return prompt