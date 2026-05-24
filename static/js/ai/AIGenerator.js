// static/js/ai/AIGenerator.js
// ==============================================================================
// AI ГЕНЕРАТОР 3D-ОБЪЕКТОВ
// ==============================================================================

import { Config } from "../core/Config.js";
import * as BABYLON from "../core/BabylonBridge.js";

export class AIGenerator {
  constructor(om, sync, selectMesh, scheduleSave, setStatus) {
    this.om = om;
    this.sync = sync;
    this.selectMesh = selectMesh;
    this.scheduleSave = scheduleSave;
    this.setStatus = setStatus;

    this.modal = null;
    this.overlay = null;
    this.promptInput = null;
    this.generateBtn = null;
    this.closeBtn = null;
    this.resultDiv = null;
    this.jsonOutput = null;

    this.initModal();
  }

  initModal() {
    this.modal = document.getElementById("ai-modal");
    this.overlay = document.getElementById("ai-overlay");
    this.promptInput = document.getElementById("ai-prompt");
    this.generateBtn = document.getElementById("ai-generate-execute");
    this.closeBtn = document.getElementById("ai-modal-close");
    this.resultDiv = document.getElementById("ai-result");
    this.jsonOutput = document.getElementById("ai-json-output");

    if (!this.modal) {
      console.warn("⚠️ AI модальное окно не найдено");
      return;
    }

    this.closeBtn?.addEventListener("click", () => this.close());
    this.overlay?.addEventListener("click", () => this.close());
    this.generateBtn?.addEventListener("click", () => this.generate());

    this.promptInput?.addEventListener("keypress", (e) => {
      if (e.key === "Enter") this.generate();
    });
  }

  open() {
    if (this.modal) {
      this.modal.style.display = "block";
      this.overlay.style.display = "block";
      if (this.promptInput) {
        this.promptInput.value = "";
        this.promptInput.focus();
      }
      if (this.resultDiv) this.resultDiv.style.display = "none";
    }
  }

  close() {
    if (this.modal) {
      this.modal.style.display = "none";
      this.overlay.style.display = "none";
    }
  }

  getEntityId() {
    if (Config && Config.entityId) {
      return Config.entityId;
    }
    const urlParts = window.location.pathname.split("/");
    if (urlParts.length >= 3) {
      return urlParts[urlParts.length - 1];
    }
    return null;
  }

  getEntityType() {
    return Config?.entityType || "chunk";
  }

  async generate() {
    const prompt = this.promptInput?.value.trim();
    if (!prompt) return;

    if (this.generateBtn) {
      this.generateBtn.disabled = true;
      this.generateBtn.textContent = "⏳ Генерация...";
    }

    try {
      const entityId = this.getEntityId();
      const entityType = this.getEntityType();

      let url;
      if (entityType === "chunk") {
        url = `/editor/api/chunk/${entityId}/ai/`;
      } else if (entityType === "asset") {
        url = `/editor/api/asset/${entityId}/ai/`;
      } else if (entityType === "tool") {
        url = `/editor/api/tool/${entityId}/ai/`;
      } else {
        url = `/editor/api/entity/${entityId}/ai/`;
      }

      const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, entity_type: entityType }),
      });
      const data = await response.json();

      if (data.status === "ok") {
        this.showResult(data.object);

        // Поддержка множественных объектов
        if (data.is_array && data.objects) {
          for (let i = 0; i < data.objects.length; i++) {
            const obj = data.objects[i];
            if (!obj.position) {
              obj.position = [
                (Math.random() - 0.5) * 6,
                obj.defaultY || 0.5,
                (Math.random() - 0.5) * 6,
              ];
            }
            this.createObject(obj);
          }
          if (this.setStatus) {
            this.setStatus(`✅ Создано ${data.objects.length} объектов!`);
          }
        } else {
          this.createObject(data.object);
          if (this.setStatus) {
            this.setStatus(`✅ ${data.object.geometry || "Объект"} создан!`);
          }
        }
        this.close();
      } else {
        if (this.setStatus) this.setStatus(`❌ ${data.error || "Ошибка"}`);
      }
    } catch (err) {
      console.error("AI ошибка:", err);
      if (this.setStatus) this.setStatus("❌ Ошибка AI генерации");
    } finally {
      if (this.generateBtn) {
        this.generateBtn.disabled = false;
        this.generateBtn.textContent = "✨ Сгенерировать";
      }
    }
  }

  showResult(objectData) {
    if (this.jsonOutput && this.resultDiv) {
      this.jsonOutput.textContent = JSON.stringify(objectData, null, 2);
      this.resultDiv.style.display = "block";
    }
  }

  createObject(params) {
    let geometry = params.geometry || "BoxGeometry";
    let name = geometry.replace("Geometry", "");
    let method = `Create${name}`;
    let createParams = { ...params };

    // Маппинг геометрий на правильные методы Babylon.js
    const geometryMap = {
      CircleGeometry: {
        name: "Disc",
        method: "CreateDisc",
        transform: (p) => ({
          radius: p.scale?.[0] / 2 || 0.5,
          tessellation: 32,
        }),
      },
      ConeGeometry: {
        name: "Cylinder",
        method: "CreateCylinder",
        transform: (p) => ({
          height: p.scale?.[1] || 1,
          diameterTop: 0,
          diameterBottom: (p.scale?.[0] || 0.5) * 2,
        }),
      },
      CylinderGeometry: {
        name: "Cylinder",
        method: "CreateCylinder",
        transform: (p) => ({
          height: p.scale?.[1] || 1,
          diameterTop: (p.scale?.[0] || 0.5) * 2,
          diameterBottom: (p.scale?.[2] || 0.5) * 2,
        }),
      },
      SphereGeometry: {
        name: "Sphere",
        method: "CreateSphere",
        transform: (p) => ({ diameter: (p.scale?.[0] || 0.5) * 2 }),
      },
      BoxGeometry: {
        name: "Box",
        method: "CreateBox",
        transform: (p) => ({
          width: p.scale?.[0] || 1,
          height: p.scale?.[1] || 1,
          depth: p.scale?.[2] || 1,
        }),
      },
    };

    const mapping = geometryMap[geometry];
    if (mapping) {
      name = mapping.name;
      method = mapping.method;
      createParams = mapping.transform(params);
    }

    console.log("🎨 createObject:", { geometry, name, method, createParams });

    try {
      const position = new BABYLON.Vector3(
        params.position?.[0] ?? (Math.random() - 0.5) * 4,
        params.position?.[1] ?? (params.defaultY || 0.5),
        params.position?.[2] ?? (Math.random() - 0.5) * 4,
      );

      const mesh = this.om.createGeometry(
        name,
        method,
        createParams,
        null,
        params.color,
        position,
      );

      if (this.sync) this.sync.sendCreate(mesh);
      if (this.selectMesh) this.selectMesh(mesh);
      if (this.scheduleSave) this.scheduleSave();

      return mesh;
    } catch (err) {
      console.error("❌ Ошибка создания объекта:", err);
      return null;
    }
  }
}
