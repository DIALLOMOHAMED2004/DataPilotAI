"""Routage principal, sans endpoint avant validation des sous-lots concernés."""

from django.urls import URLPattern, URLResolver

urlpatterns: list[URLPattern | URLResolver] = []
