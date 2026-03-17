<<<<<<< HEAD
# mini-cloud
A mini cloud computing project built on Ubuntu to demonstrate virtualization, containers, and basic cloud services.
=======
mini-cloud
===========

mini-cloud is a small Django-based project hosting + deployment MVP.

Quick start (local development)
-------------------------------

Required environment variables
- `DJANGO_SECRET_KEY` (required)
- `DJANGO_DEBUG` (optional, set to `1` to enable debug; default is `0`)
- `DJANGO_ALLOWED_HOSTS` (optional, comma-separated hostnames)

Install & run

1. Create and activate a virtualenv and install requirements (add Django and DRF):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# If you don't have requirements.txt, install:
pip install Django==5.2.9 djangorestframework
pip install djangorestframework-authtoken
```

2. Create DB and run migrations:

```bash
export DJANGO_SECRET_KEY='dev-secret-for-local'
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py createsuperuser
```

3. Create a token for a user (two options):

- Using Django admin: Log in to the admin panel and create a Token for the user.
- Using manage.py shell:

```bash
python manage.py shell -c "from django.contrib.auth import get_user_model; from rest_framework.authtoken.models import Token; u=get_user_model().objects.get(username='youruser'); print(Token.objects.get_or_create(user=u))"
```

Using the upload API
--------------------

The upload endpoint is API-only and accepts multipart `file` (ZIP) uploads.
Authentication: token-based. Include header:

```
Authorization: Token <your-token>
```

Example with `curl`:

```bash
curl -v -H "Authorization: Token <your-token>" -F "file=@/path/to/project.zip" http://localhost:8000/deployments/upload/
```

Notes & security
- Do not commit `DJANGO_SECRET_KEY` to source control.
- Always use HTTPS in production when sending tokens.
- Tokens should be treated as secrets; rotate if leaked.

Further work
- Replace token auth with a more full-featured API auth if needed (OAuth2/JWT).
- Harden file handling (size limits, virus scanning) before allowing public uploads.
>>>>>>> f2cc179 (Initial commit)
