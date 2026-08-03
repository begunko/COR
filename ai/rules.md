# ТЗ ДЛЯ РЕФАКТОРИНГА CSS

## ЦЕЛЬ
Разобрать монолитный styles.css на модули по функциональному признаку.

## ПРАВИЛА РАЗБИВКИ

### 1. base.css
- :root переменные
- CSS Reset (*, *::before, *::after)
- html, body, canvas
- скроллбары (::-webkit-scrollbar)
- backdrop-filter группировка

### 2. buttons.css
- .cor-btn и все его модификации (--toolbar, --primary, --ghost, --icon, --danger, --logout, --full)
- .tool-btn (для совместимости)
- .cor-badge, #role-badge, .cor-user-badge

### 3. forms.css
- .cor-input и все инпуты
- .form-group
- .inspector-row
- координатные инпуты

### 4. components.css
- .cor-panel, .cor-panel__header, .cor-panel__body
- .cor-card, .cor-card-header, .cor-card-body
- .modal-overlay, .modal
- #outliner, .outliner-tabs, .outliner-tab
- #inspector, .inspector-section, .inspector-section-title
- .children-list, .child-item

### 5. layout.css
- #main-layout, #cor-main-layout
- .cor-toolbar--top, #top-toolbar, #cor-topbar
- .side-panel, .panel-header, .panel-content
- #viewport, .editor-viewport
- #cor-sidebar, .cor-sidebar-*
- .cor-footer, .portal-footer
- .editor-info, #info
- медиазапросы (адаптивность)

### 6. editor.css
- #viewport-grid
- #viewport-hex
- #game-chat, #chat-messages, #chat-input-row
- #profiler, .profiler-*
- .toolbar, .toolbar-button
- .toolkit-dropdown, .toolkit-tool-item
- анимации (@keyframes)

### 7. monitoring.css
- .stats-grid, .stat-card, .stat-*
- .chart-container, .chart-bar
- .error-list, .error-item, .error-*
- .monitoring-title, .monitoring-subtitle
- .monitoring-error-tabs, .monitoring-error-tab

### 8. portal.css
- .portal-container, .portal-wrapper
- .portal-logo, .portal-logo-icon
- .portal-card
- .portal-container .divider

## ДОПОЛНИТЕЛЬНЫЕ ПРАВИЛА

### Удаление мёртвых селекторов
Перед разбивкой — найти селекторы, которые НЕ используются:
- ни в одном .html файле (templates/)
- ни в одном .js файле (static/js/)

Алгоритм:
1. Извлечь все классы/иды из CSS (regex: [.#][a-zA-Z0-9_-]+)
2. Поискать каждый в templates/ и static/js/
3. Если не найден нигде — удалить из CSS

### Порядок подключения в styles.css
```css
@import "base.css";
@import "buttons.css";
@import "forms.css";
@import "components.css";
@import "layout.css";
@import "editor.css";
@import "monitoring.css";
@import "portal.css";