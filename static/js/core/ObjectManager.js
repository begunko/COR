// static/js/core/ObjectManager.js — ИСПРАВЛЕННАЯ ВЕРСИЯ
// ==============================================================================
// МЕНЕДЖЕР ОБЪЕКТОВ — создание, удаление, обновление объектов сцены
// Поддерживает: BoxGeometry, SphereGeometry, CylinderGeometry, Group, Empty
// ==============================================================================

import * as BABYLON from "./BabylonBridge.js";

export class ObjectManager {
  constructor(scene, shadowGenerator) {
    this.scene = scene;
    this.shadowGenerator = shadowGenerator;
    this.allObjects = {}; // { id: { mesh, metadata } }
    this.onObjectChanged = null; // callback(mesh) — вызывается при изменении
  }

  /**
   * Создать объект из геометрии
   */
  createGeometry(
    geometryName,
    methodName,
    params,
    id = null,
    color = null,
    position = null,
    rotation = null,
    scale = null,
  ) {

    // 🟢🟢🟢 ОТЛАДКА — ВСТАВИТЬ СЮДА 🟢🟢🟢
    console.log('🔧🔧🔧 createGeometry ВЫЗВАН 🔧🔧🔧');
    console.log('  📐 geometryName:', geometryName);
    console.log('  🏷️ methodName:', methodName);
    console.log('  📦 params (первые 500 символов):', JSON.stringify(params, null, 2).slice(0, 500));
    if (position) {
      console.log('  📍 position:', `x=${position.x}, y=${position.y}, z=${position.z}`);
    }
    if (rotation) {
      console.log('  🔄 rotation:', `x=${rotation.x}, y=${rotation.y}, z=${rotation.z}`);
    }
    if (scale) {
      console.log('  📏 scale:', `x=${scale.x}, y=${scale.y}, z=${scale.z}`);
    }
    console.log('  🆔 id:', id);
    console.log('  🎨 color:', color);
    console.log('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━');
    // 🟢🟢🟢 КОНЕЦ ОТЛАДКИ 🟢🟢🟢

    const meshId = id || `${geometryName}-${Date.now()}`;

    // ===== СПЕЦИАЛЬНЫЙ СЛУЧАЙ: Empty (пустой контейнер) =====
    if (geometryName === "Empty" || geometryName === "empty") {
      const node = new BABYLON.TransformNode(meshId, this.scene);
      if (position) node.position.copyFrom(position);
      if (rotation) node.rotation.copyFrom(rotation);
      if (scale) node.scaling.copyFrom(scale);
      node.metadata = {
        id: meshId,
        type: "empty",
        geometry: "Empty",
        color: color || "#888888",
        params: params || {},
      };
      this.allObjects[meshId] = { mesh: node, metadata: node.metadata };
      return node;
    }

    // ===== СПЕЦИАЛЬНЫЙ СЛУЧАЙ: Group (группа с детьми) =====
    if (geometryName === "Group" || geometryName === "group") {
      return this._createGroupFromParams(
        meshId,
        params,
        position,
        rotation,
        scale,
        color,
      );
    }

    // ===== МАППИНГ ГЕОМЕТРИЙ НА ПРАВИЛЬНЫЕ МЕТОДЫ BABYLON =====
    const geometryMapping = {
      ConeGeometry: {
        method: "CreateCylinder",
        paramsTransform: (p) => ({
          height: p.height || 1,
          diameterTop: 0,
          diameterBottom: (p.radius || 0.5) * 2,
          tessellation: p.segments || 32,
        }),
      },
      IcosahedronGeometry: {
        method: "CreatePolyhedron",
        paramsTransform: (p) => ({
          type: BABYLON.Mesh.ICOSAHEDRON,
          size: p.radius || 0.7,
        }),
      },
      CircleGeometry: {
        method: "CreateDisc",
        paramsTransform: (p) => ({
          radius: p.radius || 1,
          tessellation: p.segments || 32,
        }),
      },
    };

    if (geometryMapping[geometryName]) {
      const mapping = geometryMapping[geometryName];
      methodName = mapping.method;
      params = mapping.paramsTransform(params);
      geometryName = geometryName.replace("Geometry", "");
    }

    // Проверяем, существует ли метод в MeshBuilder
    if (typeof BABYLON.MeshBuilder[methodName] !== "function") {
      console.warn(
        `⚠️ Метод ${methodName} не найден. Создаю Box вместо ${geometryName}.`,
      );
      geometryName = "Box";
      methodName = "CreateBox";
      params = { size: 1 };
    }

    let mesh;
    try {
      mesh = BABYLON.MeshBuilder[methodName](meshId, params, this.scene);
    } catch (err) {
      console.error(`❌ Ошибка создания ${geometryName}:`, err);
      mesh = BABYLON.MeshBuilder.CreateBox(meshId, { size: 1 }, this.scene);
    }

    // Материал
    if (!mesh.material) {
      mesh.material = new BABYLON.PBRMaterial(`mat_${meshId}`, this.scene);
    }
    const colorHex = color || this._randomColor();
    mesh.material.albedoColor = BABYLON.Color3.FromHexString(colorHex);
    mesh.material.roughness = params?.roughness ?? 0.3;
    mesh.material.metallic = params?.metalness ?? 0.1;

    // Дополнительные параметры материала (emissive для свечей, opacity для прозрачности)
    if (params?.emissive) {
      mesh.material.emissiveColor = BABYLON.Color3.FromHexString(
        params.emissive,
      );
      mesh.material.emissiveIntensity = params.emissiveIntensity || 0.5;
    }
    if (params?.opacity !== undefined && params.opacity < 1) {
      mesh.material.transparencyMode =
        BABYLON.PBRMaterial.PBRMATERIAL_ALPHABLEND;
      mesh.material.alpha = params.opacity;
    }

    // Тени
    if (this.shadowGenerator && mesh.name !== "ground") {
      this.shadowGenerator.addShadowCaster(mesh, true);
      mesh.receiveShadows = true;
    }

    // Трансформация
    if (position) mesh.position.copyFrom(position);
    if (rotation) mesh.rotation.copyFrom(rotation);
    if (scale) mesh.scaling.copyFrom(scale);

    // Метаданные
    mesh.metadata = {
      id: meshId,
      type: "geometry",
      geometry: geometryName,
      method: methodName,
      params: { ...params },
      color: colorHex,
    };
    mesh.isPickable = true;

    // Drag & Drop
    this._addDragBehavior(mesh);

    this.allObjects[meshId] = { mesh, metadata: mesh.metadata };
    return mesh;
  }

  /**
   * Создать группу из params (рекурсивно обрабатывает детей)
   */
  _createGroupFromParams(groupId, params, position, rotation, scale, color) {
    const group = new BABYLON.TransformNode(groupId, this.scene);

    if (position) group.position.copyFrom(position);
    if (rotation) group.rotation.copyFrom(rotation);
    if (scale) group.scaling.copyFrom(scale);

    group.metadata = {
      id: groupId,
      type: "group",
      geometry: "Group",
      color: color || params?.color || "#ff6600",
      params: params || {},
    };

    // Создаём дочерние элементы
    const children = params?.children || [];
    children.forEach((child, index) => {
      const childId = `${groupId}_child_${index}`;
      const childGeometry = child.geometry || "BoxGeometry";

      // Определяем позицию
      let childPos = null;
      if (child.position) {
        if (Array.isArray(child.position)) {
          childPos = new BABYLON.Vector3(
            child.position[0] || 0,
            child.position[1] || 0,
            child.position[2] || 0,
          );
        } else {
          childPos = new BABYLON.Vector3(
            child.position.x || 0,
            child.position.y || 0,
            child.position.z || 0,
          );
        }
      }

      // Определяем поворот
      let childRot = null;
      if (child.rotation) {
        if (Array.isArray(child.rotation)) {
          childRot = new BABYLON.Vector3(
            child.rotation[0] || 0,
            child.rotation[1] || 0,
            child.rotation[2] || 0,
          );
        } else {
          childRot = new BABYLON.Vector3(
            child.rotation.x || 0,
            child.rotation.y || 0,
            child.rotation.z || 0,
          );
        }
      }

      // Определяем масштаб
      let childScale = null;
      if (child.scale) {
        if (Array.isArray(child.scale)) {
          childScale = new BABYLON.Vector3(
            child.scale[0] || 1,
            child.scale[1] || 1,
            child.scale[2] || 1,
          );
        } else {
          childScale = new BABYLON.Vector3(
            child.scale.x || 1,
            child.scale.y || 1,
            child.scale.z || 1,
          );
        }
      }

      // Метод для создания меша (уже обрабатывает Empty и Group рекурсивно)
      const methodName = `Create${childGeometry.replace("Geometry", "")}`;

      const childMesh = this.createGeometry(
        childGeometry,
        methodName,
        child,
        childId,
        child.color,
        childPos,
        childRot,
        childScale,
      );

      if (childMesh) {
        childMesh.setParent(group);
      }
    });

    this.allObjects[groupId] = { mesh: group, metadata: group.metadata };
    return group;
  }

  /**
   * Создать объект из загруженных данных (восстановление после F5)
   */
  createFromData(id, data) {
    if (!data) {
      console.warn("⚠️ createFromData: нет данных для", id);
      return null;
    }

    const meta = data.params || {};
    let geometry = meta.geometry || data.type || "BoxGeometry";
    let method =
      meta.method || data.method || `Create${geometry.replace("Geometry", "")}`;

    // Позиция
    const pos = new BABYLON.Vector3(
      data.position?.x || 0,
      data.position?.y || 0,
      data.position?.z || 0,
    );
    const rot = data.rotation
      ? new BABYLON.Vector3(data.rotation.x, data.rotation.y, data.rotation.z)
      : null;
    const scl = data.scale
      ? new BABYLON.Vector3(data.scale.x, data.scale.y, data.scale.z)
      : null;
    const color = meta.color || data.color;

    // Пустые объекты и группы обрабатываются в createGeometry
    return this.createGeometry(
      geometry,
      method,
      meta.params || meta,
      id,
      color,
      pos,
      rot,
      scl,
    );
  }

  /**
   * Обновить позицию/поворот/масштаб существующего объекта
   */
  updateObject(id, position, rotation, scale) {
    const entry = this.allObjects[id];
    if (!entry) return;

    if (position) entry.mesh.position.copyFrom(position);
    if (rotation) entry.mesh.rotation.copyFrom(rotation);
    if (scale) entry.mesh.scaling.copyFrom(scale);
  }

  /**
   * Удалить объект
   */
  removeObject(id) {
    const entry = this.allObjects[id];
    if (entry) {
      entry.mesh.dispose();
      delete this.allObjects[id];
    }
  }

  /**
   * Получить данные всех объектов для сохранения
   */
  getAllObjectsData() {
    const data = {};
    for (const [id, entry] of Object.entries(this.allObjects)) {
      const m = entry.mesh;
      data[id] = {
        color: m.metadata?.color || "#ff6600",
        position: {
          x: +m.position.x.toFixed(3),
          y: +m.position.y.toFixed(3),
          z: +m.position.z.toFixed(3),
        },
        rotation: {
          x: +m.rotation.x.toFixed(3),
          y: +m.rotation.y.toFixed(3),
          z: +m.rotation.z.toFixed(3),
        },
        scale: {
          x: +m.scaling.x.toFixed(3),
          y: +m.scaling.y.toFixed(3),
          z: +m.scaling.z.toFixed(3),
        },
        type: m.metadata?.geometry || "Box",
        params: m.metadata?.params || {},
      };
    }
    return data;
  }

  /**
   * Экспорт для синхронизации
   */
  getSyncData(mesh) {
    return {
      id: mesh.metadata?.id,
      position: mesh.position,
      rotation: mesh.rotation,
      scale: mesh.scaling,
      metadata: mesh.metadata,
    };
  }

  // ==================== ПРИВАТНЫЕ ====================

  _addDragBehavior(mesh) {
    try {
      const drag = new BABYLON.PointerDragBehavior({
        dragPlaneNormal: new BABYLON.Vector3(0, 1, 0),
      });
      drag.moveAttached = false;
      mesh.addBehavior(drag);

      drag.onDragObservable.add(() => {
        if (this.onObjectChanged) this.onObjectChanged(mesh);
      });

      drag.onDragEndObservable.add(() => {
        if (this.onObjectChanged) this.onObjectChanged(mesh);
      });
    } catch (err) {
      console.warn("⚠️ Не удалось добавить DragBehavior:", err.message);
    }
  }

  _randomColor() {
    const h = Math.floor(Math.random() * 360);
    const s = 0.5 + Math.random() * 0.4;
    const l = 0.4 + Math.random() * 0.3;
    return this._hslToHex(h, s, l);
  }

  _hslToHex(h, s, l) {
    const a = s * Math.min(l, 1 - l);
    const f = (n) => {
      const k = (n + h / 30) % 12;
      return l - a * Math.max(Math.min(k - 3, 9 - k, 1), -1);
    };
    const toHex = (x) =>
      Math.round(x * 255)
        .toString(16)
        .padStart(2, "0");
    return `#${toHex(f(0))}${toHex(f(8))}${toHex(f(4))}`;
  }
}
