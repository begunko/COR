// static/js/commands/CreateCommand.js
// ==============================================================================
// КОМАНДА СОЗДАНИЯ ОБЪЕКТА
// ==============================================================================

import * as BABYLON from '../core/BabylonBridge.js';

export class CreateCommand {
    constructor(om, geometry, method, params, color, position, sync) {
        this.om = om;
        this.geometry = geometry;
        this.method = method;
        this.params = params;
        this.color = color;
        this.position = position;
        this.sync = sync;
        this.createdMesh = null;
        this.createdId = null;
    }

    execute() {
        this.createdMesh = this.om.createGeometry(
            this.geometry, this.method, this.params,
            null, this.color, this.position
        );
        this.createdId = this.createdMesh?.metadata?.id;

        if (this.sync && this.createdMesh) {
            this.sync.sendCreate(this.createdMesh);
        }
    }

    undo() {
        if (this.createdId) {
            this.om.removeObject(this.createdId);
            if (this.sync) {
                this.sync.sendDelete(this.createdId);
            }
        }
    }
}