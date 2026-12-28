FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt "gunicorn>=23" "whitenoise>=6.8" && useradd -m studio && mkdir /data && chown studio /data
COPY --chown=studio . .
RUN mkdir -p /app/collected && chown studio:studio /app/collected
USER studio
RUN test -w /app/collected
CMD ["sh","-ec","test -n \"$STUDIO_HOST\" && test -n \"$SECRET_KEY\" || exit 1; python manage.py collectstatic --noinput; python manage.py migrate --noinput; if [ -n \"$DEMO_PASSWORD\" ]; then python manage.py seed && python manage.py phase1; fi; exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 1 --threads 3 --timeout 120"]
