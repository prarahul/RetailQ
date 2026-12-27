from django.contrib import admin
from .models import Client, Case, Error, Batch

admin.site.register([Client, Case, Error, Batch])
from . import models as db

for model in (
    db.Market,
    db.Geography,
    db.Brand,
    db.Category,
    db.Product,
    db.Store,
    db.Department,
    db.Employee,
    db.CustomerContract,
    db.Deliverable,
    db.DeliverySchedule,
    db.DeliveryLog,
    db.BusinessPlan,
    db.BusinessKPI,
    db.HistoricalTicket,
    db.CustomerFeedback,
    db.RootCauseAnalysis,
    db.HistoricalChange,
    db.KnowledgeBase,
):
    fields = tuple(f.name for f in model._meta.fields if f.name != "id")
    relations = tuple(f.name for f in model._meta.fields if f.is_relation)
    options = {
        "list_display": fields,
        "list_select_related": True,
        "raw_id_fields": relations,
        "list_per_page": 50,
        "has_add_permission": lambda self, request: False,
        "has_change_permission": lambda self, request, obj=None: False,
        "has_delete_permission": lambda self, request, obj=None: False,
    }
    admin.site.register(
        model, type(model.__name__ + "Admin", (admin.ModelAdmin,), options)
    )
