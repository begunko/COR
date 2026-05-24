# devapp/ai/prompts.py
# Все AI промпты в одном месте

SIMPLE_GEOMETRY_PROMPT = """Ты эксперт по 3D-геометрии. Создай JSON для 3D-объекта по описанию.

Правила:
- geometry может быть: BoxGeometry, SphereGeometry, CylinderGeometry, ConeGeometry, CircleGeometry
- color: HEX формат (#RRGGBB)
- scale: [ширина, высота, глубина] для Box, [радиус, высота, радиус] для цилиндра
- Для круга (CircleGeometry) используй radius и segments

Запрос: "{prompt}"

Верни ТОЛЬКО JSON в формате:
{{"geometry": "BoxGeometry|SphereGeometry|CylinderGeometry|ConeGeometry|CircleGeometry", "color": "#HEX", "scale": [x, y, z]}}

Примеры:
- "красный куб" → {{"geometry": "BoxGeometry", "color": "#FF0000", "scale": [1,1,1]}}
- "синий цилиндр" → {{"geometry": "CylinderGeometry", "color": "#0000FF", "scale": [0.5,1,0.5]}}
- "зелёный круг" → {{"geometry": "CircleGeometry", "color": "#00FF00", "scale": [1,0.1,1]}}
- "конус" → {{"geometry": "ConeGeometry", "color": "#884400", "scale": [0.5,1,0.5]}}
"""

MULTI_GEOMETRY_PROMPT = """Ты эксперт по 3D-геометрии. Создай МАССИВ JSON-объектов по описанию.

Правила:
- Верни список объектов в формате [{{...}}, {{...}}, ...]
- Каждый объект: {{"geometry": "BoxGeometry|SphereGeometry|CylinderGeometry|ConeGeometry|CircleGeometry", "color": "#HEX", "scale": [x, y, z]}}
- Для круга используй CircleGeometry, для конуса ConeGeometry

Запрос: "{prompt}"

Верни ТОЛЬКО JSON массив.
Пример: "5 красных шаров" → [{{"geometry": "SphereGeometry", "color": "#FF0000", "scale": [0.5,0.5,0.5]}} (повторить 5 раз, но с разными позициями)
"""

COMPLEX_OBJECT_PROMPT = """Ты архитектор 3D-объектов. Создай сложный JSON-объект с несколькими частями.

Правила:
- Используй структуру с "children" для составных объектов
- Дерево: ствол (CylinderGeometry, коричневый) + крона (SphereGeometry, зелёная)
- Лестница: несколько BoxGeometry на разной высоте
- Дом: основание (Box), крыша (ConeGeometry), дверь (Box)

Запрос: "{prompt}"

Верни ТОЛЬКО JSON:
{{"geometry": "Group", "children": [{{"geometry": "...", "color": "...", "position": [x,y,z], "scale": [x,y,z]}}]}}
"""

# Маппинг сложности запроса
COMPLEXITY_MAP = {
    "single": SIMPLE_GEOMETRY_PROMPT,
    "multi": MULTI_GEOMETRY_PROMPT,
    "complex": COMPLEX_OBJECT_PROMPT,
}


def detect_complexity(prompt):
    """Определяет сложность запроса по ключевым словам"""
    prompt_lower = prompt.lower()

    # Множественные объекты
    multi_words = [
        "несколько",
        "много",
        "5",
        "6",
        "7",
        "8",
        "9",
        "10",
        "множество",
        "ряд",
        "набор",
    ]
    for word in multi_words:
        if word in prompt_lower:
            return "multi"

    # Сложные объекты
    complex_words = [
        "дерево",
        "дом",
        "лестница",
        "ступени",
        "здание",
        "храм",
        "часовня",
        "забор",
    ]
    for word in complex_words:
        if word in prompt_lower:
            return "complex"

    return "single"


def get_prompt(prompt, entity_type="chunk"):
    """Возвращает подходящий промпт для запроса"""
    complexity = detect_complexity(prompt)

    if complexity == "multi":
        return MULTI_GEOMETRY_PROMPT.format(prompt=prompt)
    elif complexity == "complex":
        return COMPLEX_OBJECT_PROMPT.format(prompt=prompt)
    else:
        return SIMPLE_GEOMETRY_PROMPT.format(prompt=prompt)
