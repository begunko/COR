#!/usr/bin/env python
# ai_create_asset_fixed.py - Исправленная версия

import os
import sys
import json
import uuid
import re

sys.path.append("C:\\Dev\\COR")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cor.settings")

import django

django.setup()

from assets.models import Asset
from users.models import User
import ollama


def extract_json(text):
    """Надёжное извлечение JSON из текста"""
    # Убираем markdown-обёртку
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    # Ищем полный JSON объект { ... } с учётом вложенности
    brace_count = 0
    start = -1

    for i, char in enumerate(text):
        if char == "{":
            if brace_count == 0:
                start = i
            brace_count += 1
        elif char == "}":
            brace_count -= 1
            if brace_count == 0 and start != -1:
                return text[start : i + 1]

    # Если не нашли объект, ищем массив
    start = text.find("[")
    if start != -1:
        end = text.rfind("]")
        if end != -1:
            return text[start : end + 1]

    return text.strip()


def generate_asset_with_ai(name, description, theme="кладбище готика"):
    """Генерирует ассет через AI"""

    prompt = f"""
Ты создаёшь 3D-ассет для игры в жанре тёмное фэнтези/готика.
Название: "{name}"
Описание: "{description}"
Тема: {theme}

Создай JSON в ТОЧНО таком формате (замени ... на свои значения, НО сохрани структуру):
{{
    "name": "{name}",
    "description": "{description}",
    "tags": ["готика", "кладбище"],
    "data": {{
        "children": [
            {{
                "name": "основание",
                "geometry": "BoxGeometry",
                "color": "#4a4a4a",
                "position": [0, 0, 0],
                "rotation": [0, 0, 0],
                "scale": [0.8, 0.1, 0.8]
            }},
            {{
                "name": "вертикаль",
                "geometry": "BoxGeometry", 
                "color": "#5a5a5a",
                "position": [0, 0.5, 0],
                "rotation": [0, 0, 0],
                "scale": [0.2, 0.8, 0.2]
            }},
            {{
                "name": "верхушка",
                "geometry": "SphereGeometry",
                "color": "#6a6a6a",
                "position": [0, 0.95, 0],
                "rotation": [0, 0, 0],
                "scale": [0.25, 0.15, 0.25]
            }}
        ]
    }}
}}

Верни ТОЛЬКО JSON объект, начинающийся с {{ и заканчивающийся }}. Никакого текста до или после JSON.
"""

    print(f"🤖 Генерирую ассет '{name}'...")

    try:
        response = ollama.generate(
            model="qwen2.5:14b",
            prompt=prompt,
            options={
                "temperature": 0.5,  # уменьшаем креативность для стабильности
                "num_predict": 1500,
            },
        )

        text = response["response"].strip()
        print(f"📝 Ответ AI (первые 300 символов):\n{text[:300]}...")

        # Извлекаем JSON
        json_text = extract_json(text)
        print(f"🔍 Извлечён JSON (первые 200 символов):\n{json_text[:200]}...")

        # Пробуем распарсить
        data = json.loads(json_text)

        # Проверяем структуру
        if "data" not in data:
            data["data"] = {"children": []}
        if "children" not in data["data"]:
            data["data"]["children"] = []

        # Убеждаемся, что name правильный
        if data.get("name") != name:
            data["name"] = name

        # Подсчитываем детей
        children_count = len(data["data"]["children"])
        print(f"📊 В ассете {children_count} элементов")

        return data

    except json.JSONDecodeError as e:
        print(f"❌ Ошибка парсинга JSON: {e}")
        print(f"📄 Проблемный текст:\n{text[:500]}")

        # Возвращаем шаблонный ассет
        return {
            "name": name,
            "description": description,
            "tags": ["готика", "кладбище", "ai-fallback"],
            "data": {
                "children": [
                    {
                        "name": "надгробие",
                        "geometry": "BoxGeometry",
                        "color": "#5a5a5a",
                        "position": [0, 0.5, 0],
                        "rotation": [0, 0, 0],
                        "scale": [0.6, 0.8, 0.15],
                    },
                    {
                        "name": "крест",
                        "geometry": "CylinderGeometry",
                        "color": "#4a4a4a",
                        "position": [0, 1.0, 0.05],
                        "rotation": [0, 0, 0],
                        "scale": [0.08, 0.8, 0.08],
                    },
                ]
            },
        }
    except Exception as e:
        print(f"❌ Другая ошибка: {e}")
        raise


def create_asset_from_ai(name, description, user_email=None, theme="кладбище готика"):
    """Создаёт ассет в базе данных"""

    # Получаем пользователя
    user = None
    if user_email:
        try:
            user = User.objects.get(email=user_email)
        except User.DoesNotExist:
            print(f"⚠️ Пользователь {user_email} не найден")

    # Генерируем содержимое
    asset_data = generate_asset_with_ai(name, description, theme)

    # Создаём ассет
    asset = Asset.objects.create(
        id=uuid.uuid4(),
        name=asset_data.get("name", name),
        description=asset_data.get("description", description),
        data=asset_data.get("data", {"children": []}),
        tags=asset_data.get("tags", ["готика", "кладбище"]),
        created_by=user,
        is_active=True,
    )

    # Подсчитываем количество детей
    children_count = len(asset.data.get("children", []))

    print(f"\n✅ Ассет создан!")
    print(f"   ID: {asset.id}")
    print(f"   Имя: {asset.name}")
    print(f"   Элементов: {children_count}")
    print(f"   Ссылка: http://192.168.1.41:8001/editor/asset/{asset.id}/")

    return asset


# Готовые шаблоны
GRAVEYARD_ASSETS = {
    "tombstone": {
        "name": "Старое надгробие",
        "description": "Каменное надгробие с трещинами и мхом",
        "theme": "готическое надгробие, камень",
    },
    "cross": {
        "name": "Кованый крест",
        "description": "Чёрный кованый крест с ржавчиной",
        "theme": "кладбищенский кованый крест",
    },
    "angel": {
        "name": "Скорбящий ангел",
        "description": "Каменная статуя ангела на постаменте",
        "theme": "ангел на могиле, каменная статуя",
    },
    "crypt": {
        "name": "Семейный склеп",
        "description": "Небольшой каменный склеп с крестом",
        "theme": "каменный склеп, фамильная усыпальница",
    },
    "gate": {
        "name": "Кованые ворота",
        "description": "Чёрные кованые ворота с пиками",
        "theme": "кованые ворота, кладбищенские ворота",
    },
    "lantern": {
        "name": "Кладбищенский фонарь",
        "description": "Старый чугунный фонарь с тусклым светом",
        "theme": "чугунный фонарь, освещение кладбища",
    },
}


def quick_create(asset_key):
    """Быстрое создание ассета по ключу"""
    if asset_key not in GRAVEYARD_ASSETS:
        print(f"❌ Неизвестный тип: {asset_key}")
        print(f"Доступно: {', '.join(GRAVEYARD_ASSETS.keys())}")
        return

    asset_info = GRAVEYARD_ASSETS[asset_key]
    return create_asset_from_ai(
        name=asset_info["name"],
        description=asset_info["description"],
        user_email=None,
        theme=asset_info["theme"],
    )


if __name__ == "__main__":
    print("🎨 Создание кладбищенских ассетов через AI")
    print("\nДоступные типы:")
    for key, info in GRAVEYARD_ASSETS.items():
        print(f"   {key}: {info['name']}")

    print("\n1 - Надгробие")
    print("2 - Крест")
    print("3 - Ангел")
    print("4 - Склеп")
    print("5 - Ворота")
    print("6 - Фонарь")

    choice = input("\nВыбери (1-6): ").strip()

    mapping = {
        "1": "tombstone",
        "2": "cross",
        "3": "angel",
        "4": "crypt",
        "5": "gate",
        "6": "lantern",
    }

    asset_key = mapping.get(choice, "tombstone")
    quick_create(asset_key)
