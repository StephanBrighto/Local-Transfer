

# Register your models here.
from django.contrib import admin
from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):

    list_display = (
        "title",
        "sender",
        "recipient",
        "status",
        "created_at",
    )

    list_filter = ("status", "created_at")

    search_fields = (
        "title",
        "sender__username",
        "recipient__username",
    )