# ai_fill_chunk.py
import os
import django
import json

# Настройка Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "cor.settings")
django.setup()

from scenes.models import Chunk, WorldObject, World
import ollama


def generate_objects_for_chunk(chunk):
    """Генерирует объекты для чанка через AI"""

    # Формируем запрос к нейросети
    prompt = f"""
Ты генератор 3D-объектов для игры. Чанк имеет координаты: Q={chunk.grid_q}, R={chunk.grid_r}, Y={chunk.grid_y}.

Создай 5-10 объектов для кладбищенского/готического чанка. Объекты должны быть подходящими для темы "кладбище, некрополь, готика".

Верни ТОЛЬКО JSON массив объектов. Формат каждого объекта:
{{
    "name": "название_объекта",
    "geometry": "BoxGeometry|SphereGeometry|CylinderGeometry",
    "color": "#HEX",
    "position": [x, y, z],
    "scale": [sx, sy, sz]
}}

Позиции x и z должны быть в пределах от -15 до 15.
y должен быть 0 (на земле).
Разнообразь цвета и размеры.

Примеры объектов:
- Надгробие: {{"name": "tombstone", "geometry": "BoxGeometry", "color": "#808080", "position": [2,0,3], "scale": [0.6,0.8,0.15]}}
- Крест: {{"name": "cross", "geometry": "CylinderGeometry", "color": "#4a4a4a", "position": [-3,0,1], "scale": [0.08,1.2,0.08]}}
- Дерево: {{"name": "dead_tree", "geometry": "CylinderGeometry", "color": "#2a1a0a", "position": [5,0,-2], "scale": [0.2,1.5,0.2]}}

Создай разнообразные объекты, подходящие для кладбища.
"""

    print(
        f"🤖 Запрашиваю AI для чанка ({chunk.grid_q}, {chunk.grid_r}, {chunk.grid_y})..."
    )

    try:
        response = ollama.generate(
            model="qwen2.5:14b",
            prompt=prompt,
            options={"temperature": 0.8},  # повышаем креативность
        )

        # Пробуем распарсить JSON
        text = response["response"].strip()

        # Ищем JSON в ответе (может быть обёрнут в ```json ... ```)
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0]
        elif "```" in text:
            text = text.split("```")[1].split("```")[0]

        objects = json.loads(text)

        # Если вернулся не список, а объект с полем objects
        if isinstance(objects, dict) and "objects" in objects:
            objects = objects["objects"]

        return objects
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        print(f"Ответ AI: {response['response'][:200]}...")
        return []


def fill_chunk(chunk_id):
    """Заполняет чанк объектами"""

    # Получаем чанк
    try:
        chunk = Chunk.objects.get(id=chunk_id)
    except Chunk.DoesNotExist:
        print(f"❌ Чанк {chunk_id} не найден")
        return

    print(f"📦 Чанк: ({chunk.grid_q}, {chunk.grid_r}, {chunk.grid_y})")
    print(f"🌍 Мир: {chunk.world.name if chunk.world else 'Нет мира'}")

    # Генерируем объекты
    objects = generate_objects_for_chunk(chunk)

    if not objects:
        print("❌ Не удалось сгенерировать объекты")
        return

    print(f"✅ Сгенерировано {len(objects)} объектов")

    # Сохраняем объекты
    created = 0
    for obj_data in objects:
        try:
            # Проверяем обязательные поля
            name = obj_data.get("name", "ai_object")
            geometry = obj_data.get("geometry", "BoxGeometry")
            color = obj_data.get("color", "#808080")
            pos = obj_data.get("position", [0, 0, 0])
            scale = obj_data.get("scale", [1, 1, 1])

            # Создаём объект
            world_obj = WorldObject.objects.create(
                world=chunk.world,
                chunk_q=chunk.grid_q,
                chunk_r=chunk.grid_r,
                chunk_y=chunk.grid_y,
                name=name,
                object_type="mesh",
                position_x=float(pos[0]),
                position_y=float(pos[1]),
                position_z=float(pos[2]),
                scale_x=float(scale[0]),
                scale_y=float(scale[1]),
                scale_z=float(scale[2]),
                properties={
                    "geometry": geometry,
                    "color": color,
                    "ai_generated": True,
                    "chunk_coords": {
                        "q": chunk.grid_q,
                        "r": chunk.grid_r,
                        "y": chunk.grid_y,
                    },
                },
            )
            created += 1
            print(f"   ✅ {name} на ({pos[0]}, {pos[1]}, {pos[2]})")
        except Exception as e:
            print(f"   ❌ Ошибка создания объекта: {e}")

    # Обновляем статус чанка
    chunk.chunk_type = "full"
    chunk.save(update_fields=["chunk_type"])

    print(f"\n🎉 Готово! Создано {created} объектов в чанке")
    return created


if __name__ == "__main__":
    import sys

    # ID чанка из ссылки
    chunk_id = "a9603ca8-e393-4299-9633-77700b9fe424"

    if len(sys.argv) > 1:
        chunk_id = sys.argv[1]

    print(f"🚀 Запуск заполнения чанка {chunk_id}...")
    fill_chunk(chunk_id)
