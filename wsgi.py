"""Ponto de entrada de produção.

Linux/macOS:  gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
Windows:      waitress-serve --port=8000 wsgi:app
"""
from app import create_app

app = create_app()
