import logging
import time

from ai_agents.services.context_service import ContextService

from .project_manager import ProjectManagerAgent
from .planning_agent import PlanningAgent
from .task_agent import TaskAgent
from .risk_agent import RiskAgent
from .meeting_agent import MeetingAgent
from .report_agent import ReportAgent
from .chat_agent import ChatAgent

logger = logging.getLogger(__name__)


class AIOrchestrator:

    def __init__(self):
        self.project_manager = ProjectManagerAgent()
        self.planning = PlanningAgent()
        self.tasks = TaskAgent()
        self.risks = RiskAgent()
        self.meetings = MeetingAgent()
        self.report = ReportAgent()
        self.chat_agent = ChatAgent()

    def _run_agent(self, name, function):

        print(f"\n========== START {name} ==========\n")

        logger.info("=" * 60)
        logger.info("Running %s", name)

        start_time = time.time()

        try:

            result = function()

            execution_time = round(time.time() - start_time, 2)

            logger.info(
                "%s completed in %.2f seconds",
                name,
                execution_time,
            )

            print(f"\n========== END {name} ==========\n")

            return {
                "success": True,
                "execution_time": execution_time,
                "data": result,
            }

        except Exception as e:

            execution_time = round(time.time() - start_time, 2)

            logger.exception(
                "%s failed after %.2f seconds",
                name,
                execution_time,
            )

            print(f"\n========== ERROR {name} ==========")
            print(str(e))
            print("==================================\n")

            return {
                "success": False,
                "execution_time": execution_time,
                "error": str(e),
            }

    def analyze(self, project):

        print("\n========== STEP 1 ==========")
        print("Building Context")
        print("============================\n")

        total_start = time.time()

        context = ContextService.build(project)

        print("\n========== STEP 2 ==========")
        print("Context Built Successfully")
        print("===========================\n")

        results = {}

        print("Running Project Manager...")
        results["project_manager"] = self._run_agent(
            "Project Manager",
            lambda: self.project_manager.analyze_project(
                project,
                context,
            ),
        )

        print("Running Planning Agent...")
        results["planning"] = self._run_agent(
            "Planning",
            lambda: self.planning.create_plan(
                project,
                context,
            ),
        )

        print("Running Task Agent...")
        results["tasks"] = self._run_agent(
            "Task Management",
            lambda: self.tasks.generate_tasks(
                project,
                context,
            ),
        )

        print("Running Risk Agent...")
        results["risks"] = self._run_agent(
            "Risk Analysis",
            lambda: self.risks.analyze_risks(
                project,
                context,
            ),
        )

        print("Running Meeting Agent...")
        results["meetings"] = self._run_agent(
            "Meeting Planning",
            lambda: self.meetings.create_meeting(
                project,
                context,
            ),
        )

        print("Running Report Agent...")
        results["reports"] = self._run_agent(
            "Project Report",
            lambda: self.report.generate_report(
                project,
                context,
            ),
        )

        total_agents = len(results)

        successful = sum(
            1
            for result in results.values()
            if result["success"]
        )

        failed = total_agents - successful

        total_time = round(
            time.time() - total_start,
            2,
        )

        logger.info("=" * 60)
        logger.info("AI Analysis Finished")
        logger.info("Agents     : %d", total_agents)
        logger.info("Successful : %d", successful)
        logger.info("Failed     : %d", failed)
        logger.info("Total Time : %.2f sec", total_time)
        logger.info("=" * 60)

        print("\n========== ANALYSIS FINISHED ==========")
        print(f"Successful : {successful}")
        print(f"Failed     : {failed}")
        print(f"Total Time : {total_time}s")
        print("=======================================\n")

        return {
            "project": project.name,
            "summary": {
                "total_agents": total_agents,
                "successful_agents": successful,
                "failed_agents": failed,
                "total_execution_time": total_time,
            },
            "results": results,
        }

    def chat(self, project, message):

        context = ContextService.build(project)

        return self._run_agent(
            "Chat",
            lambda: self.chat_agent.ask(
                project,
                context,
                message,
            ),
        )