from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    # النظام الحالي
    path('api/', include('projects.urls')),
    path('ai/', include('ai_agents.urls')),

    # النظام الجديد
    path('api/ai/', include('ai_core.urls')),

    # النظام التفاعلي (Interactive workflow: review/edit/regenerate/accept per agent)
    path('api/ai/interactive/projects/', include('ai_projects.urls')),
]