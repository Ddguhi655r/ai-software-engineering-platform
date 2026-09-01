from django.contrib import admin
from .models import (
    Project,
    Task,
    Team,
    Milestone,
    Risk,
    Meeting,
    Report,
    Notification
)


admin.site.register(Project)
admin.site.register(Task)
admin.site.register(Team)
admin.site.register(Milestone)
admin.site.register(Risk)
admin.site.register(Meeting)
admin.site.register(Report)
admin.site.register(Notification)