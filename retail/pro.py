import json,re
from datetime import timedelta
from django.db.models import Count
from django.http import HttpResponse,HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render,redirect,get_object_or_404
from django.views.decorators.cache import never_cache
from django.utils import timezone
from .models import Client,Case,Dispatch,RootCauseAnalysis,Investigation,Snapshot,ResearchRun
from .delivery import message
from .history import stats,load
from .real import ROOT

@never_cache
@login_required(login_url='/')
def portal(request):
    qs=Client.objects.order_by('id')
    if not request.user.is_staff:qs=qs.filter(login=request.user)
    key=request.GET.get('client')
    c=get_object_or_404(qs,pk=int(key) if key and key.isdecimal() else qs.values_list('id',flat=True).first())
    data=dict(c=c,clients=qs,page='Portal',reports=Snapshot.objects.filter(client=c).select_related('receipt').order_by('-id')[:40])
    cases=Case.objects.filter(client=c,resolved=None).order_by('due')
    now=timezone.now()
    data.update(cases=cases,late=cases.filter(due__lt=now).count(),soon=cases.filter(due__range=(now,now+timedelta(hours=2))).count())
    if request.user.is_staff:
        out=Dispatch.objects.filter(client=c).order_by('-id')
        if request.GET.get('mail','').isdecimal():
            d=get_object_or_404(out,pk=request.GET['mail'])
            return HttpResponse(message(d,'preview@example.invalid').message().as_bytes(),content_type='message/rfc822',headers={'Content-Disposition':'attachment; filename="preview.eml"'})
        def groups(q):
            return q.exclude(cause='').values('cause').annotate(n=Count('pk')).order_by('-n','cause')[:8]
        data.update(mail=out[:20],roots=groups(Investigation.objects.filter(case__client=c)),
                    examples=groups(RootCauseAnalysis.objects.filter(ticket__client=c)),
                    actions=Investigation.objects.filter(case__client=c).exclude(cause='').select_related('case').order_by('-id')[:10])
    return render(request,'portal.html',data)

def ask(question,study):
    q=question.lower()
    if not q:return ''
    if len(q)>180:return 'Please shorten the question.'
    if 'forecast' in q:return f"Historical estimate for {study['target']} · R$ {study['forecast']} using ridge regression. See the baseline comparison below."
    if 'sentiment' in q:return ' · '.join(f'{a} {b:,}' for a,b in study['sentiment'])
    if 'review' in q and 'late' in q:return ' · '.join(f'{a} delivery · {p}% positive ({n:,} reviews)' for a,n,_,p in study['reviews'])
    state=re.search(r'\b(?:in|state|for) ([a-z]{2})\b',q)
    month=re.search(r'\b(20\d\d-\d\d)\b',q)
    filters={}
    if state:filters['f1']=state[1].upper()
    if month:filters.update(start=month[1],end=month[1])
    if 'category' in q:
        match=re.search(r'category "([^"]+)"',q)
        if not match:return 'Use double quotes, for example category "bed bath table".'
        filters['f2']=match[1]
    if 'first observed' in q:filters['f3']='First observed order'
    s,*_=stats('olist',filters)
    if not s['trend'] or any(x not in s['filters'] for k,x in filters.items() if k.startswith('f')) or (month and month[1]!=s['start']):
        return 'No matching selection. Check the state, category and month.'
    prefix=s['filters']+' · '+s['start']+' to '+s['end']+' — '
    for term,i in [('on time',0),('on-time',0),('positive',1),('repeat',2)]:
        if term in q:return prefix+' '.join(s['ratios'][i][:2])
    for term,i in [('late',-2),('payment',0),('order',1),('review',4),('cancel',9)]:
        if term in q:return prefix+' · '.join((s['audit'] if i<0 else s['cards'])[i])
    return 'Try one of the example questions.'

