import uuid
from django.db import models
from django.conf import settings

# ==============================================================================
# CATEGORY — категория инструментов
# ==============================================================================


class Category(models.Model):
    """
    Плоская категория с полным путём.
    Иерархия строится через path: "architecture/columns/doric"

    Связь с Tool через M2M (защищённый FK).
    При удалении категории инструменты НЕ удаляются.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ===== ОСНОВНОЕ =====
    name = models.CharField(
        max_length=200,
        db_index=True,
        help_text="Отображаемое имя: 'Колонны', 'Столы', 'Деревья'",
    )

    path = models.CharField(
        max_length=500,
        unique=True,
        db_index=True,
        help_text="Полный путь: 'architecture/columns' или 'nature/trees/oak'",
    )

    level = models.IntegerField(
        default=0,
        help_text="0 = корневая категория, 1 = подкатегория, 2 = под-подкатегория",
    )

    # ===== ИЕРАРХИЯ (только для навигации в админке) =====
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,  # ← МЯГКОЕ удаление: дочерние не удаляются
        related_name="children",
        help_text="Родительская категория (для построения дерева в админке)",
    )

    # ===== ОТОБРАЖЕНИЕ =====
    icon = models.CharField(
        max_length=10, default="📦", help_text="Эмодзи для отображения в тулбаре"
    )

    description = models.TextField(blank=True, help_text="Описание категории")

    order = models.IntegerField(
        default=0, help_text="Порядок отображения (меньше = выше)"
    )

    # ===== СТАТУС =====
    is_active = models.BooleanField(
        default=True, help_text="Если выключена — категория скрыта"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ["level", "order", "name"]
        indexes = [
            models.Index(fields=["path"]),
            models.Index(fields=["level", "order"]),
        ]

    def __str__(self):
        indent = "  " * self.level
        return f"{indent}{self.icon} {self.name}"

    @property
    def tools_count(self):
        """Количество инструментов в категории (включая подкатегории)"""
        return self.get_all_tools().count()

    def get_all_tools(self):
        """Возвращает ВСЕ инструменты в этой категории и подкатегориях"""
        from django.db.models import Q

        # Все подкатегории
        descendant_paths = Category.objects.filter(
            path__startswith=self.path
        ).values_list("id", flat=True)

        return Tool.objects.filter(
            Q(primary_category__in=descendant_paths)
            | Q(categories__in=descendant_paths)
        ).distinct()

    def get_subcategories(self):
        """Возвращает прямые подкатегории"""
        return Category.objects.filter(parent=self, is_active=True).order_by(
            "order", "name"
        )

    def get_ancestors(self):
        """Возвращает список родительских категорий (хлебные крошки)"""
        if not self.path:
            return []
        parts = self.path.split("/")
        ancestors = []
        for i in range(len(parts)):
            ancestor_path = "/".join(parts[: i + 1])
            try:
                ancestor = Category.objects.get(path=ancestor_path)
                if ancestor.id != self.id:
                    ancestors.append(ancestor)
            except Category.DoesNotExist:
                pass
        return ancestors