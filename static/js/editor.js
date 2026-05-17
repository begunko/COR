// static/js/editor.js — ЕДИНЫЙ РЕДАКТОР ДЛЯ ВСЕХ РЕЖИМОВ
import * as BABYLON from './core/BabylonBridge.js';
import { Config } from './core/Config.js';
import { BabylonSceneManager } from './core/BabylonScene.js';
import { ObjectManager } from './core/ObjectManager.js';
import { RealtimeSync } from './core/RealtimeSync.js';
import { BabylonToolbar } from './editor/BabylonToolbar.js';
import { createSaveManager } from './editor/SaveManager.js';
import { createInspectorPanel } from './editor/InspectorPanel.js';
import { initKeyboard } from './editor/Keyboard.js';
// Создаём Undo/Redo менеджер
import { CommandManager } from './editor/CommandManager.js';
import { CreateCommand } from './commands/CreateCommand.js';
import { DeleteCommand } from './commands/DeleteCommand.js';

// ========== РЕЖИМ ==========
const MODE = Config.entityType;   // 'chunk' | 'asset' | 'tool' | ...
const ENTITY_ID = Config.entityId;
console.log(`🎮 COR Editor — сущность: ${MODE}/${ENTITY_ID}`);

// ========== СЦЕНА ==========
const sm = new BabylonSceneManager();
sm.init();
const scene = sm.scene;

const viewportDiv = document.getElementById('viewport');
if (viewportDiv && sm.canvas) {
    viewportDiv.appendChild(sm.canvas);
    sm.canvas.style.width = '100%';
    sm.canvas.style.height = '100%';
    sm.engine.resize();
}

// ========== МЕНЕДЖЕР ОБЪЕКТОВ ==========
const om = new ObjectManager(scene, sm.shadowGenerator);

// ========== СТАТУС ==========
function setStatus(text, bg) {
    const el = document.getElementById('info');
    if (!el) return;
    el.textContent = text;
    if (bg) el.style.background = bg;
}

// ========== ИНСПЕКТОР ==========
const inspector = createInspectorPanel({
    om,
    getSelected: () => selected,
    onChildClick: (mesh) => selectMesh(mesh)
});

// ========== АВТОСОХРАНЕНИЕ ==========
const saveMgr = createSaveManager({
    om, mode: MODE, entityId: ENTITY_ID, setStatus,
    updateChildrenList: () => inspector.updateChildren()
});

// ========== ВЫДЕЛЕНИЕ ==========
let selected = null;
function getSelected() { return selected; }

scene.onPointerObservable.add((info) => {
    if (info.type !== BABYLON.PointerEventTypes.POINTERPICK) return;
    if (info.event.button !== 0) return;
    const p = info.pickInfo;
    if (p.hit && p.pickedMesh?.metadata && p.pickedMesh.name !== 'ground') selectMesh(p.pickedMesh);
    else deselectAll();
}, BABYLON.PointerEventTypes.POINTERPICK);

function selectMesh(mesh) {
    if (selected === mesh) return;
    deselectAll();
    selected = mesh;
    sm.gizmoManager.attachToMesh(mesh);
    inspector.updateInspector(mesh);
    if (mesh.material?.albedoColor) {
        mesh._savedColor = mesh.material.albedoColor.clone();
        mesh.material.albedoColor = new BABYLON.Color3(1, 0.6, 0);
    }
    scheduleSave();
}

function deselectAll() {
    if (selected) {
        if (selected._savedColor) selected.material.albedoColor = selected._savedColor;
        selected = null;
    }
    sm.gizmoManager.attachToMesh(null);
    inspector.updateInspector(null);
}

// Переопределяем createGeometry чтобы обновлять список
const originalCreateGeometry = om.createGeometry.bind(om);
om.createGeometry = function (...args) {
    const mesh = originalCreateGeometry(...args);
    inspector.updateChildren();
    return mesh;
};

// ========== СИНХРОНИЗАЦИЯ (ВСЕ РЕЖИМЫ) ==========
let sync = null;
if (Config.wsUrl) {
    sync = new RealtimeSync(om, setStatus, getSelected, deselectAll);
    sync.connect();
}

// ========== ТУЛБАР (ВСЕ РЕЖИМЫ) ==========
const toolbar = new BabylonToolbar(scene, sm, {
    onToolSelected: (tool) => {
        const params = tool.default_params || {};
        const geometry = params.geometry || 'BoxGeometry';

        if (geometry === 'Group' && params.children) {
            const group = new BABYLON.TransformNode(`${tool.name}-${Date.now()}`, scene);
            group.position.set((Math.random() - 0.5) * 4, 0, (Math.random() - 0.5) * 4);
            group.metadata = { id: `${tool.name}-${Date.now()}`, type: 'group', geometry: 'Group', params };
            params.children.forEach(childParams => {
                const method = `Create${(childParams.geometry || 'BoxGeometry').replace('Geometry', '')}`;
                const child = BABYLON.MeshBuilder[method](`child_${Date.now()}`, childParams, scene);
                if (childParams.position) child.position.set(childParams.position[0], childParams.position[1], childParams.position[2]);
                child.material = new BABYLON.PBRMaterial(`mat_${Date.now()}`, scene);
                child.material.albedoColor = BABYLON.Color3.FromHexString(childParams.color || '#ff6600');
                child.isPickable = true;
                child.setParent(group);
            });
            om.allObjects[group.metadata.id] = { mesh: group, metadata: group.metadata };
            if (sync) sync.sendCreate(group);
            selectMesh(group);
        } else {
            const name = geometry.replace('Geometry', '');
            const method = `Create${name}`;
            const mesh = om.createGeometry(name, method, params, null, params.color,
                new BABYLON.Vector3((Math.random() - 0.5) * 4, params.defaultY || 0.5, (Math.random() - 0.5) * 4));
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
    this.gui = BABYLON.GUI.AdvancedDynamicTexture.CreateFullscreenUI('toolbar-ui');
    this._loadFromDatabase();
};
toolbar.createWithoutGizmo();

// ========== АВТОСОХРАНЕНИЕ (единый вызов) ==========
function scheduleSave() {
    if (sync) sync.scheduleSave();
    else saveMgr.scheduleSave();
}

// ========== КЛАВИШИ ==========
initKeyboard({
    sm, om,
    getSelected,
    deselectAll,
    updateChildren: () => inspector.updateChildren(),
    scheduleSave,
    highlightGizmoButton
});

// ========== ЗАГРУЗКА ПРИ СТАРТЕ ==========
if (MODE !== 'chunk') {
    saveMgr.load();
}

// ========== УДАЛЕНИЕ (кнопка) ==========
document.getElementById('delete-insp-btn')?.addEventListener('click', () => {
    if (!selected) return;
    const id = selected.metadata?.id;
    if (sync) sync.sendDelete(id);
    om.removeObject(id);
    deselectAll();
    inspector.updateChildren();
    scheduleSave();
});

// ========== UI: Гизмо-кнопки ==========
function highlightGizmoButton(mode) {
    document.querySelectorAll('#inspector .cor-btn--icon[data-mode]').forEach(b => {
        b.classList.toggle('active', b.dataset.mode === mode);
    });
}

document.querySelectorAll('#inspector .cor-btn--icon[data-mode]').forEach(btn => {
    btn.addEventListener('click', () => {
        highlightGizmoButton(btn.dataset.mode);
        sm.setGizmoMode(btn.dataset.mode);
    });
});

// ========== UI: Сворачивание панелей ==========
document.getElementById('collapse-outliner-btn')?.addEventListener('click', () => {
    const el = document.getElementById('outliner');
    if (el) el.style.display = el.style.display === 'none' ? '' : 'none';
});

document.getElementById('collapse-inspector-btn')?.addEventListener('click', () => {
    const el = document.getElementById('inspector');
    if (el) el.style.display = el.style.display === 'none' ? '' : 'none';
});

// ========== СТАРТ ==========
setStatus('🎮 COR Ready');
console.log(`🚀 COR Editor запущен (mode: ${MODE})`);