from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from .models import Document
from django.contrib.auth.models import Group, User
from django.http import FileResponse, Http404
from django.db.models import Q
import mimetypes 
import os 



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

    secretary_group = Group.objects.filter(
        name="Secretary"
    ).first()

    secretaries = (
        secretary_group.user_set.all()
        if secretary_group else []
    )

    if request.method == "POST":

        visitor_name = request.POST.get(
            "visitor_name", ""
        ).strip()

        visitor_contact = request.POST.get(
            "visitor_contact", ""
        ).strip()

        recipient_id = request.POST.get("recipient")

        uploaded_files = request.FILES.getlist("files")

        if not visitor_name or not recipient_id or not uploaded_files:
            messages.error(
                request,
                "Please provide your name, select a secretary and choose files."
            )
        elif not secretary_group:
            messages.error(
                request,
                "No secretary accounts are available."
            )

        else:

            recipient = get_object_or_404(
                secretary_group.user_set,
                id=recipient_id
            )

            allowed_extensions = [
                ".pdf", ".doc", ".docx",
                ".xls", ".xlsx", ".ppt", ".pptx",
                ".jpg", ".jpeg", ".png", ".gif", ".webp"
            ]

            invalid_files = []

            for uploaded_file in uploaded_files:
                extension = os.path.splitext(
                    uploaded_file.name
                )[1].lower()

                if extension not in allowed_extensions:
                    invalid_files.append(uploaded_file.name)

            if invalid_files:
                messages.error(
                    request,
                    "Unsupported file format: " + ", ".join(invalid_files)
                )

            else:

                from django.db import transaction

                with transaction.atomic():

                    for uploaded_file in uploaded_files:

                        Document.objects.create(
                            title=os.path.splitext(
                                uploaded_file.name
                            )[0],

                            file=uploaded_file,

                            original_filename=uploaded_file.name,

                            sender=None,

                            recipient=recipient,

                            visitor_name=visitor_name,

                            visitor_contact=visitor_contact,

                            is_visitor_upload=True,
                        )

                messages.success(
                    request,
                    f"SUCCESS! {len(uploaded_files)} document(s) sent to {recipient.username}."
                )

                return redirect("visitor")

    return render(
        request,
        "visitor.html",
        {
            "secretaries": secretaries,
        }
    )
# CUSTOMER PAGES
@login_required
@user_passes_test(is_customer)
def customer_page(request):

    sent_documents = Document.objects.filter(
        sender=request.user
    ).select_related(
        "recipient"
    ).order_by("-created_at")

    received_documents = Document.objects.filter(
        recipient=request.user
    ).select_related(
        "sender"
    ).order_by("-created_at")

    recent_documents = Document.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).select_related(
        "sender", "recipient"
    ).order_by("-created_at")[:5]

    sent_count = sent_documents.count()
    received_count = received_documents.count()

    return render(request, "customer/dashboard.html", {
        "active_page": "dashboard",
        "sent_documents": sent_documents,
        "received_documents": received_documents,
        "recent_documents": recent_documents,
        "sent_count": sent_count,
        "received_count": received_count,
        "total_count": sent_count + received_count,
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

    documents = Document.objects.filter(
        sender=request.user
    ).select_related(
        "recipient"
    ).order_by("-created_at")

    search_query = request.GET.get("q", "").strip()

    if search_query:
        documents = documents.filter(
            Q(title__icontains=search_query) |
            Q(original_filename__icontains=search_query) |
            Q(recipient_username_icontains=search_query)
        )

    return render(request, "customer/my_documents.html", {
        "active_page": "documents",
        "documents": documents,
        "search_query": search_query,
        "document_count": documents.count(),
    })
@login_required
@user_passes_test(is_customer)
def customer_received(request):

    documents = Document.objects.filter(
        recipient=request.user
    ).order_by("-created_at")
    return render(request, "customer/received_documents.html", {
        "active_page": "received",
        "documents": documents,
    })
@login_required
@user_passes_test(is_customer)
def customer_profile(request):
    return render(request, "customer/profile.html", {
        "active_page": "profile"
    })
@login_required
@user_passes_test(is_customer)
def customer_delete_document(request, document_id):

    if request.method != "POST":
        return redirect("customer_received")

    document = get_object_or_404(
        Document,
        id=document_id,
        recipient=request.user
    )

    file_name = document.file.name if document.file else None

    document.delete()

    if file_name:
        document.file.storage.delete(file_name)

    messages.success(request, "Document deleted successfully.")

    return redirect("customer_received")
# SECRETARY PAGES
@login_required
@user_passes_test(is_secretary)
def secretary_dashboard(request):

    customer_group = Group.objects.filter(
        name="Customer"
    ).first()

    total_customers = (
        customer_group.user_set.count()
        if customer_group else 0
    )

    incoming_documents = Document.objects.filter(
        recipient=request.user
    ).select_related(
        "sender", "recipient"
    ).order_by("-created_at")

    sent_documents = Document.objects.filter(
        sender=request.user
    ).select_related(
        "sender", "recipient"
    ).order_by("-created_at")

    recent_documents = Document.objects.filter(
        Q(sender=request.user) |
        Q(recipient=request.user)
    ).select_related(
        "sender", "recipient"
    ).order_by("-created_at")[:5]

    return render(request, "secretary/dashboard.html", {
        "active_page": "dashboard",
        "incoming_count": incoming_documents.count(),
        "sent_count": sent_documents.count(),
        "customer_count": total_customers,
        "recent_documents": recent_documents,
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

    customers = User.objects.filter(
        groups__name="Customer"
    ).distinct().order_by("username")

    customer_ids = customers.values_list("id", flat=True)

    documents = Document.objects.filter(
        recipient=request.user,
        sender_id__in=customer_ids
    ).select_related(
        "sender", "recipient"
    ).order_by("-created_at")

    search_query = request.GET.get("q", "").strip()
    selected_customer = request.GET.get("customer", "").strip()

    if search_query:
        documents = documents.filter(
            Q(title__icontains=search_query) |
            Q(original_filename__icontains=search_query) |
            Q(sender_username_icontains=search_query)
        )

    if selected_customer:
        documents = documents.filter(
            sender_id=selected_customer
        )

    return render(request, "secretary/customers.html", {
        "active_page": "customers",
        "customers": customers,
        "documents": documents,
        "search_query": search_query,
        "selected_customer": selected_customer,
        "document_count": documents.count(),
    })
@login_required
@user_passes_test(is_secretary)
def secretary_send(request):

    customer_group = Group.objects.filter(name="Customer").first()

    customers = (
        customer_group.user_set.all()
        if customer_group else []
    )

    if request.method == "POST":

        recipient_id = request.POST.get("recipient")
        title = request.POST.get("title", "").strip()
        uploaded_file = request.FILES.get("file")

        if not customer_group:
            messages.error(request, "No Customer group was found.")

        elif not recipient_id or not title or not uploaded_file:
            messages.error(
                request,
                "Please select a customer, enter a title and choose a document."
            )

        else:
            recipient = get_object_or_404(
                customer_group.user_set,
                id=recipient_id
            )

            Document.objects.create(
                title=title,
                file=uploaded_file,
                original_filename=uploaded_file.name,
                sender=request.user,
                recipient=recipient,
                status="sent"
            )

            messages.success(
                request,
                f"Document successfully sent to {recipient.username}."
            )

            return redirect("secretary_send")

    return render(request, "secretary/send_documents.html", {
        "active_page": "send",
        "customers": customers,
    })
@login_required
@user_passes_test(is_secretary)
def secretary_history(request):

    documents = Document.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).select_related(
        "sender", "recipient"
    ).order_by("-created_at")

    search_query = request.GET.get("q", "").strip()
    activity_type = request.GET.get("activity", "").lower()

    if search_query:
        documents = documents.filter(
            Q(title__icontains=search_query) |
            Q(original_filename__icontains=search_query) |
            Q(visitor_name__icontains=search_query) |
            Q(sender_username_icontains=search_query) |
            Q(recipient_username_icontains=search_query)
        )

    if activity_type == "received":
        documents = documents.filter(recipient=request.user)

    elif activity_type == "sent":
        documents = documents.filter(sender=request.user)

    return render(request, "secretary/history.html", {
        "active_page": "history",
        "documents": documents,
        "search_query": search_query,
        "selected_activity": activity_type,
        "history_count": documents.count(),
    })
@login_required
@user_passes_test(is_secretary)
def secretary_profile(request):
    return render(request, "secretary/profile.html", {
        "active_page": "profile"
    })
@login_required
@user_passes_test(is_secretary)
def secretary_delete_document(request, document_id):

    if request.method != "POST":
        return redirect("secretary_incoming")

    document = get_object_or_404(
        Document,
        id=document_id,
        recipient=request.user
    )

    # Save the file path before deleting the database record
    file_name = document.file.name if document.file else None

    document.delete()

    # Also delete the actual uploaded file
    if file_name:
        document.file.storage.delete(file_name)

    messages.success(request, "Document deleted successfully.")

    return redirect("secretary_incoming")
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

    total_documents = Document.objects.count()

    recent_documents = Document.objects.select_related(
        "sender", "recipient"
    ).order_by("-created_at")[:5]

    return render(request, "admin_portal/dashboard.html", {
        "active_page": "dashboard",
        "customer_count": customers,
        "secretary_count": secretaries,
        "document_count": total_documents,
        "recent_documents": recent_documents,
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
    from django.contrib.auth.models import User
    from django.db.models import Q

    customers = User.objects.filter(
        groups__name="Customer"
    ).distinct().order_by("username")

    search = request.GET.get("q", "").strip()

    if search:
        customers = customers.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search)
        )

    for customer in customers:
        customer.documents_sent_count = Document.objects.filter(
            sender=customer
        ).count()

        customer.documents_received_count = Document.objects.filter(
            recipient=customer
        ).count()

    return render(request, "admin_portal/customer.html", {
        "customers": customers,
        "active_page": "customers",
    })


@login_required
@user_passes_test(is_admin)
def admin_secretaries(request):
    from django.contrib.auth.models import User
    from django.db.models import Q

    secretaries = User.objects.filter(
        groups__name="Secretary"
    ).distinct().order_by("username")

    search = request.GET.get("q", "").strip()

    if search:
        secretaries = secretaries.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search)
        )

    for secretary in secretaries:
        secretary.documents_received_count = Document.objects.filter(
            recipient=secretary
        ).count()

        secretary.documents_sent_count = Document.objects.filter(
            sender=secretary
        ).count()

    return render(request, "admin_portal/secretaries.html", {
        "secretaries": secretaries,
        "active_page": "secretaries",
    })
@login_required
@user_passes_test(is_admin)
def admin_customer_activity(request, user_id):
    customer = get_object_or_404(
        User,
        id=user_id,
        groups__name="Customer"
    )

    documents_sent = Document.objects.filter(
        sender=customer
    ).order_by("-created_at")

    documents_received = Document.objects.filter(
        recipient=customer
    ).order_by("-created_at")

    return render(request, "admin_portal/customer_activity.html", {
        "customer": customer,
        "documents_sent": documents_sent,
        "documents_received": documents_received,
        "active_page": "customers",
    })


@login_required
@user_passes_test(is_admin)
def admin_secretary_activity(request, user_id):
    secretary = get_object_or_404(
        User,
        id=user_id,
        groups__name="Secretary"
    )

    documents_received = Document.objects.filter(
        recipient=secretary
    ).order_by("-created_at")

    documents_sent = Document.objects.filter(
        sender=secretary
    ).order_by("-created_at")

    return render(request, "admin_portal/secretary_activity.html", {
        "secretary": secretary,
        "documents_received": documents_received,
        "documents_sent": documents_sent,
        "active_page": "secretaries",
    })
@login_required
@user_passes_test(is_admin)
def admin_documents(request):

    documents = Document.objects.select_related(
        "sender", "recipient"
    ).order_by("-created_at")

    search_query = request.GET.get("q", "").strip()
    file_type = request.GET.get("type", "").lower()

    # Search by title, filename, sender or recipient
    if search_query:
        documents = documents.filter(
            Q(title__icontains=search_query) |
            Q(original_filename__icontains=search_query) |
            Q(visitor_name__icontains=search_query) |
            Q(sender_username_icontains=search_query) |
            Q(recipient_username_icontains=search_query)
        )

    # Filter by document type
    file_types = {
        "pdf": [".pdf"],
        "word": [".doc", ".docx"],
        "excel": [".xls", ".xlsx"],
        "images": [".jpg", ".jpeg", ".png", ".gif", ".webp"],
    }

    if file_type in file_types:
        type_filter = Q()

        for extension in file_types[file_type]:
            type_filter |= Q(
                original_filename__iendswith=extension
            )

        documents = documents.filter(type_filter)

    return render(request, "admin_portal/documents.html", {
        "active_page": "documents",
        "documents": documents,
        "document_count": documents.count(),
        "search_query": search_query,
        "selected_type": file_type,
    })
@login_required
@user_passes_test(is_admin)
def admin_history(request):
    documents = Document.objects.select_related(
        "sender", "recipient"
    ).order_by("-created_at")

    search_query = request.GET.get("q", "").strip()
    activity_type = request.GET.get("activity", "").lower()

    if search_query:
        documents = documents.filter(
            Q(title__icontains=search_query) |
            Q(original_filename__icontains=search_query) |
            Q(visitor_name__icontains=search_query) |
            Q(sender_username_icontains=search_query) |
            Q(recipient_username_icontains=search_query)
        )

    if activity_type == "upload":
        documents = documents.filter(is_visitor_upload=True)

    elif activity_type == "send":
        documents = documents.filter(
            sender__isnull=False,
            is_visitor_upload=False
        )

    return render(request, "admin_portal/history.html", {
        "active_page": "history",
        "documents": documents,
        "search_query": search_query,
        "selected_activity": activity_type,
        "history_count": documents.count(),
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


  