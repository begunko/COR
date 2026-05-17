// static/js/editor/SaveManager.js
// Автосохранение для всех режимов
import * as BABYLON from "../core/BabylonBridge.js";
/**
 * @param {Object} opts
 * @param {Object} opts.om - ObjectManager
 * @param {string} opts.mode - 'world' | 'asset' | 'tool'
 * @param {string} opts.entityId - UUID сущности
 * @param {Function} opts.setStatus - вывод в info-строку
 * @param {Function} opts.updateChildrenList - обновление списка children
 */
export function createSaveManager({
  om,
  mode,
  entityId,
  setStatus,
  updateChildrenList,
}) {
  let saveTimer = null;

  /** Запланировать автосохранение с debounce 2 сек */
  function scheduleSave() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => save(), 2000);
  }

  /** Сохранить все объекты */
  async function save() {
    // Мир сохраняется через WebSocket (RealtimeSync), здесь не трогаем
    if (mode === "world") return;
    if (!entityId) return;

    const children = Object.values(om.allObjects).map((entry) => ({
      name: entry.params?.name || "object",
      geometry: entry.params?.geometry || "BoxGeometry",
      color: entry.params?.color || "#ff6600",
      position: [
        +entry.mesh.position.x.toFixed(3),
        +entry.mesh.position.y.toFixed(3),
        +entry.mesh.position.z.toFixed(3),
      ],
      rotation: [
        +entry.mesh.rotation.x.toFixed(3),
        +entry.mesh.rotation.y.toFixed(3),
        +entry.mesh.rotation.z.toFixed(3),
      ],
      scale: [
        +entry.mesh.scaling.x.toFixed(3),
        +entry.mesh.scaling.y.toFixed(3),
        +entry.mesh.scaling.z.toFixed(3),
      ],
      roughness: entry.params?.roughness ?? 0.3,
      metalness: entry.params?.metalness ?? 0.1,
    }));

    const payload = {
      name: document.getElementById("entity-name")?.value || "Без имени",
      description: document.getElementById("entity-desc")?.value || "",
    };

    if (mode === "asset") payload.data = { children };
    else if (mode === "tool")
      payload.default_params = { geometry: "Group", children };

    const API_URL =
      mode === "asset"
        ? `/api/v1/assets/${entityId}/`
        : `/api/v1/tools/${entityId}/`;

    try {
      const res = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      setStatus(
        data.status === "ok"
          ? "💾 Сохранено"
          : `❌ ${data.error || res.status}`,
        data.status === "ok" ? "rgba(0,150,0,0.75)" : "rgba(200,0,0,0.75)",
      );
    } catch (err) {
      console.error("Ошибка сохранения:", err);
    }
  }

  /** Загрузить сущность */
  async function load() {
    if (!entityId || mode === "world") return;

    const API_URL =
      mode === "asset"
        ? `/api/v1/assets/${entityId}/`
        : `/api/v1/tools/${entityId}/`;

    try {
      const res = await fetch(API_URL);
      const data = await res.json();

      document.getElementById("entity-name").value = data.name || "";
      document.getElementById("entity-desc").value = data.description || "";

      // Получаем список детей из правильного места
      let childrenSource = [];
      if (mode === "asset") {
        childrenSource = data.data?.children || [];
      } else {
        const params = data.default_params || {};
        if (params.geometry === "Group" && params.children) {
          childrenSource = params.children;
        } else if (params.geometry) {
          childrenSource = [params];
        }
      }

      // === ИСПРАВЛЕННЫЙ ЦИКЛ — СОХРАНЯЕМ ОРИГИНАЛЬНЫЕ КООРДИНАТЫ ===
      childrenSource.forEach((child) => {
        const geometry = child.geometry || "BoxGeometry";
        const method = `Create${geometry.replace("Geometry", "")}`;

        // Собираем параметры
        const params = {
          geometry: geometry,
          color: child.color || "#ff6600",
          ...child,
          position: undefined,
          rotation: undefined,
          scale: undefined,
        };

        // ===== ВАЖНО: ТОЧНО СОХРАНЯЕМ ПОЗИЦИЮ ИЗ JSON =====
        let positionVec = null;
        if (child.position) {
          if (Array.isArray(child.position)) {
            // Сохраняем ВСЕ координаты как есть, без подмены Y!
            positionVec = new BABYLON.Vector3(
              child.position[0] || 0,
              child.position[1] || 0, // ← Теперь НЕ затираем 0.5!
              child.position[2] || 0,
            );
          } else if (child.position.x !== undefined) {
            positionVec = new BABYLON.Vector3(
              child.position.x,
              child.position.y || 0,
              child.position.z,
            );
          }
        }

        // Если позиция НЕ задана в JSON — ставим в (0,0,0), а НЕ рандом!
        if (!positionVec) {
          positionVec = new BABYLON.Vector3(0, 0, 0);
        }

        // Создаём объект
        const mesh = om.createGeometry(
          geometry,
          method,
          params,
          null,
          child.color,
          positionVec, // ← Передаём правильную позицию!
        );

        // Применяем поворот (если есть)
        if (mesh && child.rotation) {
          if (Array.isArray(child.rotation)) {
            mesh.rotation.set(
              child.rotation[0] || 0,
              child.rotation[1] || 0,
              child.rotation[2] || 0,
            );
          } else {
            mesh.rotation.set(
              child.rotation.x || 0,
              child.rotation.y || 0,
              child.rotation.z || 0,
            );
          }
        }

        // Применяем масштаб (если есть)
        if (mesh && child.scale) {
          if (Array.isArray(child.scale)) {
            mesh.scaling.set(
              child.scale[0] || 1,
              child.scale[1] || 1,
              child.scale[2] || 1,
            );
          } else {
            mesh.scaling.set(
              child.scale.x || 1,
              child.scale.y || 1,
              child.scale.z || 1,
            );
          }
        }

        if (mesh && updateChildrenList) {
          updateChildrenList();
        }
      });

      setStatus(`📂 ${data.name}`);
    } catch (err) {
      console.error("❌ Ошибка загрузки:", err);
      setStatus("⚠️ Не загружен");
    }
  }

  return { scheduleSave, save, load };
}
