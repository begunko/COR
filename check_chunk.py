#!/usr/bin/env python
# check_chunk.py - Просмотр объектов в чанке

import os
import sys

# Добавляем путь к проекту
sys.path.append("C:\\Dev\\COR")

# Настройка Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cor.settings")

# Инициализируем Django
import django

django.setup()

# Теперь можно импортировать модели
from scenes.models import WorldObject


def check_chunk_objects(chunk_id=None):
    """Проверяет объекты в чанке"""

    # Если ID не указан, используем твой
    if not chunk_id:
        chunk_id = "a9603ca8-e393-4299-9633-77700b9fe424"

    print(f"🔍 Проверка объектов в чанке: {chunk_id}")
    print("=" * 50)

    # Получаем все объекты с chunk_q=0, chunk_r=0, chunk_y=0
    objects = WorldObject.objects.filter(chunk_q=0, chunk_r=0, chunk_y=0)

    print(f"📊 Всего объектов в чанке: {objects.count()}")
    print()

    if objects.count() == 0:
        print("❌ Нет объектов! Нужно запустить ai_fill_chunk.py")
        return

    # Показываем каждый объект
    for i, obj in enumerate(objects, 1):
        print(f"{i}. {obj.name}")
        print(f"   ID: {obj.id}")
        print(f"   Тип: {obj.object_type}")
        print(f"   Позиция: ({obj.position_x}, {obj.position_y}, {obj.position_z})")
        print(f"   Масштаб: ({obj.scale_x}, {obj.scale_y}, {obj.scale_z})")

        # Показываем properties (важно для отладки)
        props = obj.properties
        if props:
            # Определяем geometry (может быть строкой или словарём)
            geometry = props.get("geometry", {})
            if isinstance(geometry, str):
                geom_type = geometry
            else:
                geom_type = geometry.get("type", "unknown")

            # Определяем material (может быть строкой или словарём)
            material = props.get("material", {})
            if isinstance(material, str):
                color = material
            else:
                color = material.get("color", "unknown")

            print(f"   Геометрия: {geom_type}")
            print(f"   Цвет: {color}")
            print(f"   AI сгенерирован: {props.get('ai_generated', False)}")
        print("-" * 40)


if __name__ == "__main__":
    # Можно передать ID чанка как аргумент
    chunk_id = None
    if len(sys.argv) > 1:
        chunk_id = sys.argv[1]

    check_chunk_objects(chunk_id)
