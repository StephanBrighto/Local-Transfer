from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import Document
from django.contrib.auth.models import Group
from django.http import FileResponse, Http404
import mimetypes 




def logout_user(request):
    logout(request)
    return redirect("login")
# Check user roles
def is_customer(user):
    return user.is_authenticated and user.groups.filter(name="Customer").exists()
def is_secretary(user):
    return user.is_authenticated and user.groups.filter(name="Secretary").exists()
def is_admin(user):
    return user.is_authenticated and user.is_staff
# LOGIN PAGE
def login_page(request):

    # Handle users who are already logged in
    if request.user.is_authenticated:

        if request.user.is_superuser or request.user.is_staff:
            return redirect("admin_dashboard")

        elif request.user.groups.filter(name="Secretary").exists():
            return redirect("secretary_dashboard")

        elif request.user.groups.filter(name="Customer").exists():
            return redirect("customer")

        else:
            logout(request)
            messages.error(
                request,
                "Your account has no assigned role. Contact the administrator."
            )
            return redirect("login")

    # Handle login form submission
    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            if (
                user.is_superuser
                or user.is_staff
                or user.groups.filter(name="Secretary").exists()
                or user.groups.filter(name="Customer").exists()
            ):

                login(request, user)

                if user.is_superuser or user.is_staff:
                    return redirect("admin_dashboard")

                elif user.groups.filter(name="Secretary").exists():
                    return redirect("secretary_dashboard")

                else:
                    return redirect("customer")

            else:
                messages.error(
                    request,
                    "Your account has no assigned role."
                )

        else:
            messages.error(request, "Invalid username or password.")

    return render(request, "login.html")
# VISITOR PAGE
def visitor_page(request):
    return render(request, "visitor.html")
# CUSTOMER PAGES
@login_required
@user_passes_test(is_customer)
def customer_page(request):
    return render(request, "customer/dashboard.html", {
        "active_page": "dashboard"
    })
@login_required
@user_passes_test(is_customer)
def customer_upload(request):

    secretary_group = Group.objects.filter(
        name="Secretary"
    ).first()

    secretaries = (
        secretary_group.user_set.all()
        if secretary_group else []
    )

    if request.method == "POST":

        title = request.POST.get("title", "").strip()
        recipient_id = request.POST.get("recipient")
        uploaded_file = request.FILES.get("file")

        if not title or not recipient_id or not uploaded_file:
            messages.error(request, "Please complete all fields.")

        elif not secretary_group:
            messages.error(request, "No secretary accounts are available.")

        else:
            recipient = get_object_or_404(
                secretary_group.user_set,
                id=recipient_id
            )

            document = Document.objects.create(
                title=title,
                file=uploaded_file,
                original_filename=uploaded_file.name,
                sender=request.user,
                recipient=recipient,
            )

            messages.success(
                request,
                f"SUCCESS! {document.original_filename} was uploaded and sent to {recipient.username}."
            )

            return redirect("customer_upload")

    sent_documents = Document.objects.filter(
        sender=request.user
    ).order_by("-created_at")

    return render(request, "customer/upload.html", {
        "active_page": "upload",
        "secretaries": secretaries,
        "sent_documents": sent_documents,
    })
@login_required
@user_passes_test(is_customer)
def customer_documents(request):
    return render(request, "customer/my_documents.html", {
        "active_page": "documents"
    })
@login_required
@user_passes_test(is_customer)
def customer_received(request):
    return render(request, "customer/received_documents.html", {
        "active_page": "received"
    })
@login_required
@user_passes_test(is_customer)
def customer_profile(request):
    return render(request, "customer/profile.html", {
        "active_page": "profile"
    })
@login_required
@user_passes_test(is_customer)
def customer_page(request):

    sent_documents = Document.objects.filter(
        sender=request.user
    ).order_by("-created_at")

    received_documents = Document.objects.filter(
        recipient=request.user
    ).order_by("-created_at")

    return render(request, "customer/dashboard.html", {
        "active_page": "dashboard",
        "sent_documents": sent_documents,
        "received_documents": received_documents,
    })
# SECRETARY PAGES
@login_required
@user_passes_test(is_secretary)
def secretary_dashboard(request):
    return render(request, "secretary/dashboard.html", {
        "active_page": "dashboard"
    })
@login_required
@user_passes_test(is_secretary)
def secretary_incoming(request):

    documents = Document.objects.filter(
        recipient=request.user
    ).order_by("-created_at")

    return render(
        request,
        "secretary/incoming_documents.html",
        {
            "active_page": "incoming",
            "documents": documents,
            "incoming_count": documents.count(),
        }
    )
@login_required
@user_passes_test(is_secretary)
def secretary_customers(request):
    return render(request, "secretary/customer_documents.html", {
        "active_page": "customers"
    })
@login_required
@user_passes_test(is_secretary)
def secretary_send(request):
    return render(request, "secretary/send_documents.html", {
        "active_page": "send"
    })
@login_required
@user_passes_test(is_secretary)
def secretary_history(request):
    return render(request, "secretary/document_history.html", {
        "active_page": "history"
    })
@login_required
@user_passes_test(is_secretary)
def secretary_profile(request):
    return render(request, "secretary/profile.html", {
        "active_page": "profile"
    })
# ADMIN PAGES
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    from django.contrib.auth.models import User, Group
    customer_group = Group.objects.filter(name="Customer").first()
    secretary_group = Group.objects.filter(name="Secretary").first()
    customers = (
        customer_group.user_set.count()
        if customer_group else 0
    )
    secretaries = (
        secretary_group.user_set.count()
        if secretary_group else 0
    )
    return render(request, "admin_portal/dashboard.html", {
        "active_page": "dashboard",
        "customer_count": customers,
        "secretary_count": secretaries,
        "document_count": 0,
    })

@login_required
@user_passes_test(is_secretary)
def document_preview(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id,
        recipient=request.user
    )

    if not document.file:
        raise Http404("File not found.")

    filename = document.original_filename.lower()

    # Supported document extensions
    allowed_extensions = [
        ".pdf",
        ".doc",
        ".docx",
        ".xls",
        ".xlsx",
        ".ppt",
        ".pptx",
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".webp",
    ]

    import os
    extension = os.path.splitext(filename)[1]

    if extension not in allowed_extensions:
        raise Http404("This document format is not supported.")

    content_type, encoding = mimetypes.guess_type(filename)

    if not content_type:
        content_type = "application/octet-stream"

    # Only PDF and images can safely display inline
    inline_types = [
        "application/pdf",
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
    ]

    response = FileResponse(
        document.file.open("rb"),
        content_type=content_type,
        as_attachment=content_type not in inline_types,
        filename=os.path.basename(document.original_filename)
    )

    response["X-Content-Type-Options"] = "nosniff"

    return response
@login_required
@user_passes_test(is_admin)
def admin_customers(request):
    from django.contrib.auth.models import Group
    group = Group.objects.filter(name="Customer").first()
    customers = group.user_set.all() if group else []
    return render(request, "admin_portal/customers.html", {
        "active_page": "customers",
        "customers": customers,
    })
@login_required
@user_passes_test(is_admin)
def admin_secretaries(request):
    from django.contrib.auth.models import Group
    group = Group.objects.filter(name="Secretary").first()
    secretaries = group.user_set.all() if group else []
    return render(request, "admin_portal/secretaries.html", {
        "active_page": "secretaries",
        "secretaries": secretaries,
    })
@login_required
@user_passes_test(is_admin)
def admin_documents(request):
    return render(request, "admin_portal/all_documents.html", {
        "active_page": "documents"
    })
@login_required
@user_passes_test(is_admin)
def admin_history(request):
    return render(request, "admin_portal/history.html", {
        "active_page": "history"
    })
@login_required
@user_passes_test(is_admin)
def admin_system(request):
    return render(request, "admin_portal/system_details.html", {
        "active_page": "system"
    })
@login_required
@user_passes_test(is_admin)
def admin_profile(request):
    return render(request, "admin_portal/profile.html", {
        "active_page": "profile"
    })




@login_required
def document_download(request, document_id):

    document = get_object_or_404(
        Document,
        id=document_id
    )

    # Only the sender, recipient or administrator can download
    if (
        request.user != document.sender
        and request.user != document.recipient
        and not request.user.is_staff
    ):
        raise Http404("Document not found.")

    if not document.file:
        raise Http404("File not found.")

    return FileResponse(
        document.file.open("rb"),
        as_attachment=True,
        filename=document.original_filename or document.filename
    )


  