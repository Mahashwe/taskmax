from rest_framework import serializers

from .models import Task


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "priority",
            "completed",
            "created_at",
            "ai_analysis",
        ]
        read_only_fields = ["id", "created_at", "ai_analysis"]

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError("This field may not be blank.")
        return value

    def validate_description(self, value):
        if not value.strip():
            raise serializers.ValidationError("This field may not be blank.")
        return value

    def update(self, instance, validated_data):
        title_changed = "title" in validated_data and validated_data["title"] != instance.title
        description_changed = (
            "description" in validated_data
            and validated_data["description"] != instance.description
        )

        # The cached Gemini result describes the previous title or description.
        if title_changed or description_changed:
            validated_data["ai_analysis"] = None

        return super().update(instance, validated_data)
