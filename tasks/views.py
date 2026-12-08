import logging
from datetime import datetime, timezone

from django.shortcuts import get_object_or_404, render
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

from .gemini_service import AnalysisError, analyze_task
from .models import Task
from .serializers import TaskSerializer


logger = logging.getLogger(__name__)


@api_view(["GET", "POST"])
def task_list(request):
    if request.method == "GET":
        paginator = PageNumberPagination()
        paginator.page_size = 5
        tasks = paginator.paginate_queryset(Task.objects.all(), request)
        serializer = TaskSerializer(tasks, many=True)
        return paginator.get_paginated_response(serializer.data)

    serializer = TaskSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
def task_detail(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == "DELETE":
        task.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    if request.method == "GET":
        return Response(TaskSerializer(task).data)

    partial = request.method == "PATCH"
    serializer = TaskSerializer(task, data=request.data, partial=partial)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
def task_analysis(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    return Response({"analysis": task.ai_analysis})


@api_view(["POST"])
def analyze_task_view(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    try:
        analysis = analyze_task(task.title, task.description)
        analysis["generated_at"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        task.ai_analysis = analysis
        task.save(update_fields=["ai_analysis"])
        return Response(analysis)
    except AnalysisError as exc:
        logger.error("Gemini task analysis failed: %s", exc)
        return Response(
            {"detail": "AI analysis failed. Please try again."},
            status=status.HTTP_502_BAD_GATEWAY,
        )


def home(request):
    return render(request, "tasks/home.html")


def task_form(request, task_id=None):
    return render(request, "tasks/task_form.html", {"task_id": task_id})


def analysis(request, task_id):
    return render(request, "tasks/analysis.html", {"task_id": task_id})

