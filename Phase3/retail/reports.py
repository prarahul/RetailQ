import io, csv
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo
from reportlab.pdfgen.canvas import Canvas
from pptx import Presentation
from rest_framework.exceptions import ValidationError


def render_file(r, fmt):
    out = io.BytesIO()
    title = f"RetailIQ | {r.client.name} | Report {r.id}"
    lines = [
        f"{x['month']}     INR {x['revenue']:,}     {x['units']:,} units     {x['orders']:,} orders"
        for x in r.data["months"]
    ]
    if fmt == "xlsx":
        w = Workbook()
        w.remove(w.active)
        for name, rows in r.data.items():
            s = w.create_sheet(name.title())
            s.freeze_panes = "B2"
            if not rows:
                continue
            s.append(list(rows[0]))
            for row in rows:
                s.append([row[key] for key in rows[0]])
            for col in "ABCD":
                s.column_dimensions[col].width = 20
            t = Table(displayName=name + "Data", ref=s.dimensions)
            t.tableStyleInfo = TableStyleInfo(
                name="TableStyleMedium2", showRowStripes=True
            )
            s.add_table(t)
        w.save(out)
    elif fmt == "pdf":
        p = Canvas(out, pagesize=(595, 842))
        p.setTitle(title)
        for i in range(0, len(lines) or 1, 24):
            p.setFillColorRGB(0.04, 0.19, 0.26)
            p.rect(0, 740, 595, 102, fill=1)
            p.setFillColorRGB(1, 1, 1)
            p.setFont("Helvetica-Bold", 19)
            p.drawString(38, 780, title)
            p.setFillColorRGB(0.05, 0.28, 0.32)
            p.setFont("Helvetica", 12)
            for n, line in enumerate(lines[i : i + 24]):
                p.drawString(38, 705 - n * 27, line)
            p.drawString(38, 32, "Synthetic retail data  /  Monthly sales")
            p.showPage()
        p.save()
    elif fmt == "pptx":
        deck = Presentation()
        for i in range(0, len(lines) or 1, 5):
            slide = deck.slides.add_slide(deck.slide_layouts[1])
            slide.shapes.title.text = title
            slide.placeholders[1].text = "\n".join(lines[i : i + 5])
        deck.save(out)
    elif fmt == "csv":
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=["month", "revenue", "units", "orders"])
        w.writeheader()
        w.writerows(r.data["months"])
        out.write(buf.getvalue().encode())
    else:
        raise ValidationError("Unknown format")
    return HttpResponse(
        out.getvalue(),
        content_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="RetailIQ-{r.client_id}-{r.id}.{fmt}"'
        },
    )
