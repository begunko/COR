// static/js/editor.js — ЕДИНЫЙ РЕДАКТОР БЕЗ ПРОВЕРОК
import * as BABYLON from "./core/BabylonBridge.js";
import { Config } from "./core/Config.js";
import { BabylonSceneManager } from "./core/BabylonScene.js";
import { ObjectManager } from "./core/ObjectManager.js";
import { RealtimeSync } from "./core/RealtimeSync.js";
import { BabylonToolbar } from "./editor/BabylonToolbar.js";
import { createSaveManager } from "./editor/SaveManager.js";
import { createInspectorPanel } from "./editor/InspectorPanel.js";
import { initKeyboard } from "./editor/Keyboard.js";
import { AIGenerator } from "./ai/AIGenerator.js";

const MODE = Config.entityType;
const ENTITY_ID = Config.entityId;

console.log(`🎮 COR Editor — сущность: ${MODE}/${ENTITY_ID}`);

// ========== СЦЕНА ==========
const sm = new BabylonSceneManager();
sm.init();
const scene = sm.scene;

const viewportDiv = document.getElementById("viewport");
if (viewportDiv && sm.canvas) {
  viewportDiv.appendChild(sm.canvas);
  sm.canvas.style.width = "100%";
  sm.canvas.style.height = "100%";
  sm.engine.resize();
}

// ========== МЕНЕДЖЕР ОБЪЕКТОВ ==========
const om = new ObjectManager(scene, sm.shadowGenerator);

// КОЛБЭК ПРИ ИЗМЕНЕНИИ ОБЪЕКТА
om.onObjectChanged = (mesh) => {
  if (sync) sync.sendUpdate(mesh);
  scheduleSave();
};

// ========== СТАТУС ==========
function setStatus(text, bg) {
  const el = document.getElementById("info");
  if (el) {
    el.textContent = text;
    if (bg) el.style.background = bg;
  }
}

// ========== ИНСПЕКТОР И ВЫДЕЛЕНИЕ ==========
let selected = null;
function getSelected() {
  return selected;
}

function deselectAll() {
  if (selected) {
    if (selected._savedColor && selected.material) {
      selected.material.albedoColor = selected._savedColor;
    }
    selected = null;
  }
  sm.gizmoManager.attachToMesh(null);
  if (inspector) inspector.updateInspector(null);
}

function selectMesh(mesh) {
  if (selected === mesh) return;
  deselectAll();
  selected = mesh;
  sm.gizmoManager.attachToMesh(mesh);
  if (inspector) inspector.updateInspector(mesh);
  if (mesh.material?.albedoColor) {
    mesh._savedColor = mesh.material.albedoColor.clone();
    mesh.material.albedoColor = new BABYLON.Color3(1, 0.6, 0);
  }
  scheduleSave();
}

const inspector = createInspectorPanel({
  om,
  getSelected: () => selected,
  onChildClick: (mesh) => selectMesh(mesh),
});

// Клик по объекту
scene.onPointerObservable.add((info) => {
  if (info.type !== BABYLON.PointerEventTypes.POINTERPICK) return;
  if (info.event.button !== 0) return;
  const p = info.pickInfo;
  if (p.hit && p.pickedMesh?.metadata && p.pickedMesh.name !== "ground") {
    selectMesh(p.pickedMesh);
  } else {
    deselectAll();
  }
}, BABYLON.PointerEventTypes.POINTERPICK);

// ========== АВТОСОХРАНЕНИЕ ==========
const saveMgr = createSaveManager({
  om,
  mode: MODE,
  entityId: ENTITY_ID,
  setStatus,
  updateChildrenList: () => inspector?.updateChildren(),
});

function scheduleSave() {
  if (MODE === "chunk" && sync) {
    sync.scheduleSave();
  } else {
    saveMgr.scheduleSave();
  }
}

// ========== СИНХРОНИЗАЦИЯ ==========
let sync = null;

// ========== AI ГЕНЕРАТОР (ДЛЯ ВСЕХ РЕЖИМОВ) ==========
let aiGenerator = null;

// Создаём AI генератор для всех режимов, где есть 3D сцена
// (chunk, asset, tool — везде есть Babylon сцена)
aiGenerator = new AIGenerator(om, sync, selectMesh, scheduleSave, setStatus);

const aiBtn = document.getElementById('ai-generate-btn');
if (aiBtn) {
    aiBtn.onclick = () => aiGenerator.open();
    aiBtn.style.display = 'flex';
    console.log('🤖 AI Генератор включен для режима:', MODE);
}

// Функции трансформации для разных типов сущностей
const getTransforms = () => {
  if (MODE === "asset") {
    return {
      extractChildren: (data) => data.data?.children || [],
      buildPayload: (name, description, children) => ({
        name,
        description,
        data: { children },
      }),
    };
  } else if (MODE === "tool") {
    return {
      extractChildren: (data) => {
        const params = data.default_params || {};
        if (params.geometry === "Group" && params.children)
          return params.children;
        if (params.geometry) return [params];
        return [];
      },
      buildPayload: (name, description, children) => ({
        name,
        description,
        default_params: { geometry: "Group", children },
      }),
    };
  } else {
    // chunk mode
    return {
      extractChildren: (data) => Object.values(data.objects || {}),
      buildPayload: (name, description, children) => ({
        name,
        description,
        objects: children,
        chunk_type: "full",
      }),
    };
  }
};

if (Config.wsUrl) {
  const transforms = getTransforms();
  sync = new RealtimeSync(om, setStatus, getSelected, deselectAll, transforms);
  sync.connect();
}

// ========== ТУЛБАР ==========
const toolbar = new BabylonToolbar(scene, sm, {
  onToolSelected: (tool) => {
    const params = tool.default_params || {};
    const geometry = params.geometry || "BoxGeometry";

    // Проверяем, не группа ли это
    if (geometry === "Group" && params.children) {
      const group = new BABYLON.TransformNode(
        `${tool.name}-${Date.now()}`,
        scene,
      );
      group.position.set(
        (Math.random() - 0.5) * 4,
        0,
        (Math.random() - 0.5) * 4,
      );
      group.metadata = {
        id: `${tool.name}-${Date.now()}`,
        type: "group",
        geometry: "Group",
        params: params,
      };

      params.children.forEach((childParams) => {
        const childGeom = childParams.geometry || "BoxGeometry";
        const method = `Create${childGeom.replace("Geometry", "")}`;
        const child = BABYLON.MeshBuilder[method](
          `child_${Date.now()}`,
          childParams,
          scene,
        );
        if (childParams.position) {
          child.position.set(
            childParams.position[0],
            childParams.position[1],
            childParams.position[2],
          );
        }
        child.material = new BABYLON.PBRMaterial(`mat_${Date.now()}`, scene);
        child.material.albedoColor = BABYLON.Color3.FromHexString(
          childParams.color || "#ff6600",
        );
        child.isPickable = true;
        child.setParent(group);
      });

      om.allObjects[group.metadata.id] = {
        mesh: group,
        metadata: group.metadata,
      };
      if (sync) sync.sendCreate(group);
      selectMesh(group);
    } else {
      const name = geometry.replace("Geometry", "");
      const method = `Create${name}`;
      const mesh = om.createGeometry(
        name,
        method,
        params,
        null,
        params.color,
        new BABYLON.Vector3(
          (Math.random() - 0.5) * 4,
          params.defaultY || 0.5,
          (Math.random() - 0.5) * 4,
        ),
      );
      if (sync) sync.sendCreate(mesh);
      selectMesh(mesh);
    }
    scheduleSave();
  },
  onDelete: () => {
    if (!selected) return;
    const id = selected.metadata?.id;
    if (sync) sync.sendDelete(id);
    om.removeObject(id);
    deselectAll();
    scheduleSave();
  },
  onStatusChange: setStatus,
});

toolbar.createWithoutGizmo = function () {
  this.gui =
    BABYLON.GUI.AdvancedDynamicTexture.CreateFullscreenUI("toolbar-ui");
  this._loadFromDatabase();
};
toolbar.createWithoutGizmo();

// ========== КЛАВИШИ ==========
function highlightGizmoButton(mode) {
  document
    .querySelectorAll("#inspector .cor-btn--icon[data-mode]")
    .forEach((b) => {
      b.classList.toggle("active", b.dataset.mode === mode);
    });
}

initKeyboard({
  sm,
  om,
  getSelected,
  deselectAll,
  updateChildren: () => inspector?.updateChildren(),
  scheduleSave,
  highlightGizmoButton,
});

// ========== ЗАГРУЗКА ПРИ СТАРТЕ ==========
if (MODE !== "chunk") {
  saveMgr.load();
}

// ========== КНОПКА УДАЛЕНИЯ ==========
document.getElementById("delete-insp-btn")?.addEventListener("click", () => {
  if (!selected) return;
  const id = selected.metadata?.id;
  if (sync) sync.sendDelete(id);
  om.removeObject(id);
  deselectAll();
  if (inspector) inspector.updateChildren();
  scheduleSave();
});

// ========== ГИЗМО-КНОПКИ ==========
document
  .querySelectorAll("#inspector .cor-btn--icon[data-mode]")
  .forEach((btn) => {
    btn.addEventListener("click", () => {
      document
        .querySelectorAll("#inspector .cor-btn--icon[data-mode]")
        .forEach((b) => {
          b.classList.toggle("active", b.dataset.mode === btn.dataset.mode);
        });
      sm.setGizmoMode(btn.dataset.mode);
    });
  });

// ========== СВОРАЧИВАНИЕ ПАНЕЛЕЙ ==========
document
  .getElementById("collapse-outliner-btn")
  ?.addEventListener("click", () => {
    const el = document.getElementById("outliner");
    if (el) el.style.display = el.style.display === "none" ? "" : "none";
  });

document
  .getElementById("collapse-inspector-btn")
  ?.addEventListener("click", () => {
    const el = document.getElementById("inspector");
    if (el) el.style.display = el.style.display === "none" ? "" : "none";
  });

setStatus("🎮 COR Ready");
console.log(`🚀 COR Editor запущен (mode: ${MODE})`);
