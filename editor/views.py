# editor/views.py
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import ollama


def editor_view(request, mode="world", entity_id=None):
    """Единый редактор для всех режимов."""
    context = {
        "mode": mode,
        "entity_id": str(entity_id) if entity_id else "",
    }
    return render(request, "editor/index.html", context)


# editor/views.py
from devapp.ai.prompts import get_prompt


@csrf_exempt
def ai_generate(request, entity_id, entity_type="chunk"):
    """AI-генерация объектов для любой сущности"""
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
        prompt = data.get("prompt", "")

        if not prompt:
            return JsonResponse({"error": "prompt is required"}, status=400)

        MODEL = "qwen2.5-coder:7b"  # Для сложных запросов лучше 7b
        # Для простых можно 1.5b, но пока используем 7b для всего

        # Получаем подходящий промпт
        full_prompt = get_prompt(prompt, entity_type)

        print(f"🎨 AI запрос: {prompt[:50]}...")
        print(f"📝 Используем промпт типа: {full_prompt[:100]}...")

        response = ollama.generate(model=MODEL, prompt=full_prompt)

        text = response["response"].strip()
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        result = json.loads(text)

        # Определяем тип ответа (один объект или массив)
        is_array = isinstance(result, list)

        return JsonResponse(
            {
                "status": "ok",
                "object": (
                    result if not is_array else result[0]
                ),  # первый объект для отображения
                "objects": (
                    result if is_array else [result]
                ),  # все объекты для сохранения
                "is_array": is_array,
                "count": len(result) if is_array else 1,
                "entity_id": str(entity_id),
                "entity_type": entity_type,
            }
        )

    except json.JSONDecodeError as e:
        return JsonResponse({"error": f"JSON decode error: {str(e)}"}, status=500)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


# Универсальный обработчик для разных типов
@csrf_exempt
def ai_generate_chunk(request, chunk_id):
    return ai_generate(request, chunk_id, "chunk")


@csrf_exempt
def ai_generate_asset(request, asset_id):
    return ai_generate(request, asset_id, "asset")


@csrf_exempt
def ai_generate_tool(request, tool_id):
    return ai_generate(request, tool_id, "tool")
