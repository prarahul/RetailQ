from retail.health import health
from retail.local_status import integrations
from retail.pro import portal
from retail.lab import lab
from retail.brief import ticket
from retail.history import history
from retail.hub import hub
from django.contrib.auth.views import PasswordChangeView
from retail.quality import quality
from retail.operations import operations
from django.contrib import admin
from django.urls import path
from retail import views
from retail.email_views import email_centre

urlpatterns = [
    path("healthz/", health),
    path("integrations/",integrations),
    path("portal/",portal),path("lab/",lab),
    path("brief/ticket/<int:pk>/",ticket),
    path("history/",history),
    path("datasets/",hub),
    path("password/", PasswordChangeView.as_view(template_name="password.html", success_url="/?updated=1")),
    path("quality/", quality),
    path("operations/", operations),
    path("email/", email_centre),
    path("admin/", admin.site.urls),
    path("", views.home),
    path("session/", views.session),
    path("api/<int:id>/", views.desk),
    path("api/<int:id>/<int:rid>.<str:fmt>", views.download),
]
