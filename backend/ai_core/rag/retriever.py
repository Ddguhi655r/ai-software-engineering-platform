from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from ai_core.db import KnowledgeDocument
from .knowledge_base import DOCUMENTS

TOKEN_PATTERN = re.compile(r"[a-z0-9_]+")

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "how", "what",
    "why", "when", "where", "which", "do", "does", "did", "i", "you", "it",
    "to", "of", "in", "on", "for", "and", "or", "my", "me", "can", "this",
    "that", "with", "from", "at", "as", "if", "so", "not",
}


@dataclass
class RetrievedDocument:
    title: str
    section: str
    content: str
    score: float


class KnowledgeRetriever:
    """
    TF-IDF retrieval over the platform's own documentation.

    Deliberately not an embedding/vector database: the corpus is a
    handful of first-party documents, so lexical scoring is accurate,
    instant, needs no extra service or API budget, and cannot silently
    drift. Keywords declared on each document are weighted higher than
    body text, which is what makes short questions ("api key?") match
    reliably.
    """

    KEYWORD_WEIGHT = 3.0

    @staticmethod
    def seed(force: bool = False) -> int:
        """
        Loads knowledge_base.DOCUMENTS into the database. Idempotent:
        does nothing if already seeded, unless force=True.
        """

        if force:
            KnowledgeDocument.objects.all().delete()
        elif KnowledgeDocument.objects.exists():
            return KnowledgeDocument.objects.count()

        KnowledgeDocument.objects.bulk_create([
            KnowledgeDocument(
                title=doc["title"],
                section=doc.get("section", ""),
                content=doc["content"],
                keywords=doc.get("keywords", []),
            )
            for doc in DOCUMENTS
        ])

        return KnowledgeDocument.objects.count()

    def retrieve(self, query: str, top_k: int = 3, min_score: float = 0.05) -> list[RetrievedDocument]:

        self.seed()

        documents = list(KnowledgeDocument.objects.all())
        if not documents:
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        doc_tokens = [self._document_tokens(d) for d in documents]

        # Inverse document frequency over the corpus.
        total_docs = len(documents)
        doc_frequency = Counter()
        for tokens in doc_tokens:
            for token in set(tokens):
                doc_frequency[token] += 1

        results: list[RetrievedDocument] = []

        for document, tokens in zip(documents, doc_tokens):
            counts = Counter(tokens)
            length = sum(counts.values()) or 1

            score = 0.0
            for token in query_tokens:
                if token not in counts:
                    continue
                tf = counts[token] / length
                idf = math.log((1 + total_docs) / (1 + doc_frequency[token])) + 1.0
                score += tf * idf

            if score > min_score:
                results.append(RetrievedDocument(
                    title=document.title,
                    section=document.section,
                    content=document.content,
                    score=round(score, 4),
                ))

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]

    def _document_tokens(self, document: KnowledgeDocument) -> list[str]:
        tokens = self._tokenize(f"{document.title} {document.content}")
        # Declared keywords are repeated so they dominate scoring.
        for keyword in document.keywords or []:
            tokens.extend(self._tokenize(keyword) * int(self.KEYWORD_WEIGHT))
        return tokens

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        return [
            token for token in TOKEN_PATTERN.findall(text.lower())
            if token not in STOPWORDS and len(token) > 1
        ]
