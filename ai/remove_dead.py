
"""
Поиск и удаление мёртвых CSS-селекторов
Запуск: python ai/remove_dead.py
"""
import re
import os
from pathlib import Path
from collections import defaultdict

def extract_selectors(css_content):
    """Извлекает все CSS-селекторы из файла"""
    # Ищем классы (.classname) и ID (#idname)
    class_pattern = r'\.([a-zA-Z_][a-zA-Z0-9_-]+)'
    id_pattern = r'#([a-zA-Z_][a-zA-Z0-9_-]+)'
    
    classes = set(re.findall(class_pattern, css_content))
    ids = set(re.findall(id_pattern, css_content))
    
    return classes, ids

def search_in_files(selector, files, selector_type):
    """Ищет селектор в файлах"""
    for file_path in files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                if selector_type == 'class':
                    # Ищем class="selector" или class='selector' или .selector в JS
                    patterns = [
                        f'class=["\']([^"\']*{selector}[^"\']*)["\']',
                        f"class=['\"]([^'\"]*{selector}[^'\"]*)['\"]",
                        f'\\.{selector}\\b',
                        f'`.*{selector}.*`'
                    ]
                else:  # id
                    patterns = [
                        f'id=["\']{selector}["\']',
                        f"id=['\']{selector}['\']",
                        f'#\\b{selector}\\b'
                    ]
                
                for pattern in patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        return True
        except Exception:
            continue
    return False

def main():
    print("🔍 Поиск мёртвых CSS-селекторов...")
    
    # Читаем CSS
    css_path = Path("static/css/styles.css")
    if not css_path.exists():
        print("❌ styles.css не найден")
        return
    
    with open(css_path, 'r') as f:
        css_content = f.read()
    
    classes, ids = extract_selectors(css_content)
    print(f"📊 Найдено классов: {len(classes)}, ID: {len(ids)}")
    
    # Собираем все HTML и JS файлы
    html_files = list(Path("templates").rglob("*.html"))
    js_files = list(Path("static/js").rglob("*.js"))
    all_files = html_files + js_files
    
    print(f"📁 Проверяем в {len(all_files)} файлах...")
    
    # Проверяем каждый селектор
    dead_classes = []
    dead_ids = []
    
    for cls in classes:
        # Пропускаем служебные
        if cls.startswith('__') or cls in ['hover', 'active', 'focus']:
            continue
        if not search_in_files(cls, all_files, 'class'):
            dead_classes.append(cls)
    
    for id_name in ids:
        if not search_in_files(id_name, all_files, 'id'):
            dead_ids.append(id_name)
    
    print(f"\n💀 Мёртвые классы ({len(dead_classes)}):")
    for cls in dead_classes[:20]:
        print(f"   .{cls}")
    if len(dead_classes) > 20:
        print(f"   ... и ещё {len(dead_classes) - 20}")
    
    print(f"\n💀 Мёртвые ID ({len(dead_ids)}):")
    for id_name in dead_ids[:20]:
        print(f"   #{id_name}")
    
    # Сохраняем отчёт
    report = {
        "total_classes": len(classes),
        "dead_classes": dead_classes,
        "total_ids": len(ids),
        "dead_ids": dead_ids
    }
    
    import json
    with open("ai/reports/dead_selectors.json", "w") as f:
        json.dump(report, f, indent=2)
    
    print(f"\n📄 Отчёт сохранён в ai/reports/dead_selectors.json")
    
    # Спрашиваем, удалять ли
    answer = input("\n❓ Удалить мёртвые селекторы? (y/n): ")
    if answer.lower() == 'y':
        # Удаляем мёртвые селекторы из CSS
        new_css = css_content
        for cls in dead_classes:
            # Удаляем целые блоки с этим классом (сложно, сделаем просто)
            new_css = re.sub(rf'[.#]{cls}\s*{{[^}}]*}}', '', new_css)
            new_css = re.sub(rf'\.{cls}\b', '', new_css)
        
        for id_name in dead_ids:
            new_css = re.sub(rf'#{id_name}\s*{{[^}}]*}}', '', new_css)
            new_css = re.sub(rf'#{id_name}\b', '', new_css)
        
        # Очищаем пустые строки
        new_css = re.sub(r'\n\s*\n', '\n', new_css)
        
        with open(css_path, 'w') as f:
            f.write(new_css)
        
        print("✅ Мёртвые селекторы удалены")
    else:
        print("⏭️ Пропускаем удаление")

if __name__ == "__main__":
    main()