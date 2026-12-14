from django.urls import path
from . import views
from . import ai_views

urlpatterns = [
    path('', views.upload_file, name='operations_home'),

    path('upload/', views.upload_file, name='upload_file'),

    path(
        'download/<int:file_id>/',
        views.download_report,
        name='download_report'
    ),

    path(
        'analyze/<int:file_id>/',
        views.analyze_file,
        name='analyze_file'
    ),

    path(
        'ai-assistant/',
        ai_views.ai_assistant,
        name='ai_assistant'
    ),
]