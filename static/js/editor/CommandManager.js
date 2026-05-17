// static/js/editor/CommandManager.js
// ==============================================================================
// UNDO/REDO менеджер
// ==============================================================================

export class CommandManager {
    constructor() {
        this.history = [];
        this.index = -1;
    }

    execute(command) {
        // Обрезаем историю после текущей позиции
        this.history = this.history.slice(0, this.index + 1);

        // Выполняем команду
        command.execute();

        // Добавляем в историю
        this.history.push(command);
        this.index++;

        this._updateUI();
        console.log(`✅ Выполнено: ${command.constructor.name}, история: ${this.index + 1}/${this.history.length}`);
    }

    undo() {
        if (this.index < 0) return false;

        const command = this.history[this.index];
        command.undo();
        this.index--;

        this._updateUI();
        console.log(`↩️ Отменено: ${command.constructor.name}`);
        return true;
    }

    redo() {
        if (this.index + 1 >= this.history.length) return false;

        this.index++;
        const command = this.history[this.index];
        command.execute();

        this._updateUI();
        console.log(`↪️ Повторено: ${command.constructor.name}`);
        return true;
    }

    canUndo() {
        return this.index >= 0;
    }

    canRedo() {
        return this.index + 1 < this.history.length;
    }

    _updateUI() {
        const undoBtn = document.getElementById('undo-btn');
        const redoBtn = document.getElementById('redo-btn');

        if (undoBtn) {
            undoBtn.disabled = !this.canUndo();
            undoBtn.style.opacity = this.canUndo() ? '1' : '0.5';
        }
        if (redoBtn) {
            redoBtn.disabled = !this.canRedo();
            redoBtn.style.opacity = this.canRedo() ? '1' : '0.5';
        }
    }
}