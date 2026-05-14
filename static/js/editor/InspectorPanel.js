// static/js/editor/InspectorPanel.js
// Обновление HTML-панели инспектора и списка children

/**
 * @param {Object} opts
 * @param {Object} opts.om - ObjectManager (для updateChildrenList)
 * @param {Function} opts.getSelected - функция получения выделенного объекта
 * @param {Function} opts.onChildClick - callback при клике на элемент списка
 */
export function createInspectorPanel({ om, getSelected, onChildClick }) {

    /** Обновить правую панель инспектора */
    function updateInspector(mesh) {
        const propsDiv = document.getElementById('inspector-props');
        if (!propsDiv) return;

        if (!mesh) {
            propsDiv.innerHTML = '<div class="inspector-section"><div class="inspector-section-title">Ничего не выбрано</div></div>';
            return;
        }

        const meta = mesh.metadata || {};
        const pos = mesh.position;

        propsDiv.innerHTML = `
            <div class="inspector-section">
                <div class="inspector-section-title">📍 Позиция</div>
                <div class="inspector-row"><label>X</label><input type="text" value="${pos.x.toFixed(2)}" class="coord-input" disabled></div>
                <div class="inspector-row"><label>Y</label><input type="text" value="${pos.y.toFixed(2)}" class="coord-input" disabled></div>
                <div class="inspector-row"><label>Z</label><input type="text" value="${pos.z.toFixed(2)}" class="coord-input" disabled></div>
            </div>
            <div class="inspector-section">
                <div class="inspector-section-title">🎨 Материал</div>
                <div class="color-preview">
                    <div class="color-swatch" style="background:${meta.color || '#ff6600'};"></div>
                    <span>${meta.color || '#ff6600'}</span>
                </div>
            </div>
        `;
    }

    /** Обновить список children в левой панели */
    function updateChildren() {
        const list = document.getElementById('children-list');
        if (!list) return;
        list.innerHTML = '';
        const selected = getSelected();
        Object.entries(om.allObjects).forEach(([id, entry]) => {
            const div = document.createElement('div');
            div.className = 'child-item' + (selected === entry.mesh ? ' selected' : '');
            div.textContent = `${entry.metadata?.name || entry.params?.name || entry.metadata?.geometry || entry.params?.geometry || 'object'}`;
            div.onclick = () => onChildClick(entry.mesh);
            list.appendChild(div);
        });
    }

    return { updateInspector, updateChildren };
}