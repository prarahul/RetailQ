from datetime import date
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied,ValidationError
from . import models as m
from .services import log

actions={'profile','goal','progress','route','internal','survey','guide'}
topics=['Data','Product','Process','Reporting']
teams=['Support','Quality','Engineering','BI','Operations']


def update(c,u,d,a):
    def val(field,n=2000,required=True):
        s=str(d.get(field,'')).strip()
        if (not s and required) or len(s)>n:
            raise ValidationError(f'Check {field} (up to {n} characters)')
        return s

    def number(field,low=1,high=2147483647):
        s=val(field,10)
        if not s.isdecimal() or not low<=int(s)<=high:
            raise ValidationError(f'Check {field}')
        return int(s)

    if a!='survey' and not u.is_staff:
        raise PermissionDenied()
    if a=='profile':
        manager=get_object_or_404(m.Employee,pk=number('manager'))
        contract=get_object_or_404(m.CustomerContract,client=c)
        contract.manager=manager
        contract.save(update_fields=['manager'])
        m.Account.objects.update_or_create(client=c,defaults=dict(contact=val('contact',150),channel=val('channel',100),region=val('region',90),requirements=val('requirements')))
        log(c,u,'Account details updated')
    elif a=='goal':
        try:
            due=date.fromisoformat(val('due',10))
        except ValueError:
            raise ValidationError('Choose a due date')
        m.Milestone.objects.create(client=c,goal=val('goal',180),owner=val('owner',90),due=due)
        log(c,u,'Business plan milestone added')
    elif a=='progress':
        item=get_object_or_404(m.Milestone,client=c,pk=number('item'))
        item.progress=number('progress',0,100)
        item.save()
        log(c,u,f'Milestone #{item.pk} · {item.progress}%')
    elif a=='guide':
        m.Guide.objects.create(client=c,title=val('title',160),procedure=val('procedure',4000),author=u.username)
    else:
        case=get_object_or_404(m.Case.objects.select_for_update(),client=c,pk=number('case'))
        if a=='survey':
            if u.is_staff or c.login_id!=u.pk:raise PermissionDenied()
            if case.status not in ['Resolved','Closed'] or m.Survey.objects.filter(case=case).exists():
                raise ValidationError('One survey is available after resolution')
            m.Survey.objects.create(case=case,score=number('score',1,5),feedback=val('feedback',1000,False))
            log(c,u,'Customer survey received',case)
        elif a=='internal':
            m.PrivateNote.objects.create(case=case,body=val('body'),author=u.username)
        else:
            if d.get('topic') not in topics or d.get('department') not in teams:
                raise ValidationError('Check topic and department')
            m.Investigation.objects.update_or_create(case=case,defaults=dict(topic=d['topic'],department=d['department'],cause=val('cause',2000,False),correction=val('correction',2000,False),prevention=val('prevention',2000,False)))
            case.owner=val('owner',80)
            case.save(update_fields=['owner'])
            m.PrivateNote.objects.create(case=case,author=u.username,body=f"Assigned to {case.owner} · {d['department']} · {d['topic']}")


def workspace(c,u):
    data=dict(surveys=list(m.Survey.objects.filter(case__client=c).values()))
    if not u.is_staff:return data
    data.update(
        profile=m.Account.objects.filter(client=c).values().first(),
        contract=m.CustomerContract.objects.filter(client=c).values('manager_id','manager__name','start','end','businessplan__objective').first(),
        schedule=m.DeliverySchedule.objects.filter(report__contract__client=c).values('report__title','deadline','frequency').first(),
        targets=list(m.BusinessKPI.objects.filter(plan__contract__client=c).values('metric','target_pct')),
        people=list(m.Employee.objects.order_by('name').values('id','name')),
        goals=list(m.Milestone.objects.filter(client=c).order_by('due').values()),
        routes=list(m.Investigation.objects.filter(case__client=c).values()),
        notes=list(m.PrivateNote.objects.filter(case__client=c).order_by('-id').values()),
        guides=list(m.Guide.objects.filter(client=c).order_by('-id').values()),
        procedures=list(m.KnowledgeBase.objects.values('name','procedure','department__name')),
        topics=topics,teams=teams)
    return data
