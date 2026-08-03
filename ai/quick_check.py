#!/usr/bin/env python3
"""
БЫСТРАЯ ПРОВЕРКА НАРУШЕНИЙ (без нейросети)
Запуск: python scripts/quick_check.py
"""

import os
import re
from pathlib import Path
from colorama import init, Fore

init(autoreset=True)

# Разрешённые файлы, где могут быть упоминания типов
ALLOWED_FILES = ["Config.js", "editor.py", "models.py"]

# Паттерны для поиска
PATTERNS = {
    "chunk": r"\bchunk\b",
    "asset": r"\basset\b",
    "tool": r"\btool\b",
    "entity_type": r"entity_type",
    "switch_type": r"switch.*type",
}


def check_file(filepath):
    """Проверяет один файл на нарушения"""
    violations = []

    # Пропускаем разрешённые файлы
    if any(allowed in filepath for allowed in ALLOWED_FILES):
        return violations

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            lines = f.readlines()

        for i, line in enumerate(lines, 1):
            for pattern_name, pattern in PATTERNS.items():
                if re.search(pattern, line, re.IGNORECASE):
                    violations.append(
                        {
                            "file": filepath,
                            "line": i,
                            "pattern": pattern_name,
                            "content": line.strip(),
                        }
                    )
    except Exception:
        pass

    return violations


def main():
    print(
        f"{Fore.MAGENTA}╔══════════════════════════════════════════════════════════════╗"
    )
    print(f"║              🔍 БЫСТРАЯ ПРОВЕРКА НАРУШЕНИЙ                    ║")
    print(
        f"╚══════════════════════════════════════════════════════════════╝{Fore.RESET}\n"
    )

    all_violations = []
    js_files = Path("static/js").rglob("*.js")

    for js_file in js_files:
        violations = check_file(str(js_file))
        all_violations.extend(violations)

    if all_violations:
        print(f"{Fore.RED}❌ НАЙДЕНО НАРУШЕНИЙ: {len(all_violations)}{Fore.RESET}\n")

        for v in all_violations:
            print(f"{Fore.YELLOW}📄 {v['file']}:{v['line']}{Fore.RESET}")
            print(f"   Паттерн: {v['pattern']}")
            print(f"   Строка: {v['content'][:100]}")
            print()
    else:
        print(f"{Fore.GREEN}✅ НАРУШЕНИЙ НЕ НАЙДЕНО!{Fore.RESET}")

    return len(all_violations)


if __name__ == "__main__":
    exit(main())
