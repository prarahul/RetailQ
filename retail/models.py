from django.db import models as m
from django.contrib.auth.models import User


class Client(m.Model):
    name = m.CharField(max_length=80, unique=True)
    login = m.OneToOneField(User, on_delete=m.CASCADE)
    hours = m.PositiveIntegerField(default=24)

    def __str__(self):
        return self.name


class Batch(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    digest = m.CharField(max_length=64)
    accepted = m.IntegerField(default=0)
    rejected = m.IntegerField(default=0)
    created = m.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("client", "digest")


class Sale(m.Model):
    batch = m.ForeignKey(Batch, on_delete=m.CASCADE)
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    ref = m.CharField(max_length=40)
    date = m.DateField()
    store = m.IntegerField()
    sku = m.IntegerField()
    units = m.IntegerField()
    rupees = m.BigIntegerField()

    class Meta:
        unique_together = ("client", "ref")
        indexes = [m.Index(fields=["client", "date"])]


class Error(m.Model):
    batch = m.ForeignKey(Batch, on_delete=m.CASCADE)
    line = m.IntegerField()
    reason = m.CharField(max_length=80)
    raw = m.JSONField()


class Case(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    title = m.CharField(max_length=180)
    priority = m.CharField(max_length=2)
    status = m.CharField(max_length=24, default="New")
    owner = m.CharField(max_length=80, blank=True)
    due = m.DateTimeField()
    created = m.DateTimeField(auto_now_add=True)
    resolved = m.DateTimeField(null=True)
    cause = m.TextField(blank=True)
    escalated = m.BooleanField(default=False)


class Event(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    case = m.ForeignKey(Case, null=True, on_delete=m.CASCADE)
    actor = m.CharField(max_length=150)
    note = m.TextField()
    created = m.DateTimeField(auto_now_add=True)


class Snapshot(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    created = m.DateTimeField(auto_now_add=True)
    data = m.JSONField()


class Change(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    summary = m.CharField(max_length=200)
    status = m.CharField(max_length=20, default="Requested")
    impact = m.TextField(blank=True)
    created = m.DateTimeField(auto_now_add=True)
    snapshot = m.ForeignKey(Snapshot, null=True, on_delete=m.PROTECT)
