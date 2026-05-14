# cor/routing.py
from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r"ws/chunk/(?P<entity_id>[^/]+)/$", consumers.EntityConsumer.as_asgi()),
    re_path(r"ws/asset/(?P<entity_id>[^/]+)/$", consumers.EntityConsumer.as_asgi()),
    re_path(r"ws/tool/(?P<entity_id>[^/]+)/$", consumers.EntityConsumer.as_asgi()),
    re_path(r"ws/character/(?P<entity_id>[^/]+)/$", consumers.EntityConsumer.as_asgi()),
]