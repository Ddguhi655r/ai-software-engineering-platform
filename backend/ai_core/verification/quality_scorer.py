from __future__ import annotations

from dataclasses import dataclass, field


# Relative importance of each category in the overall score. If a
# category is not applicable for this run (e.g. Docker isn't installed
# in this environment), its weight is excluded and redistributed across
# the remaining applicable categories, rather than penalizing the
# project for something outside its control.
CATEGORY_WEIGHTS = {
    "syntax": 15,
    "imports": 10,
    "dependencies": 5,
    "cross_file": 20,
    "runtime": 20,
    "tests": 10,
    "frontend": 15,
    "docker": 5,
}


@dataclass
class QualityReport:
    category_scores: dict[str, float] = field(default_factory=dict)
    category_applicable: dict[str, bool] = field(default_factory=dict)
    overall_score: float = 0.0

    def stars(self) -> int:
        return round(self.overall_score / 20)  # 0-100 -> 0-5 stars


class QualityScorer:
    """
    Single responsibility: turn the raw pass/fail + per-step results
    from every stage of the pipeline into a single, defensible 0-100
    quality score, plus a per-category breakdown.
    """

    def compute(
        self,
        category_scores: dict[str, float],
        category_applicable: dict[str, bool] | None = None,
    ) -> QualityReport:

        applicable = category_applicable or {name: True for name in CATEGORY_WEIGHTS}

        total_weight = 0.0
        weighted_sum = 0.0

        for category, weight in CATEGORY_WEIGHTS.items():
            if not applicable.get(category, True):
                continue
            score = category_scores.get(category, 0.0)
            weighted_sum += weight * score
            total_weight += weight

        overall = (weighted_sum / total_weight) if total_weight else 0.0

        return QualityReport(
            category_scores=category_scores,
            category_applicable=applicable,
            overall_score=round(overall, 1),
        )
