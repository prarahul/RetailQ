import csv,json,re
from django.http import HttpResponse,Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.contrib.admin.views.decorators import staff_member_required
from .models import Client,ResearchRun
from .real import ROOT,SOURCES,source_url
from .selection import current
from .studies import block
from .history import safe
from .pro import ask

def olist(s):
    s.update(metric='Delivered order payments · BRL',trend=s['series'],
        headline='Compare ratings by delivery timing and inspect buyer segments.',
        note='Review counts and orders have different denominators. Correlation alone cannot establish the cause of a low rating.',
        blocks=[block('Delivery reviews','Group|Reviews|Positive|Positive %',s['reviews'],'4–5 stars'),
        block('Sentiment','Label|Comments',s['sentiment'],f"Balanced accuracy {s['accuracy']}% on {s['test']} holdout comments."),
        block('Forecast','Target|Ridge|Baseline|Ridge MAE|Baseline MAE',[[s['target'],s['forecast'],s['series'][-1][1],s['err'],s['naive']]],'Delivered order payments · BRL'),
        block('Segments','Segment|Buyers|Orders|Mean recency|Payments · BRL',s['rfm'],'Delivered orders only')])
    return s

def answer(k,q,s):
    if not q:return ''
    if k=='olist':return ask(q,s)
    query=q.casefold()
    if 'peak' in query or 'highest' in query:
        label,value=max(s['trend'],key=lambda r:r[1])
        return f"{s['metric']} · {label} · {value:,.2f}"
    if k=='instacart' and 'with ' in query:
        item=query.split('with ',1)[1].strip(' ?.')
        matches=[r for r in s['blocks'][0]['rows'] if r[0].casefold()==item]
        if matches:
            a,b,n,c,l=matches[0]
            return f'{a} → {b} · {n:,} shared baskets · {c}% confidence · {l}× lift'
        return 'Choose an exact product from the first column of Basket recommendations.'
    if k=='walmart' and (m:=re.search(r'\bstore (\d+)\b',query)):
        for a,b,c in s['blocks'][1]['rows']:
            if str(a)==m[1]:return f'Store {a} · USD {b:,.2f} · {c}% of observed sales'
        return 'Store not found.'
    keywords={'uci':['segment|buyer|rfm','retention|return','forecast'],'walmart':['holiday','store','season'],'instacart':['basket|pair','reorder','prediction|brier'],'journey':['basket|household','promo|discount','loyal|brand|private']}[k]
    for i,pattern in enumerate(keywords):
        if re.search(pattern,query):
            b=s['blocks'][i]
            lines=b['rows'][-1:] if k=='uci' and i==1 else b['rows'][:3]
            return b['title']+' · '+' / '.join(b['head'])+' — '+' • '.join(' / '.join(map(str,r)) for r in lines)
    return 'Try one of the suggested questions below.'

examples={'uci':['Monthly retention','Forecast','RFM segments'],'walmart':['Holiday weeks','Store 20','Peak month'],'journey':['Brand preference','Discount comparison','Household frequency'],'instacart':['What goes with Banana?','Reorder estimates','Prediction check'],'olist':['Late delivery reviews','Sentiment','Forecast']}

def export_lab(k,s,fmt):
    data=[['RetailIQ Research Lab',SOURCES[k][0]],[SOURCES[k][1],source_url(k)],['Archive SHA-256',s['hash']],[s['headline']],[s['note']],[],['Period or product',s['metric']],*s['trend']]
    for b in s['blocks']:data.extend([[],[b['title']],[b['note']],b['head'],*b['rows']])
    if fmt=='xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font,PatternFill,Alignment
        r=HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        wb=Workbook();ws=wb.active;ws.title='Research';ws.freeze_panes='A2'
        for letter in 'ABCDE':ws.column_dimensions[letter].width=45 if letter=='A' else 25
        for i,row in enumerate(data,1):
            ws.append(list(map(safe,row)))
            if len(row)==1:
                ws.merge_cells(start_row=i,end_row=i,start_column=1,end_column=5)
                ws.cell(i,1).alignment=Alignment(wrap_text=True)
                ws.row_dimensions[i].height=40
            if i==1 or i==7 or (i>1 and not data[i-2]):
                for cell in ws[i]:
                    cell.fill=PatternFill('solid',fgColor='12364B')
                    cell.font=Font(bold=True,color='FFFFFF')
        wb.save(r)
    elif fmt=='csv':
        r=HttpResponse(content_type='text/csv; charset=utf-8')
        r.write('\ufeff')
        w=csv.writer(r)
        for row in data:w.writerow(map(safe,row))
    else:raise Http404
    r['Content-Disposition']=f'attachment; filename="{k}-research.{fmt}"'
    return r

@never_cache
@staff_member_required(login_url='/')
def lab(request):
    k=current(request)
    path=ROOT/('study.json' if k=='olist' else k+'-study.json')
    if not path.exists():return HttpResponse('Study unavailable. Run manage.py refresh_study --source '+k,status=409)
    s=json.loads(path.read_text())
    if s['hash']!=json.loads((ROOT/(k+'.json')).read_text())['sha256']:
        return HttpResponse('Study is out of date. Run manage.py refresh_study --source '+k,status=409)
    if k=='olist':olist(s)
    if request.GET.get('export'):return export_lab(k,s,request.GET['export'])
    q=request.GET.get('q','')[:180]
    peak=max(abs(x[1]) for x in s['trend']) or 1
    bars=[(label,f'{v:,.2f}',round(100*abs(v)/peak,2)) for label,v in s['trend']]
    return render(request,'lab.html',dict(s=s,page='Lab',c=Client.objects.first(),q=q,answer=answer(k,q,s),examples=examples[k],
        title=SOURCES[k][0],credit=SOURCES[k][1],url=source_url(k),bars=bars,
        baseline=f"{s['series'][-1][1]:,.2f}" if k=='olist' else None,
        records=ResearchRun.objects.filter(source=k,purpose='Case').exclude(status='Resolved').count()))
