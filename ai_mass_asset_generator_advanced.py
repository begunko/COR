#!/usr/bin/env python
# ai_mass_asset_generator_advanced.py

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

# ===== НАСТРОЙКИ СЛОЖНОСТИ =====
COMPLEXITY_SETTINGS = {
    "low": {
        "name": "Простой",
        "min_primitives": 5,
        "max_primitives": 12,
        "temperature": 0.6,
        "time_minutes": 2,
    },
    "medium": {
        "name": "Средний",
        "min_primitives": 12,
        "max_primitives": 25,
        "temperature": 0.7,
        "time_minutes": 3,
    },
    "high": {
        "name": "Сложный",
        "min_primitives": 25,
        "max_primitives": 50,
        "temperature": 0.8,
        "time_minutes": 5,
    },
    "epic": {
        "name": "Эпический",
        "min_primitives": 50,
        "max_primitives": 100,
        "temperature": 0.9,
        "time_minutes": 8,
    },
    "insane": {
        "name": "Безумный",
        "min_primitives": 100,
        "max_primitives": 200,
        "temperature": 1.0,
        "time_minutes": 15,
    },
}

# Эпичные темы
EPIC_THEMES = [
    "Готический собор с горгульями и шпилями",
    "Королевская усыпальница с мраморными саркофагами",
    "Алтарь древних богов с жертвенным камнем",
    "Портал в измерение мёртвых",
    "Лабиринт с черепами и светильниками",
    "Тронный зал короля-лича",
    "Башня некроманта с книгами и зельями",
    "Катакомбы с нишами и костницами",
    "Висячий сад с плакучими ивами",
    "Мавзолей семьи с витражами",
]


def extract_json(text):
    """Надёжное извлечение JSON"""
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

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


def generate_epic_asset(theme, complexity):
    """Генерирует эпический ассет с кучей примитивов"""

    settings = COMPLEXITY_SETTINGS[complexity]
    target_min = settings["min_primitives"]
    target_max = settings["max_primitives"]

    print(f"🎨 Генерирую {settings['name']} ассет")
    print(f"   Цель: {target_min}-{target_max} примитивов")

    prompt = f"""
Ты мастер 3D-моделирования экстра-класса. Создай ОЧЕНЬ ДЕТАЛИЗИРОВАННЫЙ ассет.

Тема: {theme}
Сложность: {settings['name'].upper()} УРОВЕНЬ
Цель: создать {target_min}-{target_max} примитивов (ОЧЕНЬ ВАЖНО!)

ТРЕБОВАНИЯ К КАЧЕСТВУ:
- МНОГО мелких деталей (шипы, цепи, свечи, черепа, статуэтки)
- Разные материалы: камень (roughness 0.7, metalness 0.1), металл (0.3, 0.8), дерево (0.8, 0)
- Эффекты: паутина (opacity 0.3), туман, свечение (emissive)
- Сложные формы: арки, колонны, своды, лестницы
- Добавь 5-10 декоративных элементов

ИСПОЛЬЗУЙ ЭТИ ГЕОМЕТРИИ:
- BoxGeometry — стены, блоки
- CylinderGeometry — колонны, башни
- SphereGeometry — купола, украшения
- TorusGeometry — арки, кольца
- TorusKnotGeometry — сложные узоры
- ConeGeometry — шпили, пирамиды

ЧЕМ БОЛЬШЕ ПРИМИТИВОВ, ТЕМ ЛУЧШЕ! Стремись к максимальной детализации.

Пример структуры ответа (НО СОЗДАЙ СВОЙ УНИКАЛЬНЫЙ!):
{{
    "name": "{theme[:40]}",
    "description": "Эпический {settings['name'].lower()} ассет в готическом стиле",
    "tags": ["эпический", "готика", "детализированный"],
    "data": {{
        "children": [
            {{"name": "основание_1", "geometry": "BoxGeometry", "color": "#3a3a3a", "position": [0,0,0], "scale": [3,0.2,3]}},
            {{"name": "колонна_1", "geometry": "CylinderGeometry", "color": "#555", "position": [-1.2,1.5,-1.2], "scale": [0.15,2.5,0.15]}},
            {{"name": "арка_1", "geometry": "TorusGeometry", "color": "#444", "position": [0,2,0], "rotation": [1.57,0,0], "scale": [1.2,0.08,0.5]}},
            ... (и так далее до {target_max} элементов)
        ]
    }}
}}

Верни ТОЛЬКО JSON. НЕ ЭКОНОМЬ НА ДЕТАЛЯХ!
"""

    try:
        response = ollama.generate(
            model="qwen2.5:14b",
            prompt=prompt,
            options={
                "temperature": settings["temperature"],
                "num_predict": 8000,  # Больше токенов для сложных ассетов
                "num_ctx": 8192,
            },
        )

        text = response["response"].strip()
        json_text = extract_json(text)
        data = json.loads(json_text)

        children_count = len(data.get("data", {}).get("children", []))
        print(f"   ✅ Создано {children_count} примитивов из {target_max} целевых")

        # Оценка качества
        if children_count >= target_min:
            print(f"   🌟 Достигнут целевой уровень!")
        else:
            print(f"   ⚠️ Маловато, но принято")

        return data

    except Exception as e:
        print(f"   ❌ Ошибка: {e}")
        return None


def create_asset_from_ai(theme, complexity, index):
    """Создаёт ассет"""

    settings = COMPLEXITY_SETTINGS[complexity]

    asset_data = generate_epic_asset(theme, complexity)

    if not asset_data:
        return None

    asset = Asset.objects.create(
        id=uuid.uuid4(),
        name=asset_data.get("name", theme[:50]),
        description=asset_data.get(
            "description", f'{settings["name"]} ассет темы {theme}'
        ),
        data=asset_data.get("data", {"children": []}),
        tags=asset_data.get("tags", [settings["name"], "ai-generated", "complex"]),
        created_by=None,
        is_active=True,
    )

    children_count = len(asset.data.get("children", []))
    print(f"   💾 Сохранён: {asset.name[:50]}... ({children_count} элементов)")
    print(f"   🔗 http://192.168.1.41:8001/editor/asset/{asset.id}/")

    return asset


def mass_generate_assets(count=10, complexity="high", delay=60):
    """Массовая генерация"""

    settings = COMPLEXITY_SETTINGS[complexity]
    estimated_time = count * settings["time_minutes"]

    print("=" * 70)
    print("🏰 MASSIVE AI EPIC ASSET GENERATOR")
    print(f"   ⏰ Время запуска: {datetime.now().strftime('%H:%M:%S')}")
    print(f"   📦 Сложность: {settings['name']}")
    print(
        f"   🎯 Примитивов: {settings['min_primitives']}-{settings['max_primitives']}"
    )
    print(f"   🔢 Количество: {count} ассетов")
    print(f"   ⏱️ Примерное время: {estimated_time} минут")
    print(f"   ⏸️ Пауза между: {delay} секунд")
    print("=" * 70)

    created = 0
    failed = 0

    for i in range(count):
        print(f"\n[{i+1}/{count}] " + "=" * 60)

        theme = random.choice(EPIC_THEMES)

        start_time = time.time()
        asset = create_asset_from_ai(theme, complexity, i + 1)

        elapsed = time.time() - start_time
        print(f"   ⏱️ Время: {elapsed:.1f} сек")

        if asset:
            created += 1
        else:
            failed += 1

        # Прогресс
        print(f"\n📊 Прогресс: ✅{created} ❌{failed}")

        # Пауза
        if i < count - 1:
            mins = delay // 60
            secs = delay % 60
            print(f"💤 Пауза {mins}м {secs}с...")
            time.sleep(delay)

    print("\n" + "=" * 70)
    print("🎉 ГЕНЕРАЦИЯ ЗАВЕРШЕНА!")
    print(f"   ✅ Создано: {created}")
    print(f"   ❌ Ошибок: {failed}")
    print(f"   ⏰ Время окончания: {datetime.now().strftime('%H:%M:%S')}")
    print("=" * 70)


if __name__ == "__main__":
    print("🏰 ВЫБОР СЛОЖНОСТИ:")
    print("1 - Простой (5-12 элементов)")
    print("2 - Средний (12-25 элементов)")
    print("3 - Сложный (25-50 элементов)")
    print("4 - Эпический (50-100 элементов)")
    print("5 - БЕЗУМНЫЙ (100-200 элементов) — ОСТОРОЖНО!")

    choice = input("\nВыбери (1-5): ").strip()

    complexity_map = {
        "1": "low",
        "2": "medium",
        "3": "high",
        "4": "epic",
        "5": "insane",
    }

    complexity = complexity_map.get(choice, "high")
    settings = COMPLEXITY_SETTINGS[complexity]

    if complexity == "insane":
        print("\n⚠️ ВНИМАНИЕ! Безумный уровень:")
        print("   - Каждый ассет будет создаваться 10-15 минут")
        print("   - Может сильно нагрузить систему")
        confirm = input("   Продолжить? (y/n): ")
        if confirm.lower() != "y":
            print("Отменено")
            exit()

    count = input(f"\nСколько ассетов создать? (рекомендуется 5-20): ").strip()
    count = int(count) if count.isdigit() else 10

    delay = input(
        f"Пауза между ассетами (сек, по умолч. {60 if complexity == 'insane' else 30}): "
    ).strip()
    delay = int(delay) if delay.isdigit() else (60 if complexity == "insane" else 30)

    mass_generate_assets(count=count, complexity=complexity, delay=delay)
