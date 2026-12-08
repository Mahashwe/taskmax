import os
from unittest.mock import patch

from django.test import override_settings
from rest_framework.test import APITestCase
from rest_framework import status

from .gemini_service import AnalysisError, analyze_task
from .models import Task


class TaskAPITests(APITestCase):
    def create_task(self, **overrides):
        data = {
            "title": "Develop Login Page",
            "description": "Create login and password reset flows.",
        }
        data.update(overrides)
        return self.client.post("/api/tasks/", data, format="json")

    def test_create_task_with_priority(self):
        response = self.create_task(priority="High")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["priority"], "High")

    def test_create_task_without_priority(self):
        response = self.create_task()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["priority"], "")

    def test_title_must_be_longer_than_five_characters(self):
        response = self.create_task(title="12345")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)

    def test_description_must_be_longer_than_ten_characters(self):
        response = self.create_task(description="1234567890")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("description", response.data)

    def test_missing_title_validation_error(self):
        response = self.client.post(
            "/api/tasks/",
            {"description": "Description"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)

    def test_bad_priority_validation_error(self):
        response = self.create_task(priority="Urgent")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("priority", response.data)

    def test_list_retrieve_update_delete(self):
        created = self.create_task(priority="Low")
        task_id = created.data["id"]

        listed = self.client.get("/api/tasks/")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(len(listed.data["results"]), 1)

        retrieved = self.client.get(f"/api/tasks/{task_id}/")
        self.assertEqual(retrieved.status_code, status.HTTP_200_OK)

        updated = self.client.patch(
            f"/api/tasks/{task_id}/",
            {"priority": "Medium"},
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["priority"], "Medium")

        deleted = self.client.delete(f"/api/tasks/{task_id}/")
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)

    def test_task_list_paginates_five_tasks_per_page(self):
        for index in range(6):
            self.create_task(title=f"Task number {index}")

        first_page = self.client.get("/api/tasks/")
        self.assertEqual(first_page.status_code, status.HTTP_200_OK)
        self.assertEqual(first_page.data["count"], 6)
        self.assertEqual(len(first_page.data["results"]), 5)
        self.assertIsNotNone(first_page.data["next"])
        self.assertIsNone(first_page.data["previous"])

        second_page = self.client.get("/api/tasks/?page=2")
        self.assertEqual(len(second_page.data["results"]), 1)
        self.assertIsNone(second_page.data["next"])
        self.assertIsNotNone(second_page.data["previous"])

    def test_mark_complete_via_patch(self):
        task_id = self.create_task().data["id"]
        response = self.client.patch(
            f"/api/tasks/{task_id}/",
            {"completed": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["completed"])

    @patch("tasks.views.analyze_task")
    def test_analyze_success_saves_shape(self, mock_analyze):
        mock_analyze.return_value = {
            "suggested_priority": "High",
            "estimated_hours": 8,
            "steps": ["Create the form", "Build authentication", "Test the flow"],
            "reason": "Authentication is important.",
        }
        task_id = self.create_task().data["id"]

        response = self.client.post(f"/api/tasks/{task_id}/analyze/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(response.data) - {"generated_at"}, {
            "suggested_priority",
            "estimated_hours",
            "steps",
            "reason",
        })
        task = Task.objects.get(id=task_id)
        self.assertEqual(task.ai_analysis["suggested_priority"], "High")
        self.assertIn("generated_at", task.ai_analysis)

    @patch("tasks.views.analyze_task")
    def test_analyze_failure_does_not_change_analysis(self, mock_analyze):
        task = Task.objects.create(
            title="Existing task",
            description="Existing description",
            ai_analysis={"old": "analysis"},
        )
        mock_analyze.side_effect = AnalysisError("failed")

        response = self.client.post(f"/api/tasks/{task.id}/analyze/")

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        task.refresh_from_db()
        self.assertEqual(task.ai_analysis, {"old": "analysis"})

    def test_get_saved_analysis_or_null(self):
        task = Task.objects.create(title="First", description="Description")
        response = self.client.get(f"/api/tasks/{task.id}/analysis/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["analysis"])

        task.ai_analysis = {
            "suggested_priority": "Low",
            "estimated_hours": 2,
            "steps": ["One", "Two", "Three"],
            "reason": "Small change.",
            "generated_at": "2026-12-06T10:00:00Z",
        }
        task.save()
        response = self.client.get(f"/api/tasks/{task.id}/analysis/")
        self.assertEqual(response.data["analysis"]["suggested_priority"], "Low")

    def test_editing_title_or_description_clears_analysis(self):
        task = Task.objects.create(
            title="Old title",
            description="Old description",
            ai_analysis={"suggested_priority": "High"},
        )
        response = self.client.patch(
            f"/api/tasks/{task.id}/",
            {"title": "New title"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertIsNone(task.ai_analysis)

        task.ai_analysis = {"suggested_priority": "High"}
        task.save()
        response = self.client.patch(
            f"/api/tasks/{task.id}/",
            {"description": "New description"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertIsNone(task.ai_analysis)

    def test_priority_or_completed_edit_keeps_analysis(self):
        task = Task.objects.create(
            title="Task",
            description="Description",
            ai_analysis={"suggested_priority": "Medium"},
        )
        response = self.client.patch(
            f"/api/tasks/{task.id}/",
            {"priority": "Low", "completed": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        task.refresh_from_db()
        self.assertEqual(task.ai_analysis["suggested_priority"], "Medium")


class GeminiServiceTests(APITestCase):
    def test_service_uses_current_default_model(self):
        response = type("Response", (), {"text": '{"suggested_priority":"High","estimated_hours":5,"steps":["One","Two","Three"],"reason":"Reason"}'})
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            with patch("tasks.gemini_service.genai.Client") as client:
                client.return_value.models.generate_content.return_value = response
                analyze_task("Title", "Description")
                self.assertEqual(
                    client.return_value.models.generate_content.call_args.kwargs["model"],
                    "gemini-3.5-flash-lite",
                )

    def test_service_schema_omits_unsupported_additional_properties(self):
        response = type("Response", (), {"text": '{"suggested_priority":"High","estimated_hours":5,"steps":["One","Two","Three"],"reason":"Reason"}'})
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            with patch("tasks.gemini_service.genai.Client") as client:
                client.return_value.models.generate_content.return_value = response
                analyze_task("Title", "Description")
                schema = client.return_value.models.generate_content.call_args.kwargs[
                    "config"
                ].response_schema
                self.assertNotIn("additionalProperties", schema)
                http_options = client.return_value.models.generate_content.call_args.kwargs[
                    "config"
                ].http_options
                self.assertEqual(http_options.timeout, 60_000)
                self.assertEqual(http_options.retry_options.attempts, 2)

    @override_settings()
    def test_service_rejects_wrong_step_count(self):
        response = type("Response", (), {"text": '{"suggested_priority":"High","estimated_hours":5,"steps":["One","Two"],"reason":"Reason"}'})
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"}):
            with patch("tasks.gemini_service.genai.Client") as client:
                client.return_value.models.generate_content.return_value = response
                with self.assertRaises(AnalysisError):
                    analyze_task("Title", "Description")

    def test_service_rejects_invalid_priority(self):
        response = type("Response", (), {"text": '{"suggested_priority":"Urgent","estimated_hours":5,"steps":["One","Two","Three"],"reason":"Reason"}'})
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "test-model"}):
            with patch("tasks.gemini_service.genai.Client") as client:
                client.return_value.models.generate_content.return_value = response
                with self.assertRaises(AnalysisError):
                    analyze_task("Title", "Description")
