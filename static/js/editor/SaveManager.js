// static/js/editor/SaveManager.js
// Автосохранение для всех режимов
import * as BABYLON from '../core/BabylonBridge.js';
/**
 * @param {Object} opts
 * @param {Object} opts.om - ObjectManager
 * @param {string} opts.mode - 'world' | 'asset' | 'tool'
 * @param {string} opts.entityId - UUID сущности
 * @param {Function} opts.setStatus - вывод в info-строку
 * @param {Function} opts.updateChildrenList - обновление списка children
 */
export function createSaveManager({ om, mode, entityId, setStatus, updateChildrenList }) {

    let saveTimer = null;

    /** Запланировать автосохранение с debounce 2 сек */
    function scheduleSave() {
        clearTimeout(saveTimer);
        saveTimer = setTimeout(() => save(), 2000);
    }

    /** Сохранить все объекты */
    async function save() {
        // Мир сохраняется через WebSocket (RealtimeSync), здесь не трогаем
        if (mode === 'world') return;
        if (!entityId) return;

        const children = Object.values(om.allObjects).map((entry) => ({
            name: entry.params?.name || 'object',
            geometry: entry.params?.geometry || 'BoxGeometry',
            color: entry.params?.color || '#ff6600',
            position: [
                +entry.mesh.position.x.toFixed(3),
                +entry.mesh.position.y.toFixed(3),
                +entry.mesh.position.z.toFixed(3)
            ],
            rotation: [
                +entry.mesh.rotation.x.toFixed(3),
                +entry.mesh.rotation.y.toFixed(3),
                +entry.mesh.rotation.z.toFixed(3)
            ],
            scale: [
                +entry.mesh.scaling.x.toFixed(3),
                +entry.mesh.scaling.y.toFixed(3),
                +entry.mesh.scaling.z.toFixed(3)
            ],
            roughness: entry.params?.roughness ?? 0.3,
            metalness: entry.params?.metalness ?? 0.1
        }));

        const payload = {
            name: document.getElementById('entity-name')?.value || 'Без имени',
            description: document.getElementById('entity-desc')?.value || ''
        };

        if (mode === 'asset') payload.data = { children };
        else if (mode === 'tool') payload.default_params = { geometry: 'Group', children };

        const API_URL = mode === 'asset'
            ? `/api/v1/assets/${entityId}/`
            : `/api/v1/tools/${entityId}/`;

        try {
            const res = await fetch(API_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
            const data = await res.json();
            setStatus(
                data.status === 'ok' ? '💾 Сохранено' : `❌ ${data.error || res.status}`,
                data.status === 'ok' ? 'rgba(0,150,0,0.75)' : 'rgba(200,0,0,0.75)'
            );
        } catch (err) {
            console.error('Ошибка сохранения:', err);
        }
    }

    /** Загрузить сущность */
    async function load() {
        if (!entityId || mode === 'world') return;

        const API_URL = mode === 'asset'
            ? `/api/v1/assets/${entityId}/`
            : `/api/v1/tools/${entityId}/`;

        try {
            const res = await fetch(API_URL);
            const data = await res.json();

            document.getElementById('entity-name').value = data.name || '';
            document.getElementById('entity-desc').value = data.description || '';

            const childrenSource = mode === 'asset'
                ? (data.data?.children || [])
                : (data.default_params?.children || (data.default_params?.geometry ? [data.default_params] : []));

            childrenSource.forEach((child) => {
                const pos = child.position
                    ? new BABYLON.Vector3(child.position[0], child.position[1], child.position[2])
                    : new BABYLON.Vector3((Math.random() - 0.5) * 2, 0.5, (Math.random() - 0.5) * 2);
                om.createGeometry(
                    child.geometry || 'BoxGeometry',
                    `Create${(child.geometry || 'BoxGeometry').replace('Geometry', '')}`,
                    child, null, child.color, pos
                );
                updateChildrenList();
            });

            setStatus(`📂 ${data.name}`);
        } catch (err) {
            console.error('Ошибка загрузки:', err);
            setStatus('⚠️ Не загружен');
        }
    }

    return { scheduleSave, save, load };
}