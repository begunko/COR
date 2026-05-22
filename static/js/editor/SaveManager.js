/**
 * ============================================================================
 * ФАЙЛ: static/js/editor/SaveManager.js
 * ============================================================================
 * ПРАВИЛА РАЗРАБОТКИ ДЛЯ ЭТОГО ФАЙЛА
 * ============================================================================
 * 1. НЕ ЗНАЕТ про типы сущностей
 * 2. Получает функции extractChildren и buildPayload извне
 * 3. Только загрузка, сохранение, debounce
 * ============================================================================
 */

import { loadEntity, saveEntity } from '../api/entityApi.js';

export function createSaveManager({ om, loadUrl, saveUrl, extractChildren, buildPayload, setStatus, updateChildrenList }) {
  let saveTimer = null;
  let isLoading = false;

  function scheduleSave() {
    if (isLoading || !saveUrl) return;
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => save(), 2000);
  }

  async function save() {
    if (isLoading) return;

    const data = om.getAllObjectsData();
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
    const payload = buildPayload(name, description, children);

    const result = await saveEntity(saveUrl, payload);

    if (result.status === 'ok') {
      setStatus('💾 Сохранено');
      setTimeout(() => setStatus('🟢 Готово'), 1500);
    } else {
      setStatus(`❌ ${result.error || 'Ошибка'}`);
    }
  }

  async function load() {
    if (!loadUrl) return;

    isLoading = true;
    setStatus('📂 Загрузка...');

    try {
      const entityData = await loadEntity(loadUrl);
      if (!entityData) throw new Error('Нет данных');

      const nameInput = document.getElementById('entity-name');
      const descInput = document.getElementById('entity-desc');
      if (nameInput) nameInput.value = entityData.name || '';
      if (descInput) descInput.value = entityData.description || '';

      for (const id of Object.keys(om.allObjects)) {
        om.removeObject(id);
      }

      const children = extractChildren(entityData);
      children.forEach((child, index) => {
        const objData = childToObjectData(child, index);
        om.createFromData(`obj_${index}`, objData);
      });

      setStatus(`📂 ${entityData.name || 'Загружено'}`);
      if (updateChildrenList) updateChildrenList();
    } catch (err) {
      console.error(err);
      setStatus('⚠️ Не загружен');
    } finally {
      isLoading = false;
    }
  }

  function childToObjectData(child, index) {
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

  return { scheduleSave, save, load };
}