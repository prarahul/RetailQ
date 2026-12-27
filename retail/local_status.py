import json,os
from django.contrib.admin.views.decorators import staff_member_required
from django.http import Http404,FileResponse
from django.conf import settings
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from .models import Client

@never_cache
@staff_member_required(login_url='/')
def integrations(request):
    if os.getenv('RETAILIQ_LOCAL')!='1':raise Http404
    root=settings.BASE_DIR
    if request.GET.get('sample')=='1':
        sample=root/'LocalInbox/test.eml'
        if not sample.is_file():raise Http404
        return FileResponse(sample.open('rb'),as_attachment=True,filename='RetailIQ-test.eml')
    status=root/'local-status.json'
    checks=json.loads(status.read_text(encoding='utf8')) if status.exists() else {}
    return render(request,'local_status.html',dict(page='Integrations',checks=checks,c=Client.objects.first(),sample=(root/'LocalInbox/test.eml').exists()))
