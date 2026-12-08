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
        if len(value.strip()) <= 5:
            raise serializers.ValidationError("Ensure this field has more than 5 characters.")
        return value

    def validate_description(self, value):
        if len(value.strip()) <= 10:
            raise serializers.ValidationError("Ensure this field has more than 10 characters.")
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
