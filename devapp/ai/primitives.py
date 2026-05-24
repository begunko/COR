# devapp/ai/primitives.py
import ollama
import json

MODEL_PRIMITIVES = "qwen2.5-coder:1.5b"


def generate_cube(color="#ff6600", size=1):
    prompt = f"""Создай JSON для 3D куба:
{{
    "geometry": "BoxGeometry",
    "color": "{color}",
    "scale": [{size}, {size}, {size}]
}}
Верни ТОЛЬКО JSON, без пояснений."""

    response = ollama.generate(model=MODEL_PRIMITIVES, prompt=prompt)
    return json.loads(extract_json(response["response"]))


def generate_sphere(radius=0.5, color="#44aaff"):
    # аналогично
    pass


def generate_cylinder(radius=0.3, height=1, color="#aa44ff"):
    # аналогично
    pass
