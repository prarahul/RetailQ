import os
from django.http import Http404
from .real import SOURCES

def current(request):
    key=request.GET.get('source',request.session.get('dataset','olist'))
    if key not in SOURCES:raise Http404
    if request.method=='GET' and not request.GET.get('export') and request.session.get('dataset')!=key:
        request.session['dataset']=key
    return key

def menu(request):
    if not getattr(request.user,'is_staff',False):return {}
    return dict(offline_mode=os.getenv("RETAILIQ_LOCAL")=="1",dataset=request.session.get('dataset','olist'),dataset_options=[(k,v[0]) for k,v in SOURCES.items()])
