from .ai_service import ask_ai


class ProjectManagerAgent:

    def __init__(self):
        self.name = "Project Manager Agent"


    def analyze_project(self, project):

        prompt = f"""
You are an AI Project Manager.

Analyze this software project:

Project Name:
{project.name}

Description:
{project.description}

Current Status:
{project.status}

Start Date:
{project.start_date}

Deadline:
{project.deadline}


Provide:

1. Project analysis
2. Possible risks
3. Recommendations
4. Project improvement suggestions

Answer clearly in sections.
"""

        ai_response = ask_ai(prompt)

        return {
            "agent": self.name,
            "project": project.name,
            "analysis": ai_response
        }