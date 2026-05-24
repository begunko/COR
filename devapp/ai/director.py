# devapp/ai/director.py
import ollama
import json

MODEL_DIRECTOR = "qwen2.5-coder:7b"  # пока 7b, потом 14b


class Director:
    def __init__(self):
        self.context = []

    def plan_chunk(self, user_request, chunk_coords="0,0,0"):
        prompt = f"""
Ты дирижёр 3D мира. Координаты чанка: {chunk_coords}.
Пользователь: "{user_request}"

Создай план размещения объектов в JSON:
{{
    "objects": [
        {{"type": "cube", "color": "#ff6600", "position": {{"x": -5, "z": 3}}, "scale": 1}},
        {{"type": "tree", "position": {{"x": 2, "z": -4}}}},
        {{"type": "tombstone", "position": {{"x": 0, "z": 0}}}}
    ]
}}

Верни ТОЛЬКО JSON.
"""
        response = ollama.generate(model=MODEL_DIRECTOR, prompt=prompt)
        return json.loads(extract_json(response["response"]))
