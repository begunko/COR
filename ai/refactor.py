#!/usr/bin/env python3
"""
================================================================================
AI РЕФАКТОР-ПРОВЕРЯЛЬЩИК для COR Engine (Python версия)
Использует qwen2.5-coder:14b через Ollama API
================================================================================

Запуск: python ai/ai_refactor.py

Что делает:
1. Сканирует все JS/CSS файлы проекта
2. Отправляет их нейросети для анализа
3. Проверяет соответствие правилам из RULES.txt
4. Выдаёт цветной отчёт и сохраняет JSON
================================================================================
"""

import os
import re
import json
import time
import subprocess
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from colorama import init, Fore, Back, Style

# Инициализация цветов для Windows/Linux
init(autoreset=True)

# ============================================================================
# КОНФИГУРАЦИЯ
# ============================================================================


@dataclass
class Config:
    ollama_url: str = "http://localhost:11434/api/generate"
    model: str = "qwen2.5-coder:14b"
    rules_file: str = "static/js/RULES.txt"
    scan_paths: List[str] = None
    exclude_patterns: List[str] = None
    exclude_dirs: List[str] = None
    max_file_size: int = 50000  # 50KB
    preview_lines: int = 500
    request_delay: float = 0.5  # секунд между запросами

    def __post_init__(self):
        if self.scan_paths is None:
            self.scan_paths = ["static/js/", "static/css/"]
        if self.exclude_patterns is None:
            self.exclude_patterns = ["RULES.txt", "admin.js", "monitoring.js"]
        if self.exclude_dirs is None:
            self.exclude_dirs = ["__pycache__", "node_modules", ".git"]


@dataclass
class Violation:
    line: int
    type: str
    found: str
    fix: str


@dataclass
class FileReport:
    file: str
    status: str  # ok, warning, error
    violations: List[Violation]
    summary: str


# ============================================================================
# УТИЛИТЫ
# ============================================================================


def log(message: str, color: str = "white", bold: bool = False):
    """Цветной вывод в консоль"""
    colors = {
        "red": Fore.RED,
        "green": Fore.GREEN,
        "yellow": Fore.YELLOW,
        "blue": Fore.BLUE,
        "magenta": Fore.MAGENTA,
        "cyan": Fore.CYAN,
        "white": Fore.WHITE,
    }
    style = Style.BRIGHT if bold else ""
    print(f"{style}{colors.get(color, Fore.WHITE)}{message}{Style.RESET_ALL}")


def load_rules(filepath: str) -> Optional[str]:
    """Загружает правила из RULES.txt"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        log(f"⚠️ Файл правил не найден: {filepath}", "yellow")
        return None


def scan_files(
    paths: List[str], exclude_patterns: List[str], exclude_dirs: List[str]
) -> List[str]:
    """Рекурсивно сканирует файлы"""
    files = []

    for scan_path in paths:
        path = Path(scan_path)
        if not path.exists():
            log(f"   ⚠️ Директория не найдена: {scan_path}", "yellow")
            continue

        for file_path in path.rglob("*"):
            # Проверяем расширение
            if file_path.suffix.lower() not in [".js", ".css"]:
                continue

            # Проверяем исключения по имени
            should_exclude = any(p in file_path.name for p in exclude_patterns)
            if should_exclude:
                continue

            # Проверяем исключения по директориям
            should_exclude_dir = any(d in str(file_path.parent) for d in exclude_dirs)
            if should_exclude_dir:
                continue

            files.append(str(file_path))

    return files


def query_ollama(prompt: str, config: Config) -> Optional[str]:
    """Отправляет запрос к Ollama API"""
    try:
        response = requests.post(
            config.ollama_url,
            json={
                "model": config.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.1, "top_p": 0.9, "num_predict": 4096},
            },
            timeout=120,
        )

        if response.status_code == 200:
            data = response.json()
            return data.get("response", "")
        else:
            log(f"   ⚠️ Ollama вернул {response.status_code}", "yellow")
            return None

    except requests.exceptions.ConnectionError:
        log(f"   ❌ Не могу подключиться к Ollama", "red")
        return None
    except Exception as e:
        log(f"   ❌ Ошибка: {e}", "red")
        return None


def create_prompt(rules: str, file_content: str, file_path: str, config: Config) -> str:
    """Создаёт промпт для нейросети"""
    # Обрезаем слишком большие файлы
    if len(file_content) > config.max_file_size:
        file_content = file_content[: config.max_file_size] + "\n\n... (файл обрезан)"

    return f"""Ты — эксперт по рефакторингу кода. Проверь файл на соответствие правилам.

## ПРАВИЛА РАЗРАБОТКИ:
{rules}

## ФАЙЛ ДЛЯ ПРОВЕРКИ:
Путь: {file_path}
Содержание:
{file_content}

## ЗАДАНИЕ:
1. Найди нарушения правил в этом файле
2. Для каждого нарушения укажи: строку, тип нарушения, найденное значение, исправление
3. Если нарушений нет — напиши статус "ok"
4. Ответь строго в формате JSON

## ФОРМАТ ОТВЕТА:
{{
  "status": "ok|warning|error",
  "violations": [
    {{
      "line": 42,
      "type": "упоминание типа сущности",
      "found": "chunk",
      "fix": "использовать Config.getEntityLoadUrl()"
    }}
  ],
  "summary": "краткий вывод"
}}"""


def parse_ai_response(response: str, file_path: str) -> FileReport:
    """Парсит ответ нейросети"""
    try:
        # Ищем JSON в ответе
        json_match = re.search(r"\{[\s\S]*\}", response)
        if json_match:
            data = json.loads(json_match.group())
            violations = [Violation(**v) for v in data.get("violations", [])]
            return FileReport(
                file=file_path,
                status=data.get("status", "unknown"),
                violations=violations,
                summary=data.get("summary", ""),
            )
    except json.JSONDecodeError:
        pass

    # Если не удалось распарсить JSON
    return FileReport(
        file=file_path,
        status="unknown",
        violations=[],
        summary=response[:200] if response else "Нет ответа от нейросети",
    )


def check_file(file_path: str, rules: str, config: Config) -> FileReport:
    """Проверяет один файл через нейросеть"""
    log(f"\n📄 Проверяю: {file_path}", "cyan")

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        return FileReport(
            file=file_path,
            status="error",
            violations=[],
            summary=f"Не удалось прочитать файл: {e}",
        )

    # Показываем прогресс
    size_kb = len(content) / 1024
    log(f"   📊 Размер: {size_kb:.1f} KB", "blue")
    log(f"   🤖 Отправляю в нейросеть...", "blue")

    prompt = create_prompt(rules, content, file_path, config)
    response = query_ollama(prompt, config)

    if response is None:
        return FileReport(
            file=file_path, status="error", violations=[], summary="Ollama недоступен"
        )

    report = parse_ai_response(response, file_path)

    # Выводим результат
    if report.status == "ok":
        log(f"   ✅ {report.summary or 'OK'}", "green")
    elif report.violations:
        log(f"   ❌ Найдено {len(report.violations)} нарушений", "red")
        for v in report.violations:
            log(f"      • Строка {v.line}: {v.type}", "yellow")
            log(f'        Найдено: "{v.found}" → Исправить: {v.fix}', "white")
    else:
        log(f"   ⚠️ {report.summary[:100]}", "yellow")

    return report


def quick_grep_check(config: Config) -> Dict[str, List[str]]:
    """Быстрая проверка через grep (без нейросети)"""
    violations = {"chunk": [], "asset": [], "tool": [], "entity_type": []}

    patterns = {
        "chunk": r"\bchunk\b",
        "asset": r"\basset\b",
        "tool": r"\btool\b",
        "entity_type": r"entity_type",
    }

    files = scan_files(config.scan_paths, config.exclude_patterns, config.exclude_dirs)

    for file_path in files:
        # Пропускаем разрешённые файлы
        if "Config.js" in file_path or "editor.js" in file_path:
            continue

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()

            for i, line in enumerate(lines, 1):
                for violation_type, pattern in patterns.items():
                    if re.search(pattern, line, re.IGNORECASE):
                        violations[violation_type].append(
                            {"file": file_path, "line": i, "content": line.strip()}
                        )
        except Exception:
            continue

    return violations


# ============================================================================
# ОСНОВНАЯ ФУНКЦИЯ
# ============================================================================


def main():
    config = Config()

    log(
        "\n╔══════════════════════════════════════════════════════════════╗",
        "magenta",
        True,
    )
    log(
        "║     🤖 AI РЕФАКТОР-ПРОВЕРЯЛЬЩИК для COR Engine (Python)     ║",
        "magenta",
        True,
    )
    log(
        "╚══════════════════════════════════════════════════════════════╝\n",
        "magenta",
        True,
    )

    # 1. Проверяем Ollama
    log("🔍 Проверяю подключение к Ollama...", "blue")
    test_response = query_ollama("Привет! Ответь 'OK'", config)
    if test_response is None:
        log("\n❌ НЕ УДАЛОСЬ ПОДКЛЮЧИТЬСЯ К OLLAMA!", "red")
        log("\nЧтобы запустить Ollama:", "yellow")
        log("   ollama run qwen2.5-coder:14b", "cyan")
        log("   ИЛИ в другом терминале: ollama serve", "cyan")
        return
    log("   ✅ Ollama доступна\n", "green")

    # 2. Быстрая проверка через grep
    log("🔎 Быстрая проверка через grep...", "blue")
    quick_violations = quick_grep_check(config)

    total_quick = sum(len(v) for v in quick_violations.values())
    if total_quick > 0:
        log(f"   ⚠️ Найдено {total_quick} быстрых нарушений:", "yellow")
        for vtype, items in quick_violations.items():
            if items:
                log(f"      • {vtype}: {len(items)}", "yellow")
    else:
        log(f"   ✅ Быстрая проверка пройдена", "green")

    # 3. Загружаем правила
    log("\n📋 Загружаю правила...", "blue")
    rules = load_rules(config.rules_file)
    if not rules:
        log("❌ Нет правил — проверка невозможна", "red")
        return
    log("   ✅ Правила загружены\n", "green")

    # 4. Сканируем файлы
    log("🔎 Сканирую файлы...", "blue")
    files = scan_files(config.scan_paths, config.exclude_patterns, config.exclude_dirs)
    log(f"   ✅ Найдено {len(files)} файлов\n", "green")

    # 5. Проверяем файлы через нейросеть
    results = []

    for i, file_path in enumerate(files, 1):
        log(f"[{i}/{len(files)}] ", "cyan", bold=True)
        report = check_file(file_path, rules, config)
        results.append(report)

        # Задержка между запросами
        time.sleep(config.request_delay)

    # 6. Итоговый отчёт
    log(
        "\n╔══════════════════════════════════════════════════════════════╗",
        "magenta",
        True,
    )
    log(
        "║                    📊 ИТОГОВЫЙ ОТЧЁТ                         ║",
        "magenta",
        True,
    )
    log(
        "╚══════════════════════════════════════════════════════════════╝\n",
        "magenta",
        True,
    )

    ok_count = sum(1 for r in results if r.status == "ok")
    warning_count = sum(1 for r in results if r.status == "warning")
    error_count = sum(1 for r in results if r.status == "error")
    unknown_count = sum(1 for r in results if r.status == "unknown")

    log(f"✅ Чистые файлы: {ok_count}", "green")
    log(f"⚠️ С предупреждениями: {warning_count}", "yellow")
    log(f"❌ С нарушениями: {error_count}", "red")
    log(f"❓ Неопределённые: {unknown_count}", "cyan")
    log(f"📁 Всего проверено: {len(results)}\n", "white")

    # Быстрые нарушения
    if total_quick > 0:
        log("📋 БЫСТРЫЕ НАРУШЕНИЯ (grep):", "yellow")
        for vtype, items in quick_violations.items():
            if items:
                log(f"\n   🔴 {vtype.upper()}:", "red")
                for item in items[:5]:  # Показываем первые 5
                    log(f"      {item['file']}:{item['line']}", "white")
                    log(f"        {item['content'][:80]}", "dim")
                if len(items) > 5:
                    log(f"      ... и ещё {len(items) - 5}", "dim")

    # 7. Сохраняем отчёт
    report_data = {
        "timestamp": datetime.now().isoformat(),
        "model": config.model,
        "total_files": len(results),
        "ok": ok_count,
        "warnings": warning_count,
        "errors": error_count,
        "unknown": unknown_count,
        "quick_violations": {k: len(v) for k, v in quick_violations.items()},
        "details": [asdict(r) for r in results],
    }

    with open("ai_refactor_report.json", "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    log("\n📄 Отчёт сохранён в ai_refactor_report.json", "cyan")

    # 8. Совет
    if error_count > 0 or total_quick > 0:
        log(
            "\n💡 Совет: запусти make fix для автоисправления простых нарушений",
            "yellow",
        )
    else:
        log("\n🎉 ПОЗДРАВЛЯЮ! Код в идеальном состоянии!", "green", True)


if __name__ == "__main__":
    main()
