# editor/urls.py
from django.urls import path
from . import views

urlpatterns = [
    # Редактор
    path("", views.editor_view, name="editor"),
    path("<str:mode>/<uuid:entity_id>/", views.editor_view, name="editor_entity"),
    # AI для разных типов сущностей
    path(
        "api/chunk/<path:chunk_id>/ai/",
        views.ai_generate_chunk,
        name="ai_generate_chunk",
    ),
    path(
        "api/asset/<uuid:asset_id>/ai/",
        views.ai_generate_asset,
        name="ai_generate_asset",
    ),
    path(
        "api/tool/<uuid:tool_id>/ai/", views.ai_generate_tool, name="ai_generate_tool"
    ),
    path(
        "api/entity/<path:entity_id>/ai/", views.ai_generate, name="ai_generate_entity"
    ),
]
