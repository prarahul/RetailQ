from django.core.management.base import BaseCommand
from retail.models import Snapshot
from retail.reports import render_file
from pathlib import Path


class Command(BaseCommand):
    def handle(self, *args, **kw):
        for r in Snapshot.objects.filter(client__name="Orchard").order_by("id"):
            for ext in ("csv", "xlsx", "pdf", "pptx"):
                Path(f"samples/orchard-{r.id}.{ext}").write_bytes(
                    render_file(r, ext).content
                )
