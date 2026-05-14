// static/js/core/Config.js
const urlParams = new URLSearchParams(window.location.search);
const pathParts = window.location.pathname.split('/').filter(Boolean);

const HTTP_PORT = '8001';
const WS_PORT = '8000';

// Определяем сущность из URL: /editor/<тип>/<id>/
// Примеры:
//   /editor/chunk/<id>/  → { type: 'chunk', id: '<id>' }
//   /editor/asset/<id>/  → { type: 'asset', id: '<id>' }
//   /editor/tool/<id>/   → { type: 'tool', id: '<id>' }
//   /editor/             → фолбек
function getEntityFromURL() {
    // Если URL имеет формат /editor/<что-то>/<что-то>/
    if (pathParts[0] === 'editor' && pathParts.length >= 3) {
        return {
            type: pathParts[1],  // первое после editor — тип сущности
            id: pathParts[2],    // второе после editor — UUID
        };
    }
    // Фолбек: /editor/ без параметров
    return {
        type: 'chunk',
        id: urlParams.get('chunk_id') || 'demo-chunk',
    };
}

const entity = getEntityFromURL();

export const Config = {
    entityType: entity.type,
    entityId: entity.id,

    get chunkId() { return this.entityType === 'chunk' ? this.entityId : 'demo-chunk'; },
    get worldId() { return urlParams.get('world_id') || null; },

    httpPort: HTTP_PORT,
    wsPort: WS_PORT,
    hostname: window.location.hostname,

    get apiBase() { return `http://${this.hostname}:${this.httpPort}`; },
    get wsBase() { return `ws://${this.hostname}:${this.wsPort}`; },

    get wsUrl() {
        return `${this.wsBase}/ws/${this.entityType}/${this.entityId}/`;
    },

    get chunkLoadUrl() { return `${this.apiBase}/api/chunk/${this.chunkId}/load/`; },
    get chunkSaveUrl() { return `${this.apiBase}/api/chunk/${this.chunkId}/save/`; },
    get toolbarUrl() { return `${this.apiBase}/api/v1/toolbar/${this.worldId ? `world/${this.worldId}/` : ''}`; },
    get assetsUrl() { return `${this.apiBase}/api/v1/assets/`; },
};

console.log(`🎮 Сущность: ${Config.entityType}/${Config.entityId}`);
console.log(`🔗 HTTP: ${Config.apiBase} | WS: ${Config.wsUrl}`);