from retail.quality import quality
from retail.operations import operations
from django.contrib import admin
from django.urls import path
from retail import views

urlpatterns = [
    path("quality/", quality),
    path("operations/", operations),
    path("admin/", admin.site.urls),
    path("", views.home),
    path("session/", views.session),
    path("api/<int:id>/", views.desk),
    path("api/<int:id>/<int:rid>.<str:fmt>", views.download),
]
