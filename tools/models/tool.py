import uuid
from django.db import models
from django.conf import settings

# ==============================================================================
# TOOL — глобальный реестр инструментов
# ==============================================================================

class Tool(models.Model):
    """
    Глобальный реестр всех инструментов.
    Это НЕ то, что пользователь видит на панели.
    Это — справочник возможных фигур/инструментов.
    На панель попадают через Toolkit.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ===== ОСНОВНОЕ =====
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Уникальное системное имя: cube, sphere, pillar",
    )
    display_name = models.CharField(
        max_length=200,
        help_text="Отображается на панели: 'Куб', 'Сфера', 'Колонна'",
    )
    description = models.TextField(
        blank=True,
        help_text="Описание для подсказки",
    )

    # ===== ТИП ИНСТРУМЕНТА =====
    TOOL_TYPE_CHOICES = [
        ("create_mesh", "Создать меш"),
        ("create_light", "Создать источник света"),
        ("place_asset", "Разместить ассет (готовую модель)"),
        ("transform", "Трансформация (перемещение/вращение/масштаб)"),
        ("material", "Назначить материал"),
        ("script", "Привязать скрипт"),
        ("trigger", "Создать триггер-зону"),
        ("spawn", "Точка спавна"),
        ("terrain", "Редактор ландшафта"),
        ("paint", "Кисть (раскраска объектов)")
    ]
    tool_type = models.CharField(
        max_length=20,
        choices=TOOL_TYPE_CHOICES,
        default="create_mesh",
    )

    # ===== ПАРАМЕТРЫ ПО УМОЛЧАНИЮ (JSON) =====
    default_params = models.JSONField(
        default=dict,
        blank=True,
        help_text="Параметры инструмента по умолчанию (геометрия, материал и т.д.)",
    )

    # ===== КАТЕГОРИИ (M2M — защищённый FK) =====
    primary_category = models.ForeignKey(
        Category,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,  # ← МЯГКО: при удалении категории поле = NULL
        related_name="primary_tools",
        help_text="Основная категория для отображения",
    )

    categories = models.ManyToManyField(
        Category,
        blank=True,
        related_name="tools",
        help_text="Все категории, к которым относится инструмент",
    )

    # ===== ПОРЯДОК ОТОБРАЖЕНИЯ ВНУТРИ НАБОРА =====
    order = models.IntegerField(
        default=0,
        help_text="Порядок внутри набора (меньше = выше)",
    )

    # ===== СТАТУС =====
    is_active = models.BooleanField(
        default=True,
        help_text="Если выключен — не показывается нигде",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Инструмент (реестр)"
        verbose_name_plural = "Инструменты (реестр)"
        ordering = ["order", "tool_type", "name"]
        indexes = [
            models.Index(fields=["order", "tool_type", "name"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.display_name} ({self.tool_type})"

    @property
    def used_in_toolkits_count(self):
        """Количество наборов, в которых используется инструмент"""
        return self.toolkits.count()

    @property
    def category_list(self):
        """Список имён категорий для отображения"""
        return ", ".join(self.categories.values_list("name", flat=True)[:5]) or "—"