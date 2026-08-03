# tools/admin/toolkit_admin.py

from django.contrib import admin
from django.utils.html import format_html
from ..models import Toolkit

# ==============================================================================
# INLINE ДЛЯ ИНСТРУМЕНТОВ (в карточке Toolkit)
# ==============================================================================

class ToolInline(admin.TabularInline):
    model = Toolkit.tools.through
    extra = 1
    verbose_name = "Инструмент"
    verbose_name_plural = "Инструменты в наборе"


# ==============================================================================
# TOOLKIT ADMIN
# ==============================================================================

@admin.register(Toolkit)
class ToolkitAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "owner",
        "tools_count",
        "order",
        "is_active",
        "open_editor",
    ]
    list_filter = ["is_active", "owner"]
    search_fields = ["name"]
    list_editable = ["order", "is_active"]

    fieldsets = (
        ("Основное", {"fields": ("name", "icon", "description", "owner")}),
        ("Инструменты", {"fields": ("tools",)}),
        ("Порядок и статус", {"fields": ("order", "is_active")}),
    )

    inlines = [ToolInline]

    def tools_count(self, obj):
        return obj.tools.count()

    tools_count.short_description = "Инструментов"

    def open_editor(self, obj):
        """Кнопка для открытия 3D-редактора"""
        url = f"/editor/toolkit/{obj.id}/"
        return format_html(
            '<a href="{}" target="_blank" style="background: #4ecdc4; color: white; padding: 4px 8px; border-radius: 4px; text-decoration: none;">Открыть редактор</a>',
            url,
        )

    open_editor.short_description = "Редактор"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('tools', 'owner')
