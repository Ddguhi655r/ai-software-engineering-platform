from django.contrib.auth.models import User
from rest_framework import viewsets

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

from .serializers import (
    ProjectSerializer,
    TaskSerializer,
    TeamSerializer,
    MilestoneSerializer,
    RiskSerializer,
    MeetingSerializer,
    ReportSerializer,
    NotificationSerializer
)


class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.all()
    serializer_class = ProjectSerializer

    def perform_create(self, serializer):
        user = User.objects.first()

        if user is None:
            raise ValueError(
                "No users found. Please create a user first."
            )

        serializer.save(created_by=user)


from rest_framework import status
from rest_framework.response import Response

class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        if not serializer.is_valid():
            print("========== TASK ERRORS ==========")
            print(serializer.errors)
            print("========== REQUEST DATA ==========")
            print(request.data)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save()

        return Response(serializer.data, status=status.HTTP_201_CREATED)

class TeamViewSet(viewsets.ModelViewSet):
    queryset = Team.objects.all()
    serializer_class = TeamSerializer


class MilestoneViewSet(viewsets.ModelViewSet):
    queryset = Milestone.objects.all()
    serializer_class = MilestoneSerializer


class RiskViewSet(viewsets.ModelViewSet):
    queryset = Risk.objects.all()
    serializer_class = RiskSerializer


class MeetingViewSet(viewsets.ModelViewSet):
    queryset = Meeting.objects.all()
    serializer_class = MeetingSerializer


class ReportViewSet(viewsets.ModelViewSet):
    queryset = Report.objects.all()
    serializer_class = ReportSerializer


class NotificationViewSet(viewsets.ModelViewSet):
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer