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


class Named(m.Model):
    name = m.CharField(max_length=100, unique=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name


class Market(Named):
    pass


class Geography(Named):
    state = m.CharField(max_length=64)
    market = m.ForeignKey(Market, on_delete=m.PROTECT)


class Brand(Named):
    pass


class Category(Named):
    pass


class Product(Named):
    sku = m.PositiveIntegerField(primary_key=True)
    brand = m.ForeignKey(Brand, on_delete=m.PROTECT)
    category = m.ForeignKey(Category, on_delete=m.PROTECT)
    price = m.PositiveIntegerField()


class Store(Named):
    code = m.PositiveIntegerField(primary_key=True)
    geography = m.ForeignKey(Geography, on_delete=m.PROTECT)


class Department(Named):
    pass


class Employee(Named):
    department = m.ForeignKey(Department, on_delete=m.PROTECT)


class CustomerContract(m.Model):
    client = m.OneToOneField(Client, on_delete=m.PROTECT)
    manager = m.ForeignKey(Employee, on_delete=m.PROTECT)
    start = m.DateField()
    end = m.DateField()

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(end__gte=m.F("start")), name="valid_contract_dates"
            )
        ]

    def __str__(self):
        return str(self.client)


class Deliverable(m.Model):
    contract = m.ForeignKey(CustomerContract, on_delete=m.PROTECT)
    title = m.CharField(max_length=100)

    def __str__(self):
        return f"{self.contract} / {self.title}"


class DeliverySchedule(m.Model):
    report = m.OneToOneField(Deliverable, on_delete=m.PROTECT)
    frequency = m.CharField(max_length=20)
    deadline = m.TimeField()

    def __str__(self):
        return str(self.report)


class DeliveryLog(m.Model):
    schedule = m.ForeignKey(DeliverySchedule, on_delete=m.PROTECT)
    due = m.DateTimeField()
    delivered = m.DateTimeField(null=True)

    class Meta:
        unique_together = ("schedule", "due")


class BusinessPlan(m.Model):
    contract = m.OneToOneField(CustomerContract, on_delete=m.PROTECT)
    objective = m.TextField()

    def __str__(self):
        return str(self.contract)


class BusinessKPI(m.Model):
    plan = m.ForeignKey(BusinessPlan, on_delete=m.PROTECT)
    metric = m.CharField(max_length=80)
    target_pct = m.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        unique_together = ("plan", "metric")
        constraints = [
            m.CheckConstraint(
                condition=m.Q(target_pct__range=(0, 100)), name="valid_pct"
            )
        ]


class HistoricalTicket(m.Model):
    client = m.ForeignKey(Client, on_delete=m.PROTECT)
    reference = m.CharField(max_length=40, unique=True)
    analyst = m.ForeignKey(Employee, on_delete=m.PROTECT)
    topic = m.CharField(max_length=80)
    opened = m.DateTimeField()
    due = m.DateTimeField()
    resolved = m.DateTimeField()

    class Meta:
        constraints = [
            m.CheckConstraint(
                condition=m.Q(resolved__gte=m.F("opened"), due__gt=m.F("opened")),
                name="valid_ticket_dates",
            )
        ]

    def __str__(self):
        return self.reference


class CustomerFeedback(m.Model):
    ticket = m.OneToOneField(HistoricalTicket, on_delete=m.PROTECT)
    rating = m.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            m.CheckConstraint(condition=m.Q(rating__range=(1, 5)), name="valid_rating")
        ]


class RootCauseAnalysis(m.Model):
    ticket = m.OneToOneField(HistoricalTicket, on_delete=m.PROTECT)
    cause = m.TextField()
    corrective_action = m.TextField()
    prevention = m.TextField()


class HistoricalChange(m.Model):
    ticket = m.OneToOneField(HistoricalTicket, on_delete=m.PROTECT)
    description = m.CharField(max_length=160)
    decision = m.CharField(max_length=30)


class KnowledgeBase(Named):
    department = m.ForeignKey(Department, on_delete=m.PROTECT)
    procedure = m.TextField()


class QualityRun(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    created = m.DateTimeField(auto_now_add=True)
    analyst = m.CharField(max_length=150)
    result = m.JSONField()
    issue = m.ForeignKey(Case, on_delete=m.SET_NULL, null=True)


class PublicationPlan(m.Model):
    client = m.OneToOneField(Client, on_delete=m.CASCADE)
    at = m.TimeField()
    enabled = m.BooleanField(default=False)
    last_day = m.DateField(null=True)
    result = m.CharField(max_length=180, blank=True)


class Receipt(m.Model):
    snapshot = m.OneToOneField(Snapshot, on_delete=m.CASCADE)
    downloaded = m.DateTimeField(auto_now_add=True)
    format = m.CharField(max_length=8)


class Account(m.Model):
    client = m.OneToOneField(Client,on_delete=m.CASCADE)
    contact = m.CharField(max_length=150)
    channel = m.CharField(max_length=100)
    requirements = m.TextField()
    region = m.CharField(max_length=90)


class Milestone(m.Model):
    client = m.ForeignKey(Client,on_delete=m.CASCADE)
    goal = m.CharField(max_length=180)
    owner = m.CharField(max_length=90)
    due = m.DateField()
    progress = m.PositiveSmallIntegerField(default=0)


class Investigation(m.Model):
    case = m.OneToOneField(Case,on_delete=m.CASCADE)
    department = m.CharField(max_length=70)
    topic = m.CharField(max_length=70)
    cause = m.TextField(blank=True)
    correction = m.TextField(blank=True)
    prevention = m.TextField(blank=True)


class PrivateNote(m.Model):
    case = m.ForeignKey(Case,on_delete=m.CASCADE)
    author = m.CharField(max_length=150)
    body = m.TextField()
    created = m.DateTimeField(auto_now_add=True)


class Survey(m.Model):
    case = m.OneToOneField(Case,on_delete=m.CASCADE)
    score = m.PositiveSmallIntegerField()
    feedback = m.TextField(blank=True)
    created = m.DateTimeField(auto_now_add=True)


class Guide(m.Model):
    client = m.ForeignKey(Client,on_delete=m.CASCADE)
    title = m.CharField(max_length=160)
    procedure = m.TextField()
    author = m.CharField(max_length=150)


class ResearchRun(m.Model):
    source = m.CharField(max_length=20)
    created = m.DateTimeField(auto_now_add=True)
    author = m.CharField(max_length=150)
    snapshot = m.JSONField()
    purpose = m.CharField(max_length=16)
    subject = m.CharField(max_length=160)
    status = m.CharField(max_length=20, default="Open")
    history = m.JSONField(default=list)


class Dispatch(m.Model):
    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    key = m.CharField(max_length=120,unique=True)
    title = m.CharField(max_length=180)
    body = m.TextField()
    snapshot = m.ForeignKey(Snapshot,on_delete=m.CASCADE,null=True)
    status = m.CharField(max_length=40,default='Preview')
    recipient = m.CharField(max_length=254, blank=True)
    created = m.DateTimeField(auto_now_add=True)


class EmailControl(m.Model):
    enabled = m.BooleanField(default=False)
    updated = m.DateTimeField(auto_now=True)


class EmailRecord(m.Model):
    DRAFT = "Draft"
    SENT = "Sent"
    FAILED = "Failed"
    STATUS_CHOICES = [(DRAFT, "Draft"), (SENT, "Sent"), (FAILED, "Failed")]

    client = m.ForeignKey(Client, on_delete=m.CASCADE)
    created_by = m.ForeignKey(User, null=True, on_delete=m.SET_NULL)
    to = m.TextField()
    cc = m.TextField(blank=True)
    bcc = m.TextField(blank=True)
    subject = m.CharField(max_length=180)
    body = m.TextField()
    snapshot = m.ForeignKey(Snapshot, null=True, blank=True, on_delete=m.PROTECT)
    attachment_formats = m.JSONField(default=list, blank=True)
    status = m.CharField(max_length=8, choices=STATUS_CHOICES, default=DRAFT)
    failure_reason = m.CharField(max_length=80, blank=True)
    created = m.DateTimeField(auto_now_add=True)
    sent = m.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created"]
