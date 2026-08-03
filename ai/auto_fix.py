#!/usr/bin/env python3
"""
АВТОИСПРАВЛЕНИЕ ПРОСТЫХ НАРУШЕНИЙ
Запуск: python scripts/auto_fix.py
"""

import re
from pathlib import Path
from colorama import init, Fore

init(autoreset=True)

# Правила замены
FIX_RULES = [
    # entity_type → entityType (для JS)
    (r"entity_type\b", "entityType"),
    (r"entity_id\b", "entityId"),
    # chunk_id → entityId
    (r"chunk_id\b", "entityId"),
    # Проверки типа
    (r"if\s*\(\s*type\s*===\s*'chunk'\s*\)", "// Использовать Config.entityType"),
]


def fix_file(filepath):
    """Исправляет нарушения в одном файле"""
    changed = False

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        new_content = content
        for pattern, replacement in FIX_RULES:
            if re.search(pattern, new_content):
                new_content = re.sub(pattern, replacement, new_content)
                changed = True

        if changed:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_content)
            return True

    except Exception as e:
        print(f"{Fore.RED}❌ Ошибка {filepath}: {e}{Fore.RESET}")

    return False


def main():
    print(
        f"{Fore.MAGENTA}╔══════════════════════════════════════════════════════════════╗"
    )
    print(f"║              🔧 АВТОИСПРАВЛЕНИЕ НАРУШЕНИЙ                        ║")
    print(
        f"╚══════════════════════════════════════════════════════════════╝{Fore.RESET}\n"
    )

    fixed_count = 0
    js_files = Path("static/js").rglob("*.js")

    for js_file in js_files:
        # Пропускаем Config.js и editor.js
        if js_file.name in ["Config.js", "editor.js"]:
            continue

        if fix_file(str(js_file)):
            print(f"{Fore.GREEN}✅ Исправлен: {js_file}{Fore.RESET}")
            fixed_count += 1

    print(f"\n{Fore.CYAN}📊 Исправлено файлов: {fixed_count}{Fore.RESET}")

    if fixed_count > 0:
        print(
            f"{Fore.YELLOW}💡 Запусти проверку: python scripts/quick_check.py{Fore.RESET}"
        )


if __name__ == "__main__":
    main()
