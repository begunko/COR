// static/js/commands/DeleteCommand.js
// ==============================================================================
// КОМАНДА УДАЛЕНИЯ ОБЪЕКТА
// ==============================================================================

import * as BABYLON from '../core/BabylonBridge.js';

export class DeleteCommand {
    constructor(om, mesh, sync) {
        this.om = om;
        this.mesh = mesh;
        this.meshId = mesh?.metadata?.id;
        this.sync = sync;
        this.savedData = null;
    }

    execute() {
        // Сохраняем данные перед удалением
        if (this.mesh && !this.savedData) {
            this.savedData = {
                geometry: this.mesh.metadata?.geometry,
                method: this.mesh.metadata?.method,
                params: this.mesh.metadata?.params,
                color: this.mesh.metadata?.color,
                position: this.mesh.position.clone(),
            };
        }

        this.om.removeObject(this.meshId);
        if (this.sync) {
            this.sync.sendDelete(this.meshId);
        }
    }

    undo() {
        if (this.savedData) {
            const newMesh = this.om.createGeometry(
                this.savedData.geometry,
                this.savedData.method,
                this.savedData.params,
                this.meshId,
                this.savedData.color,
                this.savedData.position
            );
            if (this.sync && newMesh) {
                this.sync.sendCreate(newMesh);
            }
        }
    }
}