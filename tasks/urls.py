from django.urls import path

from . import views

urlpatterns = [
    path("api/tasks/", views.task_list, name="task-list"),
    path("api/tasks/<int:task_id>/", views.task_detail, name="task-detail"),
    path("api/tasks/<int:task_id>/analysis/", views.task_analysis, name="task-analysis"),
    path("api/tasks/<int:task_id>/analyze/", views.analyze_task_view, name="analyze-task"),
    path("", views.home, name="home"),
    path("task/new/", views.task_form, name="task-create"),
    path("task/<int:task_id>/edit/", views.task_form, name="task-edit"),
    path("task/<int:task_id>/analyze/", views.analysis, name="analysis"),
]
