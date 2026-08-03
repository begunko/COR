#!/usr/bin/env python3
import re
from pathlib import Path


def main():
    css = Path("static/css/styles_old.css").read_text(encoding="utf-8")

    # Регулярка для поиска разделов
    sections = re.split(r"(?=/\* ={10,} [^*]+ ={10,} \*/)", css)

    # Маппинг: заголовок -> файл
    mapping = {
        "CSS РЕСЕТ": "base",
        "ПЕРЕМЕННЫЕ": "base",
        "БАЗОВЫЕ СТИЛИ": "base",
        "СКРОЛЛБАРЫ": "base",
        "BACKDROP-FILTER (группировка)": "base",
        "ТУЛБАР (ВЕРХНИЙ)": "layout",
        "КНОПКИ — ЕДИНАЯ СИСТЕМА": "buttons",
        "БЕЙДЖ": "buttons",
        "ИНПУТЫ": "forms",
        "ПАНЕЛИ": "components",
        "SIDE PANELS (редакторы)": "components",
        "MAIN LAYOUT": "layout",
        "VIEWPORT": "editor",
        "ИНФО-СТРОКА": "editor",
        "OUTLINER": "components",
        "GAME CHAT / PROFILER": "editor",
        "ИНСПЕКТОР": "components",
        "MODAL": "components",
        "ПОРТАЛ": "portal",
        "МОНИТОРИНГ": "monitoring",
        "АДМИНКА: САЙДБАР": "layout",
        "ТАБЛИЦЫ — ссылки в таблицах оранжевые": "monitoring",
        "DJANGO-СОВМЕСТИМОСТЬ (result_list, changelist-filter, etc.)": "monitoring",
        "ИНСТРУМЕНТЫ РЕДАКТОРОВ": "editor",
        "DJANGO OVERRIDES": "layout",
        "АДАПТИВНОСТЬ": "layout",
        "АНИМАЦИИ": "editor",
    }

    content = {f: [] for f in set(mapping.values())}

    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        m = re.search(r"/\* ={10,} ([^*]+) ={10,} \*/", sec)
        if m:
            title = m.group(1).strip()
            target = mapping.get(title)
            if target:
                content[target].append(sec)
            else:
                print(f"⚠️ Заголовок не найден: {title}")
        else:
            # Это может быть первый блок без заголовка
            content["base"].append(sec)

    # Запись файлов
    for name, blocks in content.items():
        if blocks:
            out = "\n\n".join(blocks)
            Path(f"static/css/{name}.css").write_text(out, encoding="utf-8")
            print(f"✅ {name}.css — {len(out)} символов, {len(blocks)} блоков")
        else:
            print(f"⚠️ {name}.css — пустой")


if __name__ == "__main__":
    main()
