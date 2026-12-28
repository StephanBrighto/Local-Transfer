from django.urls import path
from . import views
urlpatterns = [
    # LOGIN AND VISITOR
    path("", views.login_page, name="login"),
     # Other existing routes...

    path(
        "documents/<int:document_id>/download/",
        views.document_download,
        name="document_download"
    ),
    path(
        "documents/<int:document_id>/download/",
        views.document_download,
        name="document_preview"
    ),
    path("visitor/", views.visitor_page, name="visitor"),
    path("logout/", views.logout_user, name="logout"),
    # CUSTOMER
    path("customer/", views.customer_page, name="customer"),
    path("customer/upload/", views.customer_upload, name="customer_upload"),
    path("customer/documents/", views.customer_documents, name="customer_documents"),
    path("customer/received/", views.customer_received, name="customer_received"),
    path("customer/profile/", views.customer_profile, name="customer_profile"),
    path(
    "customer/delete-document/<int:document_id>/",
    views.customer_delete_document,
    name="customer_delete_document"
),
    # SECRETARY
    path("secretary/", views.secretary_dashboard, name="secretary_dashboard"),
    path("secretary/incoming/", views.secretary_incoming, name="secretary_incoming"),
    path("secretary/customers/", views.secretary_customers, name="secretary_customers"),
    path("secretary/send/", views.secretary_send, name="secretary_send"),
    path("secretary/history/", views.secretary_history, name="secretary_history"),
    path("secretary/profile/", views.secretary_profile, name="secretary_profile"),
    path("secretary/delete-document/<int:document_id>/", views.secretary_delete_document,name="secretary_delete_document"),
    # ADMIN
    path("admin-portal/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-portal/customers/", views.admin_customers, name="admin_customers"),
    path("admin-portal/customers/<int:user_id>/", views.admin_customer_activity, name="admin_customer_activity"),
    path("admin-portal/secretaries/", views.admin_secretaries, name="admin_secretaries"),
    path("admin-portal/secretaries/<int:user_id>/", views.admin_secretary_activity, name="admin_secretary_activity"),
    path("admin-portal/documents/", views.admin_documents, name="admin_documents"),
    path("admin-portal/history/", views.admin_history, name="admin_history"),
    path("admin-portal/system/", views.admin_system, name="admin_system"),
    path("admin-portal/profile/", views.admin_profile, name="admin_profile"),
]