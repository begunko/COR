#!/usr/bin/env python3
"""
ПРОВЕРКА CSS ЧЕРЕЗ OLLAMA
Проверяет, правильно ли разбиты модули, не трогая цвета
"""

import requests
from pathlib import Path

CSS_FILES = [
    "base",
    "buttons",
    "forms",
    "components",
    "layout",
    "editor",
    "monitoring",
    "portal",
    "animations"
]


def check_module(module_name, content):
    prompt = f"""Ты — эксперт по CSS. Проверь этот CSS код.

НЕ ОБРАЩАЙ ВНИМАНИЯ НА ЦВЕТА (hex, rgb, rgba).
Проверь ТОЛЬКО:
1. Нет ли синтаксических ошибок (незакрытых скобок)
2. Правильно ли сгруппированы селекторы (не попали ли в этот файл чужие)
3. Нет ли дубликатов

CSS код модуля {module_name}:
{content[:3000]}

Ответь в формате JSON:
{{"status": "ok|warning|error", "issues": ["список проблем"], "summary": "вывод"}}"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "qwen2.5-coder:14b", "prompt": prompt, "stream": False},
        timeout=60,
    )
    return response.json().get("response", "")


def main():
    print("🤖 ПРОВЕРКА CSS МОДУЛЕЙ ЧЕРЕЗ OLLAMA\n")

    for name in CSS_FILES:
        path = Path(f"static/css/{name}.css")
        if not path.exists():
            print(f"❌ {name}.css — не найден")
            continue

        content = path.read_text(encoding="utf-8")
        print(f"📄 Проверяю {name}.css ({len(content)} символов)...")

        result = check_module(name, content)
        print(f"   Ответ: {result[:200]}\n")


if __name__ == "__main__":
    main()
