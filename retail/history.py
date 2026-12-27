from .selection import current
import csv, gzip, json, io
from functools import lru_cache
from urllib.parse import urlencode
from django.shortcuts import render,redirect,get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.http import Http404,HttpResponse,HttpResponseBadRequest
from django.db import transaction
from django.utils import timezone
from django.views.decorators.cache import never_cache
from .models import ResearchRun,Client
from .real import ROOT,SOURCES,source_url
import pandas as pd

# Money is stored in minor units. Rates are calculated after filtering.
CONFIG={
'olist':('Month|State|Category|Buyer type','Payments (BRL)|Orders|Dated deliveries|On time|Reviews|4–5 stars|1–2 stars|No review|Missing payment|Canceled|No items|Repeat orders',
    [('On-time delivery',3,2),('Positive reviews',5,4),('Repeat order share',11,1)],
    [7,8,9,10],
    'All order statuses. Payments include freight and are not net revenue. Each order is counted once. Mixed baskets have their own category. Repeat means a later order by the same buyer in the full history. Delivery compares calendar dates. Ratings count review rows, not support surveys.'),
'uci':('Month|Country|Line type|Description','Net sales (GBP)|Invoice lines|Net units|Missing buyer ID|Negative quantities',
    [('Missing ID rate',3,1),('Negative line rate',4,1)],[3,4],
    'Both worksheets as supplied. Negative quantities reduce sales. Overlapping invoice lines may appear in both sheets. Values use prices rounded to pence. Zero-price rows are grouped. Descriptions can include shipping and adjustments.'),
'walmart':('Month|Store|Department|Week type','Sales (USD)|Store-department weeks|Negative sales|Zero sales',
    [('Negative row rate',2,1),('Zero row rate',3,1)],[2,3],
    'Observed training weeks only. Each week belongs to the month of its recorded date. Month totals can contain different numbers of weeks. Store and department identifiers are anonymised.'),
'journey':('Week|Department|Brand type|Commodity','Sales (USD)|Transaction lines|Quantity|Discounted lines|Unknown products',
    [('Discounted line share',3,1),('Unmatched product rate',4,1)],[4],
    'Household panel. National and Private are brand types, not individual brand names. Discounts are already reflected in sales value. Weeks are relative to this study.'),
'instacart':('Hour|Department|Aisle|Product','Product lines|Reordered lines|First purchases',
    [('Reorder rate',1,0),('First purchase rate',2,0)],[],
    'Prior and training orders only. The 500 most purchased products are individually named. Remaining products are grouped by department and aisle. Hours are time of day, not calendar dates. No prices are supplied.')
}
@lru_cache(maxsize=3)
def load(k,version):
    with gzip.open(ROOT/'cubes'/(k+'.gz'),'rt',encoding='utf-8') as f:
        src=json.load(f)
    return pd.DataFrame(src.pop('rows')),src

def stats(k,get):
    dims,metrics,rates,checks,note=CONFIG[k]
    dims=dims.split('|')
    metrics=metrics.split('|')
    df,meta=load(k,(ROOT/'cubes'/(k+'.gz')).stat().st_mtime_ns)
    periods=sorted(df[0].unique())
    selected={}
    controls=[]
    for i,name in enumerate(dims[1:],1):
        field='f'+str(i)
        choices=sorted(df[i].unique())
        value=get.get(field,'')
        if value not in choices:value=''
        if value:
            selected[field]=value
            df=df[df[i]==value]
        controls.append((name,field,value,choices))
    for field,default in [('start',periods[0]),('end',periods[-1])]:
        selected[field]=get.get(field) if get.get(field) in periods else default
    idx=get.get('measure','0')
    idx=int(idx) if idx in [str(x) for x in range(len(metrics))] else 0
    selected['measure']=idx
    money=k!='instacart'
    def fmt(x,j):
        return f'{x/100:,.2f}' if money and j==0 else f'{x:,}'
    raw=df
    df=df[df[0].between(selected['start'],selected['end'])]
    values=[int(x) for x in df.iloc[:,4:].sum()]
    series=dict(df.groupby(0)[4+idx].sum().items())
    peak=max([abs(x) for x in series.values()]+[1])
    trend=[(key,fmt(int(v),idx),round(100*abs(v)/peak,3),int(v)) for key,v in series.items()]
    ranks=[]
    for i in range(1,4):
        group=df.groupby(i)[4+idx].sum().sort_values(ascending=False)
        total=values[idx]
        items=[(label,fmt(int(v),idx),f'{100*v/total:.1f}%' if total>0 else '—',int(v)) for label,v in group.items()]
        ranks.append((dims[i],items[:8],items[-3:][::-1] if len(items)>8 else []))
    cards=[(a,fmt(values[i],i)) for i,a in enumerate(metrics)]
    ratios=[(name,f'{100*values[num]/values[den]:.2f}%' if values[den] else '—',values[num],values[den]) for name,num,den in rates]
    flags=[]
    if trend:
        top=max(trend,key=lambda r:r[-1])
        flags.append(f'Highest {metrics[idx].lower()} in the selected range occurred at {top[0]} ({top[1]}).')
        if dims[0]=='Month':
            latest=trend[-1][0]
            baseline=raw.groupby(0)[4+idx].sum()
            for offset,desc in [(1,'prior month'),(12,'same month last year')]:
                cmp=str(pd.Period(latest,freq='M')-offset)
                if baseline.get(cmp,0)>0:
                    flags.append(f'{latest} vs {desc} ({cmp}) · {(trend[-1][-1]/baseline[cmp]-1)*100:+.1f}%')
    if dims[0]!='Hour' and len(trend)>3:
        from statistics import median
        alerts=[]
        for j in range(3,len(trend)):
            base=median(x[-1] for x in trend[max(0,j-6):j])
            if base>0 and abs(trend[j][-1]-base)>base*.35:alerts.append(trend[j][0])
        if alerts:flags.append("Review "+", ".join(alerts[:5])+" · more than 35% from the previous 3–6 observed periods’ median. Check partial periods and seasonality.")
    audit=[cards[i] for i in checks]
    if k=='olist':
        audit.extend([('Late deliveries',fmt(values[2]-values[3],1)),('Low review scores',fmt(values[6],1))])
    if k=='instacart':audit=[('Unreconciled product lines',fmt(abs(values[0]-values[1]-values[2]),1))]
    snapshot=dict(title=SOURCES[k][0],credit=SOURCES[k][1],url=source_url(k),key=k,
      period=dims[0],start=selected['start'],end=selected['end'],metric=metrics[idx],
      filters=' · '.join(a+' = '+c for a,b,c,_ in controls if c) or 'All segments',
      cards=cards,ratios=ratios,flags=flags,audit=audit,ranks=ranks,trend=trend,note=note,
      hash=meta['hash'],coverage=meta['audit'],query=urlencode(dict(source=k,**selected)))
    return snapshot,dict(controls=controls,periods=periods,measures=metrics,idx=idx),df,dims,metrics

def safe(x):
    return "'"+x if isinstance(x,str) and x.lstrip().startswith(('=','+','-','@')) else x

def export(s,kind):
    table=[['RetailIQ',s['title']],['Source',s['url']],['Credit',s['credit']],['Filters',s['filters']],['Range',s['start'],s['end']],['Definition',s['note']],['Archive SHA-256',s['hash']],[],['Measures','Value'],*s['cards'],[],['Rate','Value','Numerator','Denominator'],*s['ratios'],[],['Checks','Count'],*s['audit'],[],[s['period'],s['metric']]]
    def amount(x):return x/100 if '(' in s['metric'] else x
    table.extend([k,amount(x)] for k,_,_,x in s['trend'])
    for dim,high,low in s['ranks']:
        for label,part in [('Top',high),('Bottom',low)]:
            if part:
                table.append([dim+' · '+label,s['metric'],'Share'])
                table.extend([safe(k),amount(v),p] for k,_,p,v in part)
    b=io.BytesIO()
    if kind=='pptx':
        from pptx import Presentation
        from pptx.util import Inches,Pt
        from pptx.dml.color import RGBColor
        from pptx.chart.data import CategoryChartData
        from pptx.enum.chart import XL_CHART_TYPE
        deck=Presentation()
        deck.slide_width=Inches(13.33)
        def label(slide,text,x,y,w,h,size,color='102B41',bold=False):
            frame=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)).text_frame
            frame.word_wrap=True
            p=frame.paragraphs[0]
            p.text=str(text)
            p.font.size=Pt(size)
            p.font.color.rgb=RGBColor.from_string(color)
            p.font.bold=bold
        def page(title):
            slide=deck.slides.add_slide(deck.slide_layouts[6])
            label(slide,'RETAILIQ     /     HISTORICAL DATA      •      '+s['title'],.55,.18,12,.32,12,'087865',True)
            label(slide,title,.55,.57,12,.55,28,'102B41',True)
            label(slide,s['start']+' – '+s['end']+'   ·   '+s['filters'],.55,1.2,12.1,.55,13)
            label(slide,s['credit']+'   •   '+s['url'],.55,6.86,12.2,.54,10,'476375')
            return slide
        slide=page('Performance summary')
        for j,(key,v) in enumerate(s['cards'][:4]):
            label(slide,key,.55+3.1*j,2,3,.5,14)
            label(slide,v,.55+3.1*j,2.55,3,.6,21,'087865',True)
        for j,(key,v,a,denom) in enumerate(s['ratios']):
            label(slide,f'{key}    {v}    ({a:,} / {denom:,})',.55,3.5+j*.52,12,.45,16)
        label(slide,s['note'],.55,5.35,12,1.3,14,'476375')
        if s['trend']:
            slide=page(s['metric']+' by '+s['period'].lower())
            chart=CategoryChartData()
            chart.categories=[x[0] for x in s['trend']]
            chart.add_series(s['metric'],[amount(x[3]) for x in s['trend']])
            obj=slide.shapes.add_chart(XL_CHART_TYPE.LINE,Inches(.6),Inches(1.9),Inches(12),Inches(3.5),chart).chart
            obj.category_axis.tick_labels.font.size=Pt(9)
            obj.value_axis.tick_labels.font.size=Pt(10)
            label(slide,'  '.join(s['flags']),.55,5.65,12,1.1,13)
        slide=page('Quality checks and exceptions')
        for j,(key,v) in enumerate(s['audit']):
            label(slide,key,.55,1.95+.64*j,7,.55,16)
            label(slide,v,8,1.95+.64*j,4,.55,18,'087865',True)
        label(slide,'Counts are observations to investigate. Missing values, credits and returns may be legitimate.',.55,6,12,.7,13)
        deck.save(b)
        mime='application/vnd.openxmlformats-officedocument.presentationml.presentation'
    elif kind=='xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font,PatternFill,Alignment
        w=Workbook()
        sh=w.active
        sh.title='Historical report'
        for row in table:
            sh.append([safe(x) for x in row])
            if row and (row[0] in ['RetailIQ','Measures','Checks','Rate',s['period']] or ' · Top' in str(row[0]) or ' · Bottom' in str(row[0])):
                for cell in sh[sh.max_row]:
                    cell.font=Font(bold=True,color='FFFFFF')
                    cell.fill=PatternFill('solid',fgColor='126858')
        for i,width in zip('ABCD',[48,65,22,20]):sh.column_dimensions[i].width=width
        sh.freeze_panes='B2'
        for row in sh:
            for cell in row:cell.alignment=Alignment(wrap_text=True,vertical='top')
        sh.row_dimensions[6].height=96
        w.save(b)
        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    else:
        from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
        from reportlab.lib.styles import getSampleStyleSheet
        from xml.sax.saxutils import escape
        sty=getSampleStyleSheet()
        doc=SimpleDocTemplate(b,leftMargin=36,rightMargin=36,topMargin=36,bottomMargin=36)
        story=[Paragraph(escape(s['title']),sty['Title'])]
        for row in table[1:7]:
            story.append(Paragraph(escape('   '.join(row)),sty['BodyText']))
        for flag in s['flags']:story.append(Paragraph(escape(flag),sty['BodyText']))
        story.append(Spacer(1,12))
        body=[[Paragraph(escape(str(x)),sty['BodyText']) for x in list(row)+['']*(4-len(row))] for row in table[8:] if row]
        t=Table(body,colWidths=[215,145,80,78])
        t.setStyle(TableStyle([('ROWBACKGROUNDS',(0,0),(-1,-1),['#e7f5f1','#ffffff']),('VALIGN',(0,0),(-1,-1),'TOP')]))
        story.append(t)
        doc.build(story)
        mime='application/pdf'
    r=HttpResponse(b.getvalue(),content_type=mime)
    r['Content-Disposition']=f'attachment; filename="{s["key"]}-report.{kind}"'
    return r

@never_cache
@staff_member_required(login_url='/')
def history(request):
    k=current(request) if request.GET.get('source')!='demo' else 'demo'
    if k=='demo':return redirect('/?page=Analytics')
    if k not in SOURCES:raise Http404
    rid=request.GET.get('saved','')
    kind=request.GET.get('export')
    if rid:
        if not rid.isdecimal():raise Http404
        run=get_object_or_404(ResearchRun,pk=rid)
        if kind in ('xlsx','pdf','pptx'):return export(run.snapshot,kind)
        return redirect('/history/?'+run.snapshot['query'])
    if request.method=='POST' and request.POST.get('action')=='update':
        pk=request.POST.get('run','')
        note=request.POST.get('note','').strip()
        state=request.POST.get('state')
        if not pk.isdecimal() or not note or state not in ['Open','Investigating','Resolved']:
            return HttpResponseBadRequest('Enter an action and a valid status.')
        with transaction.atomic():
            run=get_object_or_404(ResearchRun.objects.select_for_update(),pk=pk,source=k,purpose='Case')
            run.status=state
            run.history.append(dict(actor=request.user.username,at=timezone.localtime().strftime('%d %b %Y %H:%M IST'),state=state,note=note[:2000]))
            run.save()
        return redirect('/history/?'+run.snapshot['query']+'#records')
    s,context,df,dims,metrics=stats(k,request.GET)
    if s['trend']:
        base, _ = load(k,(ROOT/'cubes'/(k+'.gz')).stat().st_mtime_ns)
        totals=base[base[0].between(s['start'],s['end'])].iloc[:,4:].sum().tolist()
        comparisons=[]
        for (label,num,den),(_,rate,a,b) in zip(CONFIG[k][2],s['ratios']):
            if b and totals[den]:
                ref=100*totals[num]/totals[den]
                comparisons.append((label,rate,f'{ref:.2f}%',f'{100*a/b-ref:+.2f} pp',a,b))
        context['comparison']=comparisons
        s['benchmark']=comparisons
        if request.method=='POST' and request.POST.get('action')=='brief':
            from .brief import draft
            facts={key:s[key] for key in ('title','filters','start','end','cards','note')}
            lines=[f"{name} — {rate} ({a:,} of {b:,}) vs {ref} overall ({delta})." for name,rate,ref,delta,a,b in comparisons]
            facts['same_period']=lines
            return draft(facts, s['title']+' · '+s['filters']+' · '+s['start']+' to '+s['end']+'\n'+'\n'.join(lines or s['flags'][:1])+'\nCheck sample size and period coverage before drawing conclusions.')
    if request.method=='POST':
        action=request.POST.get('action')
        if not s['trend'] or action not in ('Case','Audit','Report'):return HttpResponseBadRequest('Choose a non-empty selection.')
        subject=request.POST.get('subject','').strip()[:160]
        if action=='Case' and not subject:return HttpResponseBadRequest('Enter a question.')
        run=ResearchRun.objects.create(source=k,author=request.user.username,snapshot=s,purpose=action,
          subject=subject or s['metric'],status='Open' if action=='Case' else 'Saved')
        return redirect('/history/?'+s['query']+'#records')
    if kind in ('xlsx','pdf','pptx'):return export(s,kind)
    if kind=='csv':
        r=HttpResponse(content_type='text/csv; charset=utf-8')
        r['Content-Disposition']=f'attachment; filename="{k}-filtered.csv"'
        r.write('\ufeff')
        out=csv.writer(r)
        out.writerow(dims+metrics)
        for row in df.itertuples(index=False,name=None):
            row=list(row)
            if k!='instacart':row[4]=f'{row[4]/100:.2f}'
            out.writerow(map(safe,row))
        return r
    runs=ResearchRun.objects.filter(source=k).order_by('-id')
    return render(request,'history.html',dict(context,s=s,page='History',c=Client.objects.first(),
        sources=[(a,b[0]) for a,b in SOURCES.items()],records=runs,active=runs.filter(purpose='Case').exclude(status='Resolved').count()))
