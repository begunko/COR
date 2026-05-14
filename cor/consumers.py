# cor/consumers.py
import json
import uuid
from channels.generic.websocket import AsyncWebsocketConsumer

USER_COLORS = [
    "#ff6600",
    "#00cc44",
    "#3388ff",
    "#ff3377",
    "#ffcc00",
    "#33cccc",
    "#cc33ff",
    "#ff8833",
]


class EntityConsumer(AsyncWebsocketConsumer):
    """
    Универсальная WebSocket-комната для любой сущности:
    - чанк:   ws/chunk/<id>/
    - ассет:  ws/asset/<id>/
    - тул:    ws/tool/<id>/
    - персонаж: ws/character/<id>/
    """

    rooms = {}  # Общий словарь комнат

    async def connect(self):
        # Определяем тип сущности из URL
        self.entity_type = self.scope["url_route"]["kwargs"].get("entity_type", "chunk")
        self.entity_id = self.scope["url_route"]["kwargs"]["entity_id"]
        self.room_key = f"{self.entity_type}_{self.entity_id}"
        self.room_group_name = f"entity_{self.room_key}"

        # Инициализируем комнату
        if self.room_key not in self.rooms:
            self.rooms[self.room_key] = {
                "users": {},
                "objects": {},
                "next_color": 0,
                "next_user_num": 0,
            }

        room = self.rooms[self.room_key]
        room["next_user_num"] += 1
        self.user_id = f"user_{room['next_user_num']}"
        color_index = room["next_color"] % len(USER_COLORS)
        self.user_color = USER_COLORS[color_index]
        room["next_color"] += 1

        room["users"][self.user_id] = {
            "color": self.user_color,
            "position": {"x": 0, "y": 0, "z": 0},
            "channel_name": self.channel_name,
        }

        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        await self.accept()

        await self.send(
            text_data=json.dumps(
                {
                    "type": "welcome",
                    "user_id": self.user_id,
                    "color": self.user_color,
                    "entity_type": self.entity_type,
                    "entity_id": self.entity_id,
                    "objects": room["objects"],
                    "cursors": {
                        uid: {"color": d["color"], "position": d["position"]}
                        for uid, d in room["users"].items()
                        if uid != self.user_id
                    },
                }
            )
        )

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "user_joined",
                "user_id": self.user_id,
                "color": self.user_color,
                "position": {"x": 0, "y": 0, "z": 0},
            },
        )

    async def disconnect(self, close_code):
        room = self.rooms.get(self.room_key)
        if room and self.user_id in room["users"]:
            del room["users"][self.user_id]

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "user_left",
                "user_id": self.user_id,
            },
        )
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        room = self.rooms.get(self.room_key)
        if not room:
            return

        msg_type = data.get("type")

        if msg_type == "object_create":
            client_id = data.get("client_id")
            server_id = str(uuid.uuid4())

            obj_data = {
                "client_id": client_id,
                "server_id": server_id,
                "object_type": data.get("object_type", "mesh"),
                "color": data.get("color", "#ff6600"),
                "position": data.get("position", {"x": 0, "y": 0, "z": 0}),
                "rotation": data.get("rotation", {"x": 0, "y": 0, "z": 0}),
                "scale": data.get("scale", {"x": 1, "y": 1, "z": 1}),
                "params": data.get("params", {}),
                "created_by": self.user_id,
            }

            room["objects"][server_id] = obj_data

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "object_created",
                    "client_id": client_id,
                    "server_id": server_id,
                    "object_type": obj_data["object_type"],
                    "color": obj_data["color"],
                    "position": obj_data["position"],
                    "rotation": obj_data["rotation"],
                    "scale": obj_data["scale"],
                    "params": obj_data["params"],
                    "user_id": self.user_id,
                },
            )

        elif msg_type == "object_updated":
            server_id = data.get("server_id") or data.get("object_id")
            if not server_id:
                return

            position = data.get("position")
            rotation = data.get("rotation")
            scale = data.get("scale")
            params = data.get("params")

            if server_id in room["objects"]:
                obj = room["objects"][server_id]
                if position:
                    obj["position"] = position
                if rotation:
                    obj["rotation"] = rotation
                if scale:
                    obj["scale"] = scale
                if params:
                    obj["params"] = params

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "object_updated_broadcast",
                    "server_id": server_id,
                    "position": position,
                    "rotation": rotation,
                    "scale": scale,
                    "params": params,
                    "user_id": self.user_id,
                },
            )

        elif msg_type == "object_delete":
            server_id = data.get("server_id") or data.get("object_id")
            if server_id and server_id in room["objects"]:
                del room["objects"][server_id]

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "object_deleted",
                    "server_id": server_id,
                    "user_id": self.user_id,
                },
            )

        elif msg_type == "cursor_move":
            position = data.get("position", {"x": 0, "y": 0, "z": 0})
            if self.user_id in room["users"]:
                room["users"][self.user_id]["position"] = position

            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "cursor_moved",
                    "user_id": self.user_id,
                    "color": self.user_color,
                    "position": position,
                },
            )

    async def object_created(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "object_created",
                    "client_id": event["client_id"],
                    "server_id": event["server_id"],
                    "object_type": event["object_type"],
                    "color": event["color"],
                    "position": event["position"],
                    "rotation": event["rotation"],
                    "scale": event["scale"],
                    "params": event["params"],
                    "user_id": event["user_id"],
                }
            )
        )

    async def object_updated_broadcast(self, event):
        if event["user_id"] != self.user_id:
            await self.send(
                text_data=json.dumps(
                    {
                        "type": "object_updated",
                        "server_id": event["server_id"],
                        "position": event.get("position"),
                        "rotation": event.get("rotation"),
                        "scale": event.get("scale"),
                        "params": event.get("params"),
                        "user_id": event["user_id"],
                    }
                )
            )

    async def object_deleted(self, event):
        if event["user_id"] != self.user_id:
            await self.send(
                text_data=json.dumps(
                    {
                        "type": "object_deleted",
                        "server_id": event["server_id"],
                    }
                )
            )

    async def cursor_moved(self, event):
        if event["user_id"] != self.user_id:
            await self.send(
                text_data=json.dumps(
                    {
                        "type": "cursor_moved",
                        "user_id": event["user_id"],
                        "color": event["color"],
                        "position": event["position"],
                    }
                )
            )

    async def user_joined(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "cursor_moved",
                    "user_id": event["user_id"],
                    "color": event["color"],
                    "position": event["position"],
                }
            )
        )

    async def user_left(self, event):
        await self.send(
            text_data=json.dumps(
                {
                    "type": "user_left",
                    "user_id": event["user_id"],
                }
            )
        )
