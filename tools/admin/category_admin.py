# tools/admin/category_admin.py

from django.contrib import admin
from django.utils.html import format_html
from ..models import Category

# ==============================================================================
# INLINE ДЛЯ ПОДКАТЕГОРИЙ (в карточке Category)
# ==============================================================================

class SubcategoryInline(admin.TabularInline):
    model = Category
    fk_name = "parent"
    extra = 1
    verbose_name = "Подкатегория"
    verbose_name_plural = "Подкатегории"

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "parent":
            # Исключаем текущую категорию из списка родителей
            if request.resolver_match.kwargs.get('object_id'):
                current_category_id = request.resolver_match.kwargs['object_id']
                kwargs["queryset"] = Category.objects.exclude(id=current_category_id)
            else:
                kwargs["queryset"] = Category.objects.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


# ==============================================================================
# CATEGORY ADMIN
# ==============================================================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "path",
        "level",
        "tools_count",
        "order",
        "is_active",
    ]
    list_filter = ["level", "is_active"]
    search_fields = ["name", "path"]
    list_editable = ["order", "is_active"]

    fieldsets = (
        ("Основное", {"fields": ("name", "path", "level", "parent")}),
        ("Отображение", {"fields": ("icon", "description")}),
        ("Порядок и статус", {"fields": ("order", "is_active")}),
    )

    inlines = [SubcategoryInline]

    def tools_count(self, obj):
        return obj.tools_count

    tools_count.short_description = "Инструментов"

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('tools')
