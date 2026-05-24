from django.urls import path
from . import admin_ai

urlpatterns = [
    path("", admin_ai.ai_generator_page, name="ai_generator"),
    path("generate/", admin_ai.generate_primitive, name="ai_generate_primitive"),
]