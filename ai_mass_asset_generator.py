#!/usr/bin/env python
# ai_mass_asset_generator.py - Генератор сложных ассетов на всю ночь

import os
import sys
import json
import uuid
import time
import random
from datetime import datetime

sys.path.append("C:\\Dev\\COR")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cor.settings")

import django

django.setup()

from assets.models import Asset
from users.models import User
import ollama

# Список эпичных тем для генерации
EPIC_THEMES = [
    # Кладбищенские
    "Монументальный готический склеп с колоннами и витражами",
    "Статуя архангела Михаила с мечом и щитом",
    "Кельтский крест со спиральными узорами",
    "Мавзолей семьи с мраморными львами",
    "Чугунная часовня с остроконечным шпилем",
    # Фэнтези
    "Древний храм с рунами и статуями",
    "Магический алтарь с кристаллами",
    "Трон из костей дракона",
    "Портал в другой мир с рунами",
    "Лесной алтарь друидов",
    # Средневековые
    "Рыцарский доспех на постаменте",
    "Средневековый колодец с цепью",
    "Кузнечная наковальня с инструментами",
    "Осадная катапульта",
    "Королевский трон из тёмного дерева",
    # Мрачные/Хоррор
    "Виселица с петлёй",
    "Алтарь жертвоприношений с черепами",
    "Заточенный в цепях скелет",
    "Гигантский паук из чёрного металла",
    "Книга заклинаний на аналое",
]

# Список стилей
STYLES = [
    "готический",
    "мрачный",
    "величественный",
    "жуткий",
    "эпический",
    "детализированный",
    "реалистичный",
    "фэнтезийный",
]


def extract_json(text):
    """Надёжное извлечение JSON"""
    # Убираем markdown
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    # Ищем полный JSON объект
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
    return text.strip()


def generate_complex_asset(theme, style):
    """Генерирует сложный ассет с 15-30 примитивами"""

    prompt = f"""
Ты мастер 3D-моделирования. Создай ОЧЕНЬ ДЕТАЛИЗИРОВАННЫЙ ассет для игры.
Тема: {theme}
Стиль: {style}

ТРЕБОВАНИЯ:
- Используй 15-30 примитивов (BoxGeometry, SphereGeometry, CylinderGeometry, TorusGeometry)
- Создай сложную композицию с мелкими деталями
- Добавь текстуры через roughness (0.2-0.9) и metalness (0-0.9)
- Цвета должны быть мрачными: #1a1a1a, #2a2a2a, #3a3a3a, #4a4a4a, #8B4513, #5a3a2a
- Добавь элементы: трещины, сколы, паутину, мох, ржавчину
- Используй разные геометрии: колонны, арки, шипы, цепи, свечи, черепа, крылья

Пример сложного ассета (часовня):
{{
    "name": "Готическая часовня",
    "description": "Мрачная часовня с остроконечными башнями",
    "tags": ["готика", "часовня", "детализированный"],
    "data": {{
        "children": [
            {{"name": "фундамент", "geometry": "BoxGeometry", "color": "#3a3a3a", "position": [0,0,0], "scale": [3,0.2,2.5]}},
            {{"name": "стены", "geometry": "BoxGeometry", "color": "#4a4a4a", "position": [0,1.5,0], "scale": [2.5,2.8,2]}},
            {{"name": "крыша_левая", "geometry": "CylinderGeometry", "color": "#2a2a2a", "position": [-0.8,3,0.8], "rotation": [0,0,0.5], "scale": [0.6,1.2,0.6]}},
            {{"name": "крыша_правая", "geometry": "CylinderGeometry", "color": "#2a2a2a", "position": [0.8,3,-0.8], "rotation": [0,0,-0.5], "scale": [0.6,1.2,0.6]}},
            {{"name": "шпиль_центр", "geometry": "CylinderGeometry", "color": "#1a1a1a", "position": [0,3.5,0], "scale": [0.15,2,0.15]}},
            {{"name": "крест", "geometry": "Group", "children": [
                {{"name": "верт", "geometry": "BoxGeometry", "color": "#666", "scale": [0.05,0.4,0.05]}},
                {{"name": "гориз", "geometry": "BoxGeometry", "color": "#666", "position": [0,0.2,0], "scale": [0.25,0.05,0.05]}}
            ], "position": [0,4.5,0]}},
            {{"name": "окно_витраж", "geometry": "BoxGeometry", "color": "#2a1a4a", "position": [0,2.5,1.1], "scale": [1,1.2,0.05], "material": {{"emissive": "#4a2a6a", "opacity": 0.5}}}},
            {{"name": "колонна_левая", "geometry": "CylinderGeometry", "color": "#555", "position": [-1.1,1.5,1.1], "scale": [0.12,2.5,0.12]}},
            {{"name": "колонна_правая", "geometry": "CylinderGeometry", "color": "#555", "position": [1.1,1.5,1.1], "scale": [0.12,2.5,0.12]}},
            {{"name": "арка", "geometry": "TorusGeometry", "color": "#444", "position": [0,2.8,1.1], "rotation": [0,0,1.57], "scale": [0.6,0.08,0.6]}},
            {{"name": "горгулья_левая", "geometry": "Group", "children": [
                {{"name": "тело", "geometry": "SphereGeometry", "color": "#333", "scale": [0.08,0.06,0.1]}},
                {{"name": "крыло", "geometry": "BoxGeometry", "color": "#333", "rotation": [0.3,0.5,0], "scale": [0.12,0.03,0.06]}}
            ], "position": [-1.2,2.8,1.2]}},
            {{"name": "свеча_левая", "geometry": "CylinderGeometry", "color": "#8B4513", "position": [-0.4,0.8,0.8], "scale": [0.05,0.2,0.05]}},
            {{"name": "свеча_свет", "geometry": "PointLight", "color": "#ffaa44", "position": [-0.4,0.9,0.8], "intensity": 0.8}},
            {{"name": "мох_угол", "geometry": "SphereGeometry", "color": "#2a4a1a", "position": [1,0.2,1], "scale": [0.15,0.05,0.1], "material": {{"roughness": 0.9}}}}
        ]
    }}
}}

Теперь создай свой уникальный ассет для "{theme}" в {style} стиле. Верни ТОЛЬКО JSON.
"""

    print(f"🎨 Генерирую: {theme}")
    print(f"   Стиль: {style}")

    try:
        response = ollama.generate(
            model="qwen2.5:14b",
            prompt=prompt,
            options={
                "temperature": 0.9,  # Высокая креативность!
                "num_predict": 3000,
            },
        )

        text = response["response"].strip()
        json_text = extract_json(text)
        data = json.loads(json_text)

        children_count = len(data.get("data", {}).get("children", []))
        print(f"   ✅ Создано {children_count} примитивов")

        return data

    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return None


def create_asset_from_ai(theme, style, index):
    """Создаёт один ассет"""

    name = f"{theme[:40]}"
    description = f"{style.capitalize()} {theme} созданный AI для некрополя COR"

    asset_data = generate_complex_asset(theme, style)

    if not asset_data:
        return None

    asset = Asset.objects.create(
        id=uuid.uuid4(),
        name=asset_data.get("name", name[:50]),
        description=asset_data.get("description", description),
        data=asset_data.get("data", {"children": []}),
        tags=asset_data.get("tags", [style, "ai-generated", "complex"]),
        created_by=None,
        is_active=True,
    )

    children_count = len(asset.data.get("children", []))
    print(f"   💾 Сохранён: {asset.name} ({children_count} элементов)")
    print(f"   🔗 http://192.168.1.41:8001/editor/asset/{asset.id}/")

    return asset


def mass_generate_assets(count=50, delay=30):
    """Массовая генерация ассетов"""

    print("=" * 60)
    print("🪦 MASSIVE AI ASSET GENERATOR")
    print(f"   Время запуска: {datetime.now().strftime('%H:%M:%S')}")
    print(f"   Будет создано: {count} ассетов")
    print(f"   Пауза между: {delay} секунд")
    print("=" * 60)

    created = 0
    failed = 0

    for i in range(count):
        print(f"\n[{i+1}/{count}] " + "=" * 50)

        # Выбираем случайную тему и стиль
        theme = random.choice(EPIC_THEMES)
        style = random.choice(STYLES)

        start_time = time.time()
        asset = create_asset_from_ai(theme, style, i + 1)

        elapsed = time.time() - start_time
        print(f"   ⏱️ Время генерации: {elapsed:.1f} сек")

        if asset:
            created += 1
        else:
            failed += 1

        # Статистика
        print(f"\n📊 Прогресс: {created} создано, {failed} ошибок")

        # Пауза перед следующим (чтобы не перегружать)
        if i < count - 1:
            print(f"💤 Пауза {delay} секунд...")
            time.sleep(delay)

    print("\n" + "=" * 60)
    print("🎉 ГЕНЕРАЦИЯ ЗАВЕРШЕНА!")
    print(f"   ✅ Создано: {created}")
    print(f"   ❌ Ошибок: {failed}")
    print(f"   ⏰ Время окончания: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 60)


if __name__ == "__main__":
    import sys

    # По умолчанию 20 ассетов на ночь (20 * 30 сек = 10 минут)
    # Можно увеличить до 100 (50 минут)
    count = 20

    if len(sys.argv) > 1:
        try:
            count = int(sys.argv[1])
        except:
            pass

    print(f"🚀 Запуск массовой генерации {count} ассетов")
    confirm = input(
        f"Создать {count} сложных ассетов? Это займёт ~{count * 35 // 60} минут (y/n): "
    )

    if confirm.lower() == "y":
        mass_generate_assets(count=count, delay=30)
    else:
        print("Отменено. Спокойной ночи!")
