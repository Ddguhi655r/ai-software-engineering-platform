from __future__ import annotations

from dataclasses import dataclass, field

from ai_core.engine.ai_engine import AIEngine
from .retriever import KnowledgeRetriever


@dataclass
class AssistantAnswer:
    answer: str
    sources: list[str] = field(default_factory=list)
    grounded: bool = True


class RAGAssistant:
    """
    Answers user questions about how to use this platform, grounded in
    the retrieved platform documentation.

    Two deliberate behaviours:
      1. If retrieval finds nothing relevant, the assistant says so
         instead of letting the model improvise an answer about a
         system it knows nothing about.
      2. The prompt instructs the model to answer ONLY from the supplied
         context, so it cannot invent features this platform lacks
         (e.g. claiming FastAPI support).
    """

    SYSTEM_RULES = (
        "You are the built-in assistant for an AI project-generation platform. "
        "Answer the user's question using ONLY the documentation context "
        "provided. If the context does not contain the answer, say plainly "
        "that the documentation does not cover it - never guess, and never "
        "invent features. Be concise and practical. Reply in the same "
        "language the user asked in."
    )

    NO_CONTEXT_MESSAGE_AR = (
        "لم أجد شيئًا في وثائق المنصة عن هذا. يمكنني المساعدة في: كيفية عمل "
        "خط التوليد، مراجعة الخطة وتعديلها، سبب فشل التحقق، درجة الجودة، "
        "ضبط مزوّد الذكاء الاصطناعي، تشغيل المنصة، محتويات المشروع المولَّد، "
        "والأطر المدعومة."
    )

    NO_CONTEXT_MESSAGE = (
        "I couldn't find anything in the platform documentation about that. "
        "I can help with: how the generation pipeline works, reviewing and "
        "editing a plan, why verification fails, the quality score, "
        "configuring an AI provider, running the platform, what a generated "
        "project contains, and which frameworks are supported."
    )

    def __init__(self, engine: AIEngine | None = None):
        self.engine = engine or AIEngine()
        self.retriever = KnowledgeRetriever()

    def ask(self, question: str, language: str = "en") -> AssistantAnswer:

        question = (question or "").strip()

        if not question:
            return AssistantAnswer(
                answer="Please ask a question about the platform.",
                grounded=False,
            )

        documents = self.retriever.retrieve(question)

        if not documents:
            return AssistantAnswer(
                answer=self.NO_CONTEXT_MESSAGE_AR if language == "ar"
                else self.NO_CONTEXT_MESSAGE,
                grounded=False,
            )

        context = "\n\n".join(
            f"--- {doc.title} ---\n{doc.content}" for doc in documents
        )

        language_rule = (
            "\nAnswer in Arabic." if language == "ar"
            else "\nAnswer in English."
        )

        result = self.engine.chat(
            self.SYSTEM_RULES + language_rule,
            f"Documentation context:\n\n{context}\n\nUser question: {question}",
        )

        if not result["success"]:
            # Fall back to returning the retrieved documentation directly -
            # still genuinely useful, and honest that the model was
            # unavailable rather than failing silently.
            return AssistantAnswer(
                answer=(
                    "The AI provider is unavailable right now, but here is the "
                    "relevant documentation:\n\n" + context
                ),
                sources=[doc.title for doc in documents],
                grounded=True,
            )

        return AssistantAnswer(
            answer=result["data"].strip(),
            sources=[doc.title for doc in documents],
            grounded=True,
        )
