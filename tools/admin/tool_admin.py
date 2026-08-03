# tools/admin/tool_admin.py

from django.contrib import admin
from django.utils.html import format_html
from ..models import Tool

# ==============================================================================
# INLINE ДЛЯ НАБОРОВ (в карточке Tool)
# ==============================================================================

class ToolkitInline(admin.TabularInline):
    model = Tool.toolkits.through
    extra = 1
    verbose_name = "Набор"
    verbose_name_plural = "Наборы, в которые входит инструмент"


# ==============================================================================
# TOOL ADMIN
# ==============================================================================

@admin.register(Tool)
class ToolAdmin(admin.ModelAdmin):
    list_display = [
        "display_name",
        "name",
        "tool_type",
        "primary_category",
        "used_in_toolkits",
        "order",
        "is_active",
        "open_editor",
    ]
    list_filter = ["tool_type", "is_active", "primary_category"]
    search_fields = ["name", "display_name"]
    list_editable = ["order", "is_active", "primary_category"]
    filter_horizontal = ["categories"]

    fieldsets = (
        ("Основное", {"fields": ("name", "display_name", "description", "tool_type")}),
        (
            "Категории",
            {
                "fields": ("primary_category", "categories"),
                "description": (
                    "primary_category — основная категория.<br>"
                    "categories — все категории, к которым относится инструмент."
                ),
            },
        ),
        (
            "Параметры по умолчанию",
            {
                "fields": ("default_params",),
                "description": (
                    "JSON с параметрами инструмента.<br><br>"
                    "<b>Для create_mesh (простая фигура):</b><br>"
                    '{"geometry": "BoxGeometry", "size": 1, "color": "#ff6600", "defaultY": 0.5}<br><br>'
                    "<b>Для create_mesh (групповая фигура):</b><br>"
                    '{"geometry": "Group", "children": [{"name": "ствол", "geometry": "CylinderGeometry", ...}]}<br><br>'
                    "<b>Для create_light:</b><br>"
                    '{"light_type": "point", "color": "#ffffff", "intensity": 1.0, "range": 10}'
                ),
            },
        ),
        ("Порядок и статус", {"fields": ("order", "is_active")}),
    )

    inlines = [ToolkitInline]

    def used_in_toolkits(self, obj):
        """Показывает, в скольких наборах используется инструмент"""
        count = obj.toolkits.count()
        if count == 0:
            return "—"
        toolkit_names = ", ".join(t.name for t in obj.toolkits.all()[:3])
        if count > 3:
            toolkit_names += f" + ещё {count - 3}"
        return toolkit_names

    used_in_toolkits.short_description = "Входит в наборы"

    def open_editor(self, obj):
        """Кнопка для открытия 3D-редактора"""
        url = f"/editor/tool/{obj.id}/"
        return format_html(
            '<a href="{}" target="_blank" style="background: #ff6b6b; color: white; padding: 4px 8px; border-radius: 4px; text-decoration: none;">Открыть редактор</a>',
            url,
        )

    open_editor.short_description = "Редактор"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('toolkits', 'categories')
