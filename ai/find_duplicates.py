#!/usr/bin/env python3
"""
Поиск дубликатов и мёртвого кода в CSS
Запуск: python ai/find_duplicates.py
"""

import re
from pathlib import Path
from collections import defaultdict

CSS_DIR = "static/css"
HTML_DIR = "templates"
JS_DIR = "static/js"

# Цвета и числа, которые не должны считаться селекторами
SKIP_PATTERNS = [
    r"^[0-9a-fA-F]{3,6}$",  # hex-цвета
    r"^\d+(\.\d+)?(px|em|rem|%)?$",  # числа
    r"^var\(--",  # CSS-переменные
    r"^--",  # кастомные свойства
]


def extract_selectors(css_content):
    """Извлекает все классы и ID из CSS (игнорирует цвета)"""
    # Классы
    class_pattern = r"\.([a-zA-Z_][a-zA-Z0-9_-]+)"
    # ID
    id_pattern = r"#([a-zA-Z_][a-zA-Z0-9_-]+)"

    classes = set(re.findall(class_pattern, css_content))
    ids = set(re.findall(id_pattern, css_content))

    # Фильтруем цвета и числа
    def is_valid(selector):
        for pattern in SKIP_PATTERNS:
            if re.match(pattern, selector, re.IGNORECASE):
                return False
        return True

    classes = {c for c in classes if is_valid(c)}
    ids = {i for i in ids if is_valid(i)}

    return classes, ids


def find_duplicates():
    """Находит дублирующиеся селекторы в разных файлах"""
    all_selectors = defaultdict(list)  # selector -> [файлы]

    for css_file in Path(CSS_DIR).glob("*.css"):
        if css_file.name in ["styles.css", "styles_old.css", "styles_backup.css"]:
            continue

        content = css_file.read_text(encoding="utf-8")
        classes, ids = extract_selectors(content)

        for cls in classes:
            all_selectors[f".{cls}"].append(css_file.name)
        for id_name in ids:
            all_selectors[f"#{id_name}"].append(css_file.name)

    # Выводим дубликаты
    duplicates = {sel: files for sel, files in all_selectors.items() if len(files) > 1}

    print("=" * 60)
    print("🔍 ДУБЛИРУЮЩИЕСЯ СЕЛЕКТОРЫ")
    print("=" * 60)

    if duplicates:
        for selector, files in sorted(duplicates.items()):
            print(f"\n⚠️ {selector}")
            for f in files:
                print(f"     в {f}")
    else:
        print("✅ Дубликатов не найдено")

    return duplicates


def find_dead_selectors():
    """Находит селекторы, которые есть в CSS, но не используются в HTML/JS"""
    # Собираем все селекторы из CSS
    css_selectors = set()
    for css_file in Path(CSS_DIR).glob("*.css"):
        if css_file.name in ["styles.css", "styles_old.css", "styles_backup.css"]:
            continue
        content = css_file.read_text(encoding="utf-8")
        classes, ids = extract_selectors(content)
        css_selectors.update(f".{c}" for c in classes)
        css_selectors.update(f"#{i}" for i in ids)

    # Собираем все использования в HTML/JS
    used_selectors = set()

    # Поиск в HTML
    for html_file in Path(HTML_DIR).rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        # class="..."
        used_selectors.update(re.findall(r'class=["\']([^"\']+)["\']', content))
        # id="..."
        used_selectors.update(re.findall(r'id=["\']([^"\']+)["\']', content))

    # Поиск в JS (добавление/удаление классов)
    for js_file in Path(JS_DIR).rglob("*.js"):
        content = js_file.read_text(encoding="utf-8")
        used_selectors.update(
            re.findall(r'\.(add|remove|toggle)\(["\']([^"\']+)["\']', content)
        )
        used_selectors.update(
            re.findall(
                r'classList\.(contains|add|remove)\(["\']([^"\']+)["\']', content
            )
        )

    # Нормализуем
    used_selectors = {s.strip() for s in used_selectors}
    used_selectors.update({f".{s}" for s in used_selectors})

    # Мёртвые селекторы
    dead = css_selectors - used_selectors

    print("\n" + "=" * 60)
    print("💀 МЁРТВЫЕ СЕЛЕКТОРЫ (есть в CSS, нет в HTML/JS)")
    print("=" * 60)

    if dead:
        for selector in sorted(dead)[:30]:
            print(f"   {selector}")
        if len(dead) > 30:
            print(f"   ... и ещё {len(dead) - 30}")
    else:
        print("✅ Все селекторы используются")

    return dead


def find_unused_variables():
    """Находит неиспользуемые CSS-переменные"""
    all_vars = set()
    used_vars = set()

    # Собираем объявления переменных
    for css_file in Path(CSS_DIR).glob("*.css"):
        if css_file.name in ["styles.css", "styles_old.css", "styles_backup.css"]:
            continue
        content = css_file.read_text(encoding="utf-8")
        # Объявления: --name: value;
        all_vars.update(re.findall(r"--([a-zA-Z0-9_-]+):", content))
        # Использования: var(--name)
        used_vars.update(re.findall(r"var\(--([a-zA-Z0-9_-]+)\)", content))

    unused = all_vars - used_vars

    print("\n" + "=" * 60)
    print("📦 НЕИСПОЛЬЗУЕМЫЕ CSS-ПЕРЕМЕННЫЕ")
    print("=" * 60)

    if unused:
        for var in sorted(unused):
            print(f"   --{var}")
    else:
        print("✅ Все переменные используются")

    return unused


def main():
    print("\n" + "🔍 АНАЛИЗ CSS КОДА\n")

    duplicates = find_duplicates()
    dead = find_dead_selectors()
    unused = find_unused_variables()

    print("\n" + "=" * 60)
    print("📊 ИТОГО")
    print("=" * 60)
    print(f"   Дубликатов: {len(duplicates)}")
    print(f"   Мёртвых селекторов: {len(dead)}")
    print(f"   Неиспользуемых переменных: {len(unused)}")
    print()


if __name__ == "__main__":
    main()
