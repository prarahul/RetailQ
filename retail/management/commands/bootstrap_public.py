"""Prepare only a fresh synthetic hosted database."""
import os
import secrets
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import BaseCommand, CommandError, call_command
from django.db import transaction
from retail.models import Client, EmailControl

class Command(BaseCommand):
    @transaction.atomic
    def handle(self, *args, **options):
        if os.getenv('RETAILIQ_PUBLIC') != '1':
            raise CommandError('Public bootstrap is only for the hosted demonstration.')
        if Client.objects.exists():
            self.stdout.write('Existing demonstration retained.')
            return
        if User.objects.exists():
            raise CommandError('Expected a new empty account database.')
        password = os.getenv('PUBLIC_ANALYST_PASSWORD','')
        try:
            if len(password)<16:
                raise ValidationError('Password must be at least 16 characters.')
            validate_password(password,User(username='analyst'))
        except ValidationError:
            raise CommandError('Choose a strong, unique PUBLIC_ANALYST_PASSWORD of at least 16 characters.') from None
        # seed requires DEMO_PASSWORD. Only the analyst receives the operator's chosen password.
        previous = os.environ.get('DEMO_PASSWORD')
        os.environ['DEMO_PASSWORD'] = secrets.token_urlsafe(40)
        try:
            call_command('seed')
            call_command('phase1')
        finally:
            if previous is None:
                os.environ.pop('DEMO_PASSWORD',None)
            else:
                os.environ['DEMO_PASSWORD']=previous
        user=User.objects.get(username='analyst')
        user.set_password(password)
        user.save(update_fields=['password'])
        for client in Client.objects.select_related('login'):
            client.login.set_unusable_password()
            client.login.save(update_fields=['password'])
        EmailControl.objects.update_or_create(pk=1,defaults={'enabled':False})
        self.stdout.write('New demonstration initialized. Customer logins require individually configured passwords.')
