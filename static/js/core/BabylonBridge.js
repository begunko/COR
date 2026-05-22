/**
 * ============================================================================
 * ФАЙЛ: static/js/core/BabylonBridge.js
 * ============================================================================
 * МОСТ ДЛЯ BABYLON.JS — абстракция над глобальным объектом BABYLON
 * ============================================================================
 * 
 * ЗАЧЕМ ЭТОТ ФАЙЛ:
 *   - Изоляция зависимости от Babylon.js
 *   - Единый импорт для всех модулей
 *   - Удобный экспорт только нужных классов
 *   - Легкая замена/мокирование при тестировании
 * 
 * ПОЧЕМУ ОН УСТРОЕН ТАК:
 *   - Babylon.js загружается через CDN (глобальный window.BABYLON)
 *   - Вместо window.BABYLON.Vector3 везде импортируем { Vector3 }
 *   - Проверка наличия библиотеки при старте
 *   - Если Babylon не загружен — раннее обнаружение проблемы
 * 
 * ОТКУДА БЕРЁТСЯ BABYLON:
 *   - Из CDN в templates/editor/includes/scripts.html
 *   - Сначала загружается сам Babylon, потом GUI, потом GridMaterial
 * 
 * КУДА ИДЁТ:
 *   - Во все модули, работающие с 3D (ObjectManager, BabylonScene и т.д.)
 * ============================================================================
 */

/**
 * ПРАВИЛА РАЗРАБОТКИ ДЛЯ ЭТОГО ФАЙЛА
 * ============================================================================
 * 1. НИКАКОЙ бизнес-логики — только экспорт Babylon-классов
 * 2. Если класс не используется — НЕ экспортируем
 * 3. При добавлении нового класса — добавляем сюда и только потом используем
 * 4. В случае отсутствия BABYLON — падаем громко и понятно
 * ============================================================================
 */

// Проверяем, загружен ли Babylon.js
const B = window.BABYLON;
if (!B) {
    console.error('❌ CRITICAL: BABYLON не загружен! Проверь подключение CDN в scripts.html');
    throw new Error('Babylon.js is required but not loaded');
}

// ===== ОСНОВНЫЕ КЛАССЫ ДВИЖКА =====
export const Engine = B.Engine;
export const Scene = B.Scene;
export const AbstractMesh = B.AbstractMesh;
export const Mesh = B.Mesh;
export const TransformNode = B.TransformNode;

// ===== КАМЕРЫ =====
export const ArcRotateCamera = B.ArcRotateCamera;
export const FreeCamera = B.FreeCamera;
export const UniversalCamera = B.UniversalCamera;

// ===== ОСВЕЩЕНИЕ =====
export const HemisphericLight = B.HemisphericLight;
export const DirectionalLight = B.DirectionalLight;
export const PointLight = B.PointLight;
export const SpotLight = B.SpotLight;

// ===== ВЕКТОРЫ И ЦВЕТА =====
export const Vector3 = B.Vector3;
export const Vector2 = B.Vector2;
export const Color3 = B.Color3;
export const Color4 = B.Color4;
export const Matrix = B.Matrix;

// ===== СОЗДАНИЕ ГЕОМЕТРИИ =====
export const MeshBuilder = B.MeshBuilder;

// ===== МАТЕРИАЛЫ =====
export const PBRMaterial = B.PBRMaterial;
export const StandardMaterial = B.StandardMaterial;
export const GridMaterial = B.GridMaterial;

// ===== ГИЗМО (редактирование) =====
export const GizmoManager = B.GizmoManager;
export const PointerDragBehavior = B.PointerDragBehavior;
export const UtilityLayerRenderer = B.UtilityLayerRenderer;

// ===== СОБЫТИЯ =====
export const PointerEventTypes = B.PointerEventTypes;

// ===== ТЕНИ =====
export const ShadowGenerator = B.ShadowGenerator;

// ===== GUI (интерфейс) =====
export const GUI = B.GUI;

// ===== ФИЗИКА =====
export const PhysicsImpostor = B.PhysicsImpostor;
export const HavokPlugin = B.HavokPlugin;

// ===== ВСПОМОГАТЕЛЬНЫЕ =====
export const SceneLoader = B.SceneLoader;
export const Tools = B.Tools;

/**
 * ПРОВЕРКА НАЛИЧИЯ НУЖНЫХ КЛАССОВ
 * 
 * Если какой-то класс отсутствует — предупреждаем,
 * но не падаем (может быть старая версия Babylon)
 */
const requiredClasses = ['Engine', 'Scene', 'Vector3', 'MeshBuilder'];
const missing = requiredClasses.filter(cls => !B[cls]);

if (missing.length > 0) {
    console.warn(`⚠️ Отсутствуют классы Babylon: ${missing.join(', ')}`);
    console.warn('   Возможно, загружена неполная версия библиотеки');
}

// Экспортируем всё как default для обратной совместимости
export default B;
