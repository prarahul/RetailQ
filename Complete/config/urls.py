from retail.hub import hub
from django.contrib.auth.views import PasswordChangeView
from retail.quality import quality
from retail.operations import operations
from django.contrib import admin
from django.urls import path
from retail import views

urlpatterns = [
    path("datasets/",hub),
    path("password/", PasswordChangeView.as_view(template_name="password.html", success_url="/?updated=1")),
    path("quality/", quality),
    path("operations/", operations),
    path("admin/", admin.site.urls),
    path("", views.home),
    path("session/", views.session),
    path("api/<int:id>/", views.desk),
    path("api/<int:id>/<int:rid>.<str:fmt>", views.download),
]
