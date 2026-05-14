// static/js/editor/Keyboard.js
// Горячие клавиши редактора

/**
 * @param {Object} opts
 * @param {Object} opts.sm - BabylonSceneManager
 * @param {Object} opts.om - ObjectManager
 * @param {Function} opts.getSelected - получить выделенный объект
 * @param {Function} opts.deselectAll - снять выделение
 * @param {Function} opts.updateChildren - обновить список children
 * @param {Function} opts.scheduleSave - запланировать сохранение
 * @param {Function} opts.highlightGizmoButton - подсветить кнопку гизмо
 */
export function initKeyboard({ sm, om, getSelected, deselectAll, updateChildren, scheduleSave, highlightGizmoButton }) {

    window.addEventListener('keydown', e => {
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

        const k = e.key.toLowerCase();
        const selected = getSelected();

        // Гизмо
        const gizmoMap = { w: 'translate', e: 'rotate', r: 'scale' };
        if (gizmoMap[k]) {
            sm.setGizmoMode(gizmoMap[k]);
            highlightGizmoButton(gizmoMap[k]);
        }

        // Удаление
        if (k === 'delete' || k === 'backspace') {
            if (selected) {
                om.removeObject(selected.metadata?.id);
                deselectAll();
                updateChildren();
                scheduleSave();
            }
        }

        // Отмена выделения
        if (k === 'escape') deselectAll();
    });
}