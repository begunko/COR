/**
 * ============================================================================
 * ФАЙЛ: static/js/core/RealtimeSync.js
 * ============================================================================
 * ПРАВИЛА РАЗРАБОТКИ ДЛЯ ЭТОГО ФАЙЛА
 * ============================================================================
 * 1. НЕ ЗНАЕТ про типы сущностей (chunk/asset/tool)
 * 2. Получает функции extractChildren и buildPayload извне
 * 3. Только синхронизация и debounced save
 * ============================================================================
 */

import { Config } from './Config.js';
import { SyncManager } from './SyncManager.js';
import { loadEntity, saveEntity } from '../api/entityApi.js';

export class RealtimeSync {
    /**
     * @param {ObjectManager} om - Менеджер объектов
     * @param {Function} onStatusChange - (text, bg) => void
     * @param {Function} getSelected - () => mesh | null
     * @param {Function} deselectAll - () => void
     * @param {Object} transforms - Функции трансформации данных
     * @param {Function} transforms.extractChildren - (data) => children[]
     * @param {Function} transforms.buildPayload - (name, desc, children) => payload
     */
    constructor(om, onStatusChange, getSelected, deselectAll, transforms) {
        this.om = om;
        this.onStatusChange = onStatusChange;
        this.getSelected = getSelected;
        this.deselectAll = deselectAll;
        this.extractChildren = transforms.extractChildren;
        this.buildPayload = transforms.buildPayload;

        this.myUserId = null;
        this.sync = null;
        this.saveTimer = null;
        this.isLoading = false;
        this.welcomeReceived = false;
    }

    connect() {
        this.sync = new SyncManager(Config.wsUrl, {
            onWelcome: (data) => this._onWelcome(data),
            onObjectUpdated: (data) => this._onObjectUpdated(data),
            onObjectDeleted: (id) => this._onObjectDeleted(id),
            onServerIdReceived: (clientId, serverId) => this._onServerIdReceived(clientId, serverId),
            onStatusChange: (text, bg) => this.onStatusChange(text, bg),
        });
        this.sync.connect();
        setTimeout(() => this._offlineFallback(), 3000);
    }

    sendCreate(mesh) {
        if (!mesh?.metadata?.id) return;
        this.sync.sendObjectCreateRaw(
            mesh.metadata.id, mesh.metadata,
            mesh.position, mesh.rotation, mesh.scaling
        );
    }

    sendUpdate(mesh) {
        if (!mesh?.metadata?.id) return;
        this.sync.sendObjectUpdateRaw(
            mesh.metadata.id,
            mesh.position, mesh.rotation, mesh.scaling,
            mesh.metadata
        );
    }

    sendDelete(id) {
        this.sync.sendObjectDelete(id);
    }

    scheduleSave() {
        if (this.isLoading) return;
        clearTimeout(this.saveTimer);
        this.saveTimer = setTimeout(() => this._save(), 2000);
    }

    async _onWelcome(data) {
        if (this.isLoading) return;
        this.isLoading = true;
        this.welcomeReceived = true;
        this.myUserId = data.user_id;
        this.onStatusChange('📂 Загрузка...');

        try {
            const entityData = await loadEntity(Config.getEntityLoadUrl());
            if (!entityData) throw new Error('Нет данных');

            const children = this.extractChildren(entityData);
            this._clearAllObjects();
            this._createObjectsFromChildren(children);
            this.onStatusChange(`🟢 ${children.length} объектов`);
        } catch (err) {
            console.error(err);
            this.onStatusChange('⚠️ Ошибка загрузки');
        } finally {
            this.isLoading = false;
        }
    }

    _onObjectUpdated(data) {
        if (data.user_id === this.myUserId) return;
        const id = data.server_id || data.object_id;
        const entry = this.om.allObjects[id];
        if (!entry?.mesh) return;

        const mesh = entry.mesh;
        if (data.position) mesh.position.set(data.position.x, data.position.y, data.position.z);
        if (data.rotation) mesh.rotation.set(data.rotation.x, data.rotation.y, data.rotation.z);
        if (data.scale) mesh.scaling.set(data.scale.x, data.scale.y, data.scale.z);
    }

    _onObjectDeleted(objectId) {
        const id = objectId.server_id || objectId;
        if (this.om.allObjects[id]) {
            this.om.removeObject(id);
            const selected = this.getSelected();
            if (selected?.metadata?.id === id) this.deselectAll();
        }
    }

    _onServerIdReceived(clientId, serverId) {
        if (this.om.allObjects[clientId]) {
            this.om.allObjects[clientId].mesh.metadata.id = serverId;
            this.om.allObjects[serverId] = this.om.allObjects[clientId];
            delete this.om.allObjects[clientId];
        }
    }

    async _save() {
        if (this.isLoading) return;

        const data = this.om.getAllObjectsData();
        const children = Object.values(data).map(obj => ({
            name: obj.params?.name || 'object',
            geometry: obj.type || 'BoxGeometry',
            color: obj.color,
            position: [obj.position.x, obj.position.y, obj.position.z],
            rotation: [obj.rotation.x, obj.rotation.y, obj.rotation.z],
            scale: [obj.scale.x, obj.scale.y, obj.scale.z],
            roughness: obj.params?.roughness ?? 0.3,
            metalness: obj.params?.metalness ?? 0.1,
        }));

        const name = document.getElementById('entity-name')?.value || 'Без имени';
        const description = document.getElementById('entity-desc')?.value || '';
        const payload = this.buildPayload(name, description, children);

        const result = await saveEntity(Config.getEntitySaveUrl(), payload);

        if (result.status === 'ok') {
            this.onStatusChange('💾 Сохранено');
            setTimeout(() => this.onStatusChange('🟢 Подключено'), 1500);
        } else {
            this.onStatusChange(`❌ ${result.error || 'Ошибка'}`);
        }
    }

    async _offlineFallback() {
        if (this.welcomeReceived) return;

        try {
            const entityData = await loadEntity(Config.getEntityLoadUrl());
            if (!entityData) throw new Error('Нет данных');

            const children = this.extractChildren(entityData);
            this._clearAllObjects();
            this._createObjectsFromChildren(children);
            this.onStatusChange(`🟡 Офлайн | ${children.length} объектов`);
        } catch {
            this.onStatusChange('🟡 Нет соединения');
        }
    }

    _clearAllObjects() {
        for (const id of Object.keys(this.om.allObjects)) {
            this.om.removeObject(id);
        }
    }

    _createObjectsFromChildren(children) {
        children.forEach((child, index) => {
            const objData = this._childToObjectData(child, index);
            this.om.createFromData(`obj_${index}`, objData);
        });
    }

    _childToObjectData(child, index) {
        const getPos = (p) => {
            if (!p) return { x: 0, y: 0, z: 0 };
            if (Array.isArray(p)) return { x: p[0] || 0, y: p[1] || 0, z: p[2] || 0 };
            return { x: p.x || 0, y: p.y || 0, z: p.z || 0 };
        };

        const getRot = (r) => {
            if (!r) return { x: 0, y: 0, z: 0 };
            if (Array.isArray(r)) return { x: r[0] || 0, y: r[1] || 0, z: r[2] || 0 };
            return { x: r.x || 0, y: r.y || 0, z: r.z || 0 };
        };

        const getScale = (s) => {
            if (!s) return { x: 1, y: 1, z: 1 };
            if (Array.isArray(s)) return { x: s[0] || 1, y: s[1] || 1, z: s[2] || 1 };
            return { x: s.x || 1, y: s.y || 1, z: s.z || 1 };
        };

        return {
            position: getPos(child.position),
            rotation: getRot(child.rotation),
            scale: getScale(child.scale),
            params: child,
            color: child.color || '#ff6600',
            type: child.geometry || 'BoxGeometry',
        };
    }
}