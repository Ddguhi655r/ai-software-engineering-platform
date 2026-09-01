from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Report:

    title: str

    content: str

    report_type: str = ""

    generated_at: str = ""

    metadata: dict = field(default_factory=dict)

    def to_dict(self):
        return {
            "title": self.title,
            "content": self.content,
            "report_type": self.report_type,
            "generated_at": self.generated_at,
            "metadata": self.metadata,
        }