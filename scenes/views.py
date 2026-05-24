# scenes/views.py
# ==============================================================================
# API: СОХРАНЕНИЕ И ЗАГРУЗКА ОБЪЕКТОВ ЧАНКА
# ==============================================================================

import json
import uuid as uuid_module
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Chunk, WorldObject, World


@csrf_exempt
def save_chunk(request, chunk_id):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    chunk, chunk_created = Chunk.objects.get_or_create(
        id=chunk_id,
        defaults={"chunk_type": "full", "is_active": True},
    )

    world_id = data.get("world_id")
    world = None
    if world_id:
        try:
            world = World.objects.get(id=world_id)
            if not chunk.world_id:
                chunk.world = world
                chunk.save(update_fields=["world"])
        except World.DoesNotExist:
            return JsonResponse({"error": "World not found"}, status=404)

    if not world:
        world = chunk.world
    if not world:
        return JsonResponse({"error": "World not specified"}, status=400)

    objects_data = data.get("objects", {})

    # 🟢 ФИКС: если objects_data это список — преобразуем в словарь
    if isinstance(objects_data, list):
        objects_data = {f"obj_{i}": obj for i, obj in enumerate(objects_data)}

    saved_count = 0
    updated_count = 0
    saved_ids = []

    for obj_id_str, obj_data in objects_data.items():
        pos = obj_data.get("position", {})
        rot = obj_data.get("rotation", {})
        scl = obj_data.get("scale", {})
        params = obj_data.get("params", {})

        properties = {
            "geometry": {"type": params.get("geometry", "BoxGeometry")},
            "material": {"color": obj_data.get("color", "#ff6600")},
            "tags": obj_data.get("tags", []),
        }
        if params.get("children"):
            properties["geometry"]["children"] = params["children"]

        for key in ["wireframe", "roughness", "metalness", "opacity"]:
            if key in params:
                properties["material"][key] = params[key]

        # Пробуем найти по UUID
        try:
            obj_uuid = uuid_module.UUID(obj_id_str)
            obj, created = WorldObject.objects.get_or_create(
                id=obj_uuid,
                defaults={"world": world},
            )
        except ValueError:
            # Не UUID — ищем по client_id
            obj, created = WorldObject.objects.get_or_create(
                world=world,
                client_id=obj_id_str,
            )

        # Обновляем поля
        obj.world = world
        obj.client_id = obj_id_str
        obj.name = params.get("geometry", "object")
        obj.object_type = "group" if params.get("geometry") == "Group" else "mesh"
        obj.position_x = pos.get("x", 0)
        obj.position_y = pos.get("y", 0)
        obj.position_z = pos.get("z", 0)
        obj.rotation_x = rot.get("x", 0)
        obj.rotation_y = rot.get("y", 0)
        obj.rotation_z = rot.get("z", 0)
        obj.scale_x = scl.get("x", 1)
        obj.scale_y = scl.get("y", 1)
        obj.scale_z = scl.get("z", 1)
        obj.properties = properties
        obj.save()

        saved_ids.append(str(obj.id))
        if created:
            saved_count += 1
        else:
            updated_count += 1

    # Удаляем лишние объекты
    deleted_count, _ = (
        WorldObject.objects.filter(world=world).exclude(id__in=saved_ids).delete()
    )

    chunk.chunk_type = "full"
    chunk.save(update_fields=["chunk_type"])

    return JsonResponse(
        {
            "status": "ok",
            "objects_saved": saved_count,
            "objects_updated": updated_count,
            "objects_deleted": deleted_count,
        }
    )


def load_chunk(request, chunk_id):
    try:
        chunk = Chunk.objects.get(id=chunk_id)
    except Chunk.DoesNotExist:
        return JsonResponse({"objects": {}, "chunk_type": "void"})

    if not chunk.world:
        return JsonResponse(
            {"chunk_id": str(chunk.id), "chunk_type": chunk.chunk_type, "objects": {}}
        )

    objects_qs = WorldObject.objects.filter(
        world=chunk.world,
        chunk_q=chunk.grid_q,
        chunk_r=chunk.grid_r,
        chunk_y=chunk.grid_y,
    )

    result = {}
    for obj in objects_qs:
        obj_id = str(obj.id)
        props = obj.properties or {}

        geometry_data = props.get("geometry", {})
        if isinstance(geometry_data, str):
            geom_type = geometry_data
            children = []
        else:
            geom_type = geometry_data.get("type", "BoxGeometry")
            children = geometry_data.get("children", [])

        material_data = props.get("material", {})
        if isinstance(material_data, str):
            color = material_data
            material_params = {}
        else:
            color = material_data.get("color", "#ff6600")
            material_params = {k: v for k, v in material_data.items() if k != "color"}

        result[obj_id] = {
            "client_id": obj.client_id,
            "type": geom_type,
            "position": {"x": obj.position_x, "y": obj.position_y, "z": obj.position_z},
            "rotation": {"x": obj.rotation_x, "y": obj.rotation_y, "z": obj.rotation_z},
            "scale": {"x": obj.scale_x, "y": obj.scale_y, "z": obj.scale_z},
            "color": color,
            "params": {
                "geometry": geom_type,
                "color": color,
                "children": children,
                **material_params,
            },
            "tags": props.get("tags", []),
        }

    return JsonResponse(
        {
            "chunk_id": str(chunk.id),
            "chunk_type": chunk.chunk_type,
            "objects": result,
        }
    )


def user_worlds(request):
    worlds = World.objects.all()[:20]

    return JsonResponse(
        {
            "worlds": [
                {
                    "id": str(w.id),
                    "name": w.name,
                    "chunks_count": w.chunks.filter(is_active=True).count(),
                    "objects_count": w.world_objects.count(),
                    "first_chunk_id": (
                        str(w.chunks.filter(is_active=True).first().id)
                        if w.chunks.filter(is_active=True).exists()
                        else None
                    ),
                }
                for w in worlds
            ]
        }
    )
