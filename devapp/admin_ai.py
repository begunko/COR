# devapp/admin_ai.py
from django.contrib import admin
from django.urls import path
from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
import json
import ollama

MODEL = "qwen2.5-coder:1.5b"


@csrf_exempt
def generate_primitive(request):
    """Генерирует JSON для примитива"""
    if request.method == "POST":
        data = json.loads(request.body)
        prompt = data.get("prompt", "")

        full_prompt = f"""Создай JSON для 3D-примитива.
Запрос: {prompt}
Верни ТОЛЬКО JSON в формате:
{{"geometry": "BoxGeometry|SphereGeometry|CylinderGeometry", "color": "#HEX", "scale": [x, y, z]}}
"""
        response = ollama.generate(model=MODEL, prompt=full_prompt)

        # Извлечь JSON
        text = response["response"]
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        return JsonResponse(json.loads(text))

    return JsonResponse({"error": "POST required"}, status=405)


def ai_generator_page(request):
    """Страница генератора в админке"""
    return render(request, "admin/ai_generator.html")


# Регистрируем URL в админке (добавь в корневые urls.py)
