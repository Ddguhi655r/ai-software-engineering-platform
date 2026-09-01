from django.db import models
from projects.models import Project


class AIAnalysis(models.Model):

    AGENT_CHOICES = [
        ("ProjectManager", "Project Manager"),
        ("Planning", "Planning"),
        ("Task", "Task"),
        ("Risk", "Risk"),
        ("Meeting", "Meeting"),
        ("Report", "Report"),
        ("Chat", "Chat"),
    ]

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="ai_analyses"
    )

    agent = models.CharField(
        max_length=50,
        choices=AGENT_CHOICES
    )

    prompt = models.TextField()

    response = models.JSONField()

    execution_time = models.FloatField(default=0)

    success = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.project.name} - {self.agent}"