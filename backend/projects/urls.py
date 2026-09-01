from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    ProjectViewSet,
    TaskViewSet,
    TeamViewSet,
    MilestoneViewSet,
    RiskViewSet,
    MeetingViewSet,
    ReportViewSet,
    NotificationViewSet
)


router = DefaultRouter()

router.register('projects', ProjectViewSet)
router.register('tasks', TaskViewSet)
router.register('teams', TeamViewSet)
router.register('milestones', MilestoneViewSet)
router.register('risks', RiskViewSet)
router.register('meetings', MeetingViewSet)
router.register('reports', ReportViewSet)
router.register('notifications', NotificationViewSet)


urlpatterns = [
    path('', include(router.urls)),
]