/**
 * ============================================================================
 * ФАЙЛ: static/js/core/Config.js
 * ============================================================================
 * ПРАВИЛА РАЗРАБОТКИ ДЛЯ ЭТОГО ФАЙЛА
 * ============================================================================
 * 1. ТОЛЬКО конфигурация — НЕТ бизнес-логики
 * 2. ЕДИНСТВЕННОЕ место, где есть упоминание типов сущностей
 * 3. НЕ трансформирует данные — только возвращает URL
 * 4. НЕТ мутабельного состояния — все поля readonly
 * ============================================================================
 */

// ===== ПОСТОЯННЫЕ КОНФИГУРАЦИИ =====
const HTTP_PORT = '8001';
const WS_PORT = '8000';
const DEFAULT_ID = 'demo';

// ===== ПАРСИНГ URL =====
const urlParams = new URLSearchParams(window.location.search);
const pathParts = window.location.pathname.split('/').filter(Boolean);

/**
 * ЕДИНСТВЕННАЯ ФУНКЦИЯ, КОТОРАЯ ЗНАЕТ ПРО ТИПЫ
 * Определяет тип и ID из URL: /editor/<type>/<id>/
 */
function parseEntityFromURL() {
    if (pathParts[0] === 'editor' && pathParts.length >= 3) {
        return { type: pathParts[1], id: pathParts[2] };
    }
    return { type: 'chunk', id: urlParams.get('id') || DEFAULT_ID };
}

const entity = parseEntityFromURL();
const hostname = window.location.hostname;

export const Config = {
    // ===== ИНФОРМАЦИЯ О СУЩНОСТИ (только для URL) =====
    entityType: entity.type,
    entityId: entity.id,

    // ===== БАЗОВЫЕ URL =====
    get apiBase() { return `http://${hostname}:${HTTP_PORT}`; },
    get wsBase() { return `ws://${hostname}:${WS_PORT}`; },

    // ===== URL ДЛЯ API (ВОЗВРАЩАЕТ ГОТОВЫЙ URL) =====
    get wsUrl() { return `${this.wsBase}/ws/${this.entityType}/${this.entityId}/`; },

    getEntityLoadUrl() {
        const endpoints = {
            chunk: `/api/chunk/${this.entityId}/load/`,
            asset: `/api/v1/assets/${this.entityId}/`,
            tool: `/api/v1/tools/${this.entityId}/`,
        };
        const url = endpoints[this.entityType] || `/api/v1/${this.entityType}s/${this.entityId}/`;
        return `${this.apiBase}${url}`;
    },

    getEntitySaveUrl() {
        const endpoints = {
            chunk: `/api/chunk/${this.entityId}/save/`,
            asset: `/api/v1/assets/${this.entityId}/`,
            tool: `/api/v1/tools/${this.entityId}/`,
        };
        const url = endpoints[this.entityType] || `/api/v1/${this.entityType}s/${this.entityId}/`;
        return `${this.apiBase}${url}`;
    },

    // ===== ВСПОМОГАТЕЛЬНЫЕ URL =====
    get toolbarUrl() { return `${this.apiBase}/api/v1/toolbar/`; },
};

console.log(`🎮 Config: ${Config.entityType}/${Config.entityId}`);