import json


def build_meeting_prompt(context):

    project_data = json.dumps(
        context,
        indent=4,
        ensure_ascii=False,
        default=str,
    )

    response_template = {
        "meeting": {
            "title": "",
            "objective": "",
            "agenda": [],
            "discussion_points": [],
            "risks_to_review": [],
            "decisions_required": [],
            "participants": [],
            "next_actions": [],
        }
    }

    template_json = json.dumps(
        response_template,
        indent=4,
        ensure_ascii=False,
    )

    return f"""
You are a Senior Software Project Meeting Facilitator.

Your responsibility is to prepare the next project meeting using ONLY the supplied project data.

==================================================
PROJECT DATA
==================================================

{project_data}

==================================================
RULES
==================================================

Use ONLY the supplied project information.

Do NOT invent:

- Participants
- Tasks
- Risks
- Meetings
- Milestones
- Deadlines
- Team members
- Decisions

If information is unavailable use:

Text:
""

Numbers:
0

Arrays:
[]

==================================================
ANALYSIS
==================================================

Prepare the next project meeting.

Generate:

1. Meeting title

Create a concise title that reflects the current project status.

2. Meeting objective

Explain the purpose of the meeting based only on the supplied project.

3. Agenda

Include the most important topics that should be discussed.

4. Discussion points

List the key project issues requiring discussion.

5. Risks to review

Include only risks that already exist in the supplied project.

6. Decisions required

Include only decisions that logically arise from the supplied project data.

If none exist, return an empty array.

7. Participants

Include only participants explicitly mentioned in the project.

If no participant information exists, return an empty array.

8. Next actions

List practical follow-up actions based only on the supplied project.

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