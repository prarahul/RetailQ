from django.contrib import admin
from .models import Client, Case, Error, Batch

admin.site.register([Client, Case, Error, Batch])
