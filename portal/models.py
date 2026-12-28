

# Create your models here.
from django.db import models
from django.contrib.auth.models import User
import os
import uuid


def document_upload_path(instance, filename):
    extension = os.path.splitext(filename)[1].lower()
    unique_filename = f"{uuid.uuid4().hex}{extension}"

    return os.path.join("documents", unique_filename)


class Document(models.Model):

    STATUS_CHOICES = [
        ("sent", "Sent"),
        ("received", "Received"),
        ("read", "Read"),
    ]

    title = models.CharField(max_length=255)

    file = models.FileField(upload_to=document_upload_path)

    original_filename = models.CharField(
        max_length=255,
        blank=True
    )

    # Registered user who sent the document, if applicable
    sender = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documents_sent"
    )

    # Secretary or customer receiving the document
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="documents_received"
    )

    # Visitor information
    visitor_name = models.CharField(
        max_length=150,
        blank=True
    )

    visitor_contact = models.CharField(
        max_length=100,
        blank=True
    )

    is_visitor_upload = models.BooleanField(default=False)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="sent"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def _str_(self):
        sender_name = (
            self.sender.username
            if self.sender
            else self.visitor_name or "Visitor"
        )

        return f"{self.title} - {sender_name} to {self.recipient.username}"

    @property
    def filename(self):
        return os.path.basename(self.file.name)

    @property
    def file_size(self):
        if self.file:
            return self.file.size
        return 0