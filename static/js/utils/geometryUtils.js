// static/js/utils/geometryUtils.js
import * as BABYLON from "../core/BabylonBridge.js";

export function createGeometryFromChild(om, child, index, updateChildrenList) {
  let geometryName = child.geometry;

  if (!geometryName) {
    if (child.radius !== undefined || child.diameter !== undefined) {
      geometryName = "SphereGeometry";
    } else if (
      child.radiusTop !== undefined ||
      child.radiusBottom !== undefined ||
      child.height !== undefined
    ) {
      geometryName = "CylinderGeometry";
    } else if (child.width !== undefined || child.depth !== undefined) {
      geometryName = "BoxGeometry";
    } else {
      geometryName = "BoxGeometry";
    }
    console.warn(
      `⚠️ geometryUtils: у child нет поля geometry, определяю как ${geometryName}`,
    );
  }

  let methodName = `Create${geometryName.replace("Geometry", "")}`;

  if (geometryName === "CylinderGeometry" || geometryName === "ConeGeometry") {
    methodName = "CreateCylinder";
  }
  if (geometryName === "ConeGeometry") {
    child.radiusTop = 0;
    child.radiusBottom = child.radius || child.radiusBottom || 0.5;
  }

  console.log("🔧 geometryUtils: получил child:", {
    geometryName,
    methodName,
    hasRadius: child.radius !== undefined,
    hasHeight: child.height !== undefined,
    hasWidth: child.width !== undefined,
    hasScale: child.scale !== undefined,
    rawGeometry: child.geometry,
  });

  // 🟢🟢🟢 КЛЮЧЕВОЕ ИЗМЕНЕНИЕ 🟢🟢🟢
  // Если есть scale, используем его для определения размера
  let width = child.width;
  let height = child.height;
  let depth = child.depth;
  let radius = child.radius;

  if (child.scale && !width && !height && !depth && !radius) {
    // Для BoxGeometry: width, height, depth из scale
    if (geometryName === "BoxGeometry") {
      width = child.scale[0] || child.scale.x || 1;
      height = child.scale[1] || child.scale.y || 1;
      depth = child.scale[2] || child.scale.z || 1;
    }
    // Для SphereGeometry: radius из scale.x
    else if (geometryName === "SphereGeometry") {
      radius = (child.scale[0] || child.scale.x || 1) * 0.5;
    }
    // Для CylinderGeometry: radius и height из scale
    else if (
      geometryName === "CylinderGeometry" ||
      geometryName === "ConeGeometry"
    ) {
      radius = (child.scale[0] || child.scale.x || 1) * 0.5;
      height = child.scale[1] || child.scale.y || 1;
    }
    console.log(
      `🔧 geometryUtils: использовал scale для определения размера → w=${width}, h=${height}, d=${depth}, r=${radius}`,
    );
  }

  const params = {
    width: width,
    height: height,
    depth: depth,
    radius: radius,
    radiusTop: child.radiusTop,
    radiusBottom: child.radiusBottom,
    diameter: child.diameter,
    segments: child.segments,
    tessellation: child.tessellation,
    tube: child.tube,
    radialSegments: child.radialSegments,
    tubularSegments: child.tubularSegments,
    p: child.p,
    q: child.q,
    roughness: child.roughness ?? 0.3,
    metalness: child.metalness ?? 0.1,
    emissive: child.emissive,
    opacity: child.opacity,
  };

  Object.keys(params).forEach((key) => {
    if (params[key] === undefined) delete params[key];
  });

  // Дефолтные значения
  if (geometryName === "BoxGeometry" && params.width === undefined) {
    params.width = 1;
    params.height = 1;
    params.depth = 1;
  }
  if (geometryName === "SphereGeometry" && params.radius === undefined) {
    params.radius = 0.5;
  }
  if (
    (geometryName === "CylinderGeometry" || geometryName === "ConeGeometry") &&
    params.height === undefined
  ) {
    params.height = 1;
    params.radius = 0.5;
  }
  if (geometryName === "ConeGeometry" && params.radiusTop === undefined) {
    params.radiusTop = 0;
    params.radiusBottom = params.radius || 0.5;
  }

  // Позиция
  let positionVec = null;
  if (child.position) {
    if (Array.isArray(child.position)) {
      positionVec = new BABYLON.Vector3(
        child.position[0] ?? 0,
        child.position[1] ?? 0,
        child.position[2] ?? 0,
      );
    } else {
      positionVec = new BABYLON.Vector3(
        child.position.x ?? 0,
        child.position.y ?? 0,
        child.position.z ?? 0,
      );
    }
  }
  if (!positionVec) positionVec = new BABYLON.Vector3(0, 0, 0);

  console.log("🔧 geometryUtils: вызываю createGeometry с:", {
    geometryName,
    methodName,
    paramsKeys: Object.keys(params),
  });

  const mesh = om.createGeometry(
    geometryName,
    methodName,
    params,
    null,
    child.color || "#ff6600",
    positionVec,
  );

  // Поворот
  if (mesh && child.rotation) {
    if (Array.isArray(child.rotation)) {
      mesh.rotation.set(
        child.rotation[0] || 0,
        child.rotation[1] || 0,
        child.rotation[2] || 0,
      );
    } else {
      mesh.rotation.set(
        child.rotation.x || 0,
        child.rotation.y || 0,
        child.rotation.z || 0,
      );
    }
  }

  // Масштаб — НЕ применяем повторно, так как уже использовали для размера
  // Но если объект уже создан и нужно дополнительное масштабирование:
  if (mesh && child.scale && geometryName !== "BoxGeometry") {
    if (Array.isArray(child.scale)) {
      mesh.scaling.set(
        child.scale[0] || 1,
        child.scale[1] || 1,
        child.scale[2] || 1,
      );
    } else {
      mesh.scaling.set(
        child.scale.x || 1,
        child.scale.y || 1,
        child.scale.z || 1,
      );
    }
  }

  if (mesh && updateChildrenList) updateChildrenList();
  return mesh;
}
