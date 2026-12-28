"""Strict hosted PostgreSQL configuration, without exposing connection secrets."""
from urllib.parse import urlsplit, unquote, parse_qs

def database(url):
    try:
        value=urlsplit(url)
        if value.scheme not in ('postgres','postgresql') or not (value.hostname and value.username and value.password and value.path.strip('/')):
            raise ValueError
        config={
            'ENGINE':'django.db.backends.postgresql',
            'NAME':unquote(value.path.lstrip('/')),
            'USER':unquote(value.username),
            'PASSWORD':unquote(value.password),
            'HOST':value.hostname,
            'PORT':str(value.port or 5432),
            'OPTIONS':{'sslmode':'require','connect_timeout':15},
            'CONN_MAX_AGE':0,
        }
        binding=parse_qs(value.query).get('channel_binding',['prefer'])[0]
        if binding in ('require','prefer'):
            config['OPTIONS']['channel_binding']=binding
        return config
    except (TypeError, ValueError, AttributeError):
        raise ValueError('Provide a valid hosted PostgreSQL connection URL.') from None
