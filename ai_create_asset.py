# ai_create_asset.py (исправленная версия)
import os
import django
import json
import uuid

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cor.settings")
django.setup()

from assets.models import Asset
from users.models import User  # ← исправлено: users.User вместо django User
import ollama


def generate_asset_with_ai(name, description, theme="gothic cemetery"):
    """Генерирует ассет через AI"""

    prompt = f"""
Ты создаёшь 3D-ассет для игры в формате JSON.
Название ассета: "{name}"
Описание: "{description}"
Тема: {theme}

Создай JSON ассета в формате:
{{
    "name": "{name}",
    "description": "{description}",
    "tags": ["тег1", "тег2", "тег3"],
    "data": {{
        "children": [
            {{
                "name": "часть_1",
                "geometry": "BoxGeometry|SphereGeometry|CylinderGeometry",
                "color": "#HEX",
                "position": [x, y, z],
                "rotation": [rx, ry, rz],
                "scale": [sx, sy, sz],
                "roughness": 0.5,
                "metalness": 0.1
            }}
        ]
    }}
}}

Создай ассет из 5-15 примитивов, который выглядит как {theme}.
Верни ТОЛЬКО JSON, без пояснений.
"""

    print(f"🤖 Генерирую ассет '{name}'...")

    response = ollama.generate(
        model="qwen2.5:14b", prompt=prompt, options={"temperature": 0.7}
    )

    text = response["response"].strip()

    # Извлекаем JSON
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    return json.loads(text)


def create_asset_from_ai(name, description, user_email=None, theme="gothic cemetery"):
    """Создаёт ассет в базе данных"""

    # Получаем пользователя
    user = None
    if user_email:
        try:
            user = User.objects.get(email=user_email)  # ← теперь работает
        except User.DoesNotExist:
            print(f"⚠️ Пользователь {user_email} не найден, создаём без владельца")

    # Генерируем содержимое
    asset_data = generate_asset_with_ai(name, description, theme)

    # Создаём ассет
    asset = Asset.objects.create(
        id=uuid.uuid4(),
        name=asset_data.get("name", name),
        description=asset_data.get("description", description),
        data=asset_data.get("data", {"children": []}),
        tags=asset_data.get("tags", [theme]),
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


# Простая функция для быстрого теста без ввода
def quick_create_asset(theme="grave"):
    """Быстрое создание ассета без вопросов"""
    themes = {
        "grave": (
            "Кладбищенское надгробие",
            "Старое надгробие с крестом и мхом",
            "каменное надгробие с крестом",
        ),
        "tree": (
            "Мёртвое дерево",
            "Сухое дерево с кривыми ветвями",
            "мёртвое дерево с корнями",
        ),
        "angel": (
            "Статуя ангела",
            "Мраморный ангел на постаменте",
            "статуя ангела скорби",
        ),
        "candle": (
            "Старинный подсвечник",
            "Кованый подсвечник со свечой",
            "подсвечник со свечой",
        ),
        "gate": (
            "Кованые ворота",
            "Готические кованые ворота с орнаментом",
            "кованые ворота",
        ),
        "tomb": (
            "Семейный склеп",
            "Каменный склеп с колоннами и крестом",
            "склеп с колоннами",
        ),
    }

    name, description, theme_desc = themes.get(theme, themes["grave"])

    return create_asset_from_ai(
        name=name,
        description=description,
        user_email=None,  # создаём без владельца
        theme=theme_desc,
    )


if __name__ == "__main__":
    import sys

    print("🎨 Создание ассета через AI")
    print("1 - Быстрое создание (надгробие)")
    print("2 - Ангел")
    print("3 - Кованые ворота")
    print("4 - Склеп")
    print("5 - Своя тема")

    choice = input("\nВыбери (1-5): ").strip()

    if choice == "1":
        quick_create_asset("grave")
    elif choice == "2":
        quick_create_asset("angel")
    elif choice == "3":
        quick_create_asset("gate")
    elif choice == "4":
        quick_create_asset("tomb")
    else:
        theme_key = input("Тема (grave/tree/angel/candle/gate/tomb): ").strip()
        quick_create_asset(theme_key)
