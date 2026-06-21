"""
WSGI config for Quantum Secure Email Client Application.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Email.settings')

application = get_wsgi_application()