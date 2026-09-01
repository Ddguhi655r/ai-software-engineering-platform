import logging
import time

from ai_agents.services.ai_service import ask_ai

logger = logging.getLogger(__name__)


class BaseAgent:
    """
    Base class for all AI Agents.
    """

    def __init__(self):
        self.agent_name = self.__class__.__name__

    def generate(self, prompt: str):

        start_time = time.time()

        try:

            if not prompt or not prompt.strip():
                raise ValueError("Prompt is empty.")

            logger.info("=" * 60)
            logger.info("Starting %s", self.agent_name)
            logger.info("Prompt Size : %d characters", len(prompt))
            logger.info("=" * 60)

            response = ask_ai(prompt)

            execution_time = round(time.time() - start_time, 2)

            logger.info(
                "%s completed successfully in %.2f seconds",
                self.agent_name,
                execution_time,
            )

            return {
                "success": True,
                "execution_time": execution_time,
                "response": response,
            }

        except Exception as e:

            execution_time = round(time.time() - start_time, 2)

            logger.exception(
                "%s failed after %.2f seconds",
                self.agent_name,
                execution_time,
            )

            return {
                "success": False,
                "execution_time": execution_time,
                "error": str(e),
            }