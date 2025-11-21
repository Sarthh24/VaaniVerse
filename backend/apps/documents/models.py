from django.conf import settings
from django.db import models


class Document(models.Model):
	STATUS_CHOICES = [
		("uploaded", "Uploaded"),
		("processing", "Processing"),
		("processed", "Processed"),
		("failed", "Failed"),
	]

	owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents")
	file = models.FileField(upload_to="documents/")
	name = models.CharField(max_length=255)
	size = models.BigIntegerField(default=0)
	type = models.CharField(max_length=20, blank=True)
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="uploaded")
	languages = models.JSONField(default=list, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ["-created_at"]

	def __str__(self) -> str:
		return f"{self.name} ({self.owner_id})"


class DocumentText(models.Model):
	document = models.OneToOneField(Document, on_delete=models.CASCADE, related_name="text")
	text = models.TextField(blank=True)
	translated_text = models.TextField(blank=True)
	summary = models.TextField(blank=True)
	confidence = models.FloatField(default=0.0)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def __str__(self) -> str:
		return f"Text for {self.document_id}"
