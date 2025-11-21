from rest_framework import serializers
from .models import Document, DocumentText


class DocumentSerializer(serializers.ModelSerializer):
	owner = serializers.PrimaryKeyRelatedField(read_only=True)
	text_content = serializers.CharField(source='text.text', read_only=True)
	translated_text = serializers.CharField(source='text.translated_text', read_only=True)
	summary = serializers.CharField(source='text.summary', read_only=True)
	text_confidence = serializers.FloatField(source='text.confidence', read_only=True)

	class Meta:
		model = Document
		fields = [
			"id",
			"owner",
			"name",
			"size",
			"type",
			"status",
			"languages",
			"file",
			"text_content",
			"translated_text",
			"summary",
			"text_confidence",
			"created_at",
			"updated_at",
		]
		read_only_fields = ("id", "owner", "status", "languages", "created_at", "updated_at", "text_content", "text_confidence", "translated_text", "summary")


class DocumentUploadSerializer(serializers.ModelSerializer):
	class Meta:
		model = Document
		fields = ["file"]

	def validate_file(self, f):
		allowed = {"pdf", "png", "jpg", "jpeg"}
		ext = f.name.rsplit(".", 1)[-1].lower()
		if ext not in allowed:
			raise serializers.ValidationError("Unsupported file type. Allowed: pdf, png, jpg, jpeg")
		if f.size > 5 * 1024 * 1024:
			raise serializers.ValidationError("File too large (max 5MB today)")
		return f
