import os
import re
import json
import requests
from pathlib import Path

# ============================================================================
# КОНФИГУРАЦИЯ
# ============================================================================

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:14b"
INPUT_CSS = "../static/css/styles.css"
OUTPUT_DIR = "../static/css"


# Заголовки по умолчанию (будут использованы если нейросеть не предложит свои)
DEFAULT_HEADERS = {
    "base": "/* COR ENGINE — BASE */\n\n",
    "buttons": "/* COR ENGINE — BUTTONS */\n\n",
    "forms": "/* COR ENGINE — FORMS */\n\n",
    "components": "/* COR ENGINE — COMPONENTS */\n\n",
    "layout": "/* COR ENGINE — LAYOUT */\n\n",
    "editor": "/* COR ENGINE — EDITOR */\n\n",
    "monitoring": "/* COR ENGINE — MONITORING */\n\n",
    "portal": "/* COR ENGINE — PORTAL */\n\n",
    "animation": "/* COR ENGINE — ANIMATION */\n\n",
}


# ============================================================================
# ФУНКЦИИ
# ============================================================================


def log(message, color="green"):
    colors = {
        "green": "\033[92m",
        "yellow": "\033[93m",
        "red": "\033[91m",
        "blue": "\033[94m",
        "reset": "\033[0m",
    }
    print(f"{colors.get(color, colors['reset'])}{message}{colors['reset']}")


def read_css_file():
    if not Path(INPUT_CSS).exists():
        log(f"Файл не найден: {INPUT_CSS}", "red")
        log(f"Создай копию: cp static/css/styles.css {INPUT_CSS}", "yellow")
        return None

    with open(INPUT_CSS, "r", encoding="utf-8") as f:
        content = f.read()

    log(
        f"Прочитано: {len(content)} символов, {len(content.splitlines())} строк", "blue"
    )
    return content


def create_prompt(css_content):
    """
    Создаёт промпт для Ollama без жёстких правил.
    Нейросеть сама решит, как группировать селекторы.
    """

    prompt = f"""Ты — ИНСТРУМЕНТ для разбора CSS.

Тебе дан КОНКРЕТНЫЙ CSS код. Ты ДОЛЖЕН разобрать ТОЛЬКО ЕГО.

ВОТ CSS, КОТОРЫЙ НУЖНО РАЗОБРАТЬ (не придумывай свой, не генерируй примеры):

{'-' * 60}
{css_content}
{'-' * 60}

Разбери ТОЛЬКО ЭТОТ CSS на модули.

ФОРМАТ ОТВЕТА (каждое правило должно быть из переданного CSS):

=== base.css ===
[только CSS из переданного файла для base]

=== buttons.css ===
[только CSS из переданного файла для buttons]

... и так далее

@import "base.css";
@import "buttons.css";
...

НЕ ДОБАВЛЯЙ НИЧЕГО СВОЕГО. НЕ ГЕНЕРИРУЙ ПРИМЕРЫ."""

    return prompt


def query_ollama(prompt):
    log("Отправляю запрос в Ollama...", "blue")
    log("Это может занять 2-5 минут, пожалуйста, подожди...", "yellow")

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0.2, "num_predict": 32768},
            },
            timeout=360,
        )

        if response.status_code == 200:
            data = response.json()
            return data.get("response", "")
        else:
            log(f"Ollama вернул ошибку: {response.status_code}", "red")
            return None

    except requests.exceptions.ConnectionError:
        log("Не могу подключиться к Ollama!", "red")
        log("Запусти: ollama serve", "yellow")
        return None
    except Exception as e:
        log(f"Ошибка: {e}", "red")
        return None


def parse_response(response):
    """
    Парсит ответ Ollama — находит все блоки вида === name.css ===
    Возвращает словарь модулей и порядок импортов
    """
    modules = {}
    import_order = []

    pattern = r"=== ([a-zA-Z0-9_-]+\.css) ===\n(.*?)(?=\n=== |\n\n@import|\n$)"
    matches = re.findall(pattern, response, re.DOTALL)

    for filename, content in matches:
        module_name = filename.replace(".css", "")
        modules[module_name] = content.strip()
        import_order.append(filename)
        log(f"Найден модуль: {filename} ({len(content)} символов)", "green")

    if not modules:
        log("Блоки не найдены, пробую альтернативный парсинг...", "yellow")

        lines = response.split("\n")
        current_module = None
        current_content = []

        for line in lines:
            if line.strip().startswith("=== "):
                if current_module:
                    modules[current_module] = "\n".join(current_content).strip()
                    import_order.append(f"{current_module}.css")
                    current_content = []

                match = re.search(r"=== ([a-zA-Z0-9_-]+\.css) ===", line)
                if match:
                    current_module = match.group(1).replace(".css", "")
            elif current_module:
                current_content.append(line)

        if current_module and current_content:
            modules[current_module] = "\n".join(current_content).strip()
            import_order.append(f"{current_module}.css")

    return modules, import_order


def save_modules(modules, import_order):
    """Сохраняет модули в файлы"""
    log("\nСохраняю модули...", "blue")

    for module_name, content in modules.items():
        filepath = Path(OUTPUT_DIR) / f"{module_name}.css"

        header = DEFAULT_HEADERS.get(module_name, f"/* MODULE: {module_name} */\n\n")
        full_content = header + content

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(full_content)

        log(f"Сохранён: {module_name}.css", "green")

    return import_order


def create_styles_with_imports(import_order):
    """Создаёт главный styles.css с импортами в правильном порядке"""
    content = """/* ============================================================
   COR ENGINE UI KIT v3.0 — ЕДИНАЯ ДИЗАЙН-СИСТЕМА
   Тёмно-фиолетовая космическая тема
   Модульная структура
   ============================================================ */

"""

    for filename in import_order:
        content += f'@import "{filename}";\n'

    filepath = Path(OUTPUT_DIR) / "styles.css"

    if filepath.exists():
        backup = Path(OUTPUT_DIR) / "styles_backup.css"
        filepath.rename(backup)
        log(f"Старый styles.css сохранён как styles_backup.css", "yellow")

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    log(f"styles.css создан с импортами", "green")


def main():
    log("\n", "blue")
    log("CSS SPLITTER — РАЗБИВКА ЧЕРЕЗ OLLAMA", "blue")
    log("", "blue")

    log("Проверяю подключение к Ollama...", "blue")
    try:
        requests.get("http://localhost:11434/api/tags", timeout=5)
        log("Ollama доступна", "green")
    except:
        log("Ollama не запущена!", "red")
        log("Запусти: ollama serve", "yellow")
        return

    css_content = read_css_file()
    if not css_content:
        return

    log("Создаю промпт для Ollama...", "blue")
    prompt = create_prompt(css_content)
    log(f"Промпт создан ({len(prompt)} символов)", "green")

    response = query_ollama(prompt)
    if not response:
        return

    log("Получен ответ от Ollama", "green")

    debug_path = Path(OUTPUT_DIR) / "ollama_response.txt"
    with open(debug_path, "w", encoding="utf-8") as f:
        f.write(response)
    log(f"Сырой ответ сохранён в {debug_path}", "yellow")

    log("Парсю ответ...", "blue")
    modules, import_order = parse_response(response)

    if not modules:
        log("Не удалось извлечь модули из ответа!", "red")
        log("Проверь ollama_response.txt", "yellow")
        return

    save_modules(modules, import_order)

    log("Создаю главный styles.css...", "blue")
    create_styles_with_imports(import_order)

    log("", "green")
    log("РАЗБИВКА ЗАВЕРШЕНА", "green")
    log("", "green")

    log("Модули сохранены в static/css/", "blue")
    log("Проверь в браузере: http://localhost:8001/editor/", "blue")
    log("Если что-то сломалось — верни styles_backup.css", "yellow")


if __name__ == "__main__":
    main()
