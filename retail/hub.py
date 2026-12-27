from .selection import current
from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse,Http404
from .real import SOURCES,ROOT,source_url
from .models import Client
import csv,json

@staff_member_required
def hub(request):
    key=current(request)
    if key not in SOURCES:raise Http404
    sources=[]
    for k,(title,author,_) in SOURCES.items():
        d=json.loads((ROOT/(k+'.json')).read_text())
        sources.append(dict(key=k,title=title,credit=author,url=source_url(k),raw=(ROOT/'raw'/(k+'.zip')).is_file(),**d))
    data=next(x for x in sources if x['key']==key)
    if request.GET.get('export'):
        response=HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition']='attachment; filename="retailiq-'+key+'.csv"'
        response.write('\ufeff')
        out=csv.writer(response)
        out.writerow(['Source','Series','Label','Value','Unit','Attribution','Source URL'])
        for series,title in [('trend','period'),('rank','dimension')]:
            for label,v in data[series]:
                if label.lstrip().startswith(('=','+','-','@')):label="'"+label
                out.writerow([data['title'],data[title],label,v,data['unit'],data['credit'],data['url']])
        return response
    data["kpis"]={k:format(v,",") if isinstance(v,int) else v for k,v in data["kpis"].items()}
    for series in ('trend','rank'):
        peak=max(abs(v) for _,v in data[series]) or 1
        data[series]=[(x,format(v,',.2f' if isinstance(v,float) else ','),round(abs(v)*100/peak,2)) for x,v in data[series]]
    c=Client.objects.filter(pk=request.GET.get('client')).first() if request.GET.get('client','').isdigit() else None
    return render(request,'hub.html',dict(c=c or Client.objects.first(),page='Datasets',sources=sources,d=data))
