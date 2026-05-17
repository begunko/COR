from scenes.models import WorldObject

objects = WorldObject.objects.filter(chunk_q=0, chunk_r=0, chunk_y=0)

for obj in objects:
    print(f"ID: {obj.id}")
    print(f"  name: {obj.name}")
    print(f"  position: ({obj.position_x}, {obj.position_y}, {obj.position_z})")
    print(f"  properties: {obj.properties}")
    print(f"  object_type: {obj.object_type}")
    print("---")