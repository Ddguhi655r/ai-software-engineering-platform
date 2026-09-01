import logging
import time
import traceback

import ollama

from ai_agents.services.json_parser import extract_json

logger = logging.getLogger(__name__)

MODEL_NAME = "llama3.1:8b"

SYSTEM_PROMPT = """
You are a Senior AI Software Project Management Consultant.

Your job is to analyze software project data accurately.

Rules:

- Use ONLY the supplied project data.
- Never invent information.
- Never fabricate tasks, risks, meetings, milestones or reports.
- Return ONLY one valid JSON object.
- Never return Markdown.
- Never explain your answer.
"""

client = ollama.Client(
    host="http://127.0.0.1:11434"
)


def ask_ai(prompt: str):

    start_time = time.time()

    logger.info("=" * 60)
    logger.info("Sending request to Ollama")
    logger.info("Model: %s", MODEL_NAME)

    print("\n================ PROMPT ================\n")
    print(prompt)
    print("\n========================================\n")

    try:

        response = client.chat(
            model=MODEL_NAME,
            options={
                "temperature": 0,
                "top_p": 0.9,
                "top_k": 40,
                "repeat_penalty": 1.1,
                "num_ctx": 8192,
                "num_predict": 1024,
            },
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
        )

        elapsed = round(
            time.time() - start_time,
            2,
        )

        logger.info(
            "Ollama finished in %.2f seconds",
            elapsed,
        )

        content = (
            response
            .get("message", {})
            .get("content", "")
            .strip()
        )

        print("\n================ AI RAW RESPONSE ================\n")
        print(content)
        print("\n=================================================\n")

        logger.debug("Raw AI Response:\n%s", content)

        if not content:

            logger.error("Empty response received.")

            return {
                "success": False,
                "error": "Empty response from Ollama",
                "execution_time": elapsed,
            }

        result = extract_json(content)

        if not isinstance(result, dict):

            logger.error("Invalid JSON returned.")

            print("\n================ JSON PARSER FAILED ================\n")
            print(content)
            print("\n====================================================\n")

            return {
                "success": False,
                "error": "AI returned invalid JSON.",
                "raw_response": content,
                "execution_time": elapsed,
            }

        result["success"] = True
        result["execution_time"] = elapsed

        logger.info("JSON parsed successfully.")

        return result

    except Exception as e:

        traceback.print_exc()

        elapsed = round(
            time.time() - start_time,
            2,
        )

        logger.exception("AI Service Error")

        print("\n================ EXCEPTION ================\n")
        print(str(e))
        print("\n===========================================\n")

        return {
            "success": False,
            "error": str(e),
            "execution_time": elapsed,
        }